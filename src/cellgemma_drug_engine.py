"""CellGemma local small-molecule inference engine (Apple Silicon MLX + Official Tahoe Decoder + RDKit)."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass

import numpy as np
import safetensors.torch
import torch
from huggingface_hub import hf_hub_download
from mlx_lm import generate as mlx_generate
from mlx_lm import load as mlx_load
from mlx_lm.sample_utils import make_sampler
from rdkit import Chem
from torch import nn

OFFICIAL_REPO_ID = "google/cellgemma-e4b"
DEFAULT_MLX_MODEL_ID = "galinilin/cellgemma-e4b-MLX-8bit"

PREAMBLE = (
    "Examine how the single-cell sample, captured in 'Source:', responds "
    "transcriptionally to the perturbation under the stated experimental "
    "conditions. You are given the dataset-wide average prediction in 'Mean "
    "Global prediction:' and you need to predict the residual from that mean "
    "to the true final expression."
)


def canonicalize_smiles(smiles: str) -> str:
    """Normalize a SMILES string to RDKit canonical isomeric SMILES."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles}")
    return Chem.MolToSmiles(mol, isomericSmiles=True, canonical=True)


def load_hf_json(filename: str, repo_id: str = OFFICIAL_REPO_ID) -> dict:
    path = hf_hub_download(repo_id, filename)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class ExpressionDecoder(nn.Module):
    """Official CellGemma Stage 2 MLP decoder mapping ranked +GENE/-GENE to continuous deltas."""

    def __init__(self, input_dim: int, hidden_dims: list[int], max_exp_arg: float = 88.0):
        super().__init__()
        self.input_dim = input_dim
        self.max_exp_arg = max_exp_arg
        self.bn0 = nn.BatchNorm1d(input_dim + 1)
        layers: list[nn.Module] = [self.bn0]
        d = input_dim + 1
        for h in hidden_dims:
            layers += [nn.Linear(d, h), nn.ReLU()]
            d = h
        self.mlp = nn.Sequential(*layers, nn.Linear(d, 1))

    def forward(self, features: torch.Tensor, control_expression: torch.Tensor) -> torch.Tensor:
        eps = 1e-6
        ctrl = control_expression.view(-1, 1)
        x = self.mlp(torch.cat([features, ctrl], dim=1))
        ctrl_safe = ctrl - torch.where(x >= 0, eps, -eps)
        exp_term = (x / ctrl_safe).clamp(max=self.max_exp_arg)
        neg_delta = ctrl_safe * (torch.exp(exp_term) - 1.0)
        return torch.where(x > 0, x, neg_delta) + eps


@dataclass
class DrugPredictionResult:
    label: str
    raw_text: str
    up_genes: list[str]
    down_genes: list[str]
    predicted_expr: np.ndarray
    predicted_lfc: np.ndarray
    genes: list[str]
    elapsed_sec: float


class CellGemmaDrugEngine:
    """Local Apple Silicon CellGemma runner specialized for small-molecule & combinatorial drug screens."""

    def __init__(self, mlx_model_id: str = DEFAULT_MLX_MODEL_ID):
        self.mlx_model_id = mlx_model_id
        self.model = None
        self.tokenizer = None
        self._decoders: dict[str, tuple[ExpressionDecoder, dict[str, float]]] = {}

    def load_llm(self) -> None:
        if self.model is None:
            print(f"[CellGemma] Loading MLX Stage 1 model: {self.mlx_model_id} ...")
            t0 = time.time()
            self.model, self.tokenizer = mlx_load(self.mlx_model_id)
            print(f"[CellGemma] Loaded in {time.time() - t0:.1f}s")

    def load_decoder(self, dataset: str = "tahoe") -> tuple[ExpressionDecoder, dict[str, float]]:
        if dataset not in self._decoders:
            cfg = load_hf_json(f"decoders/{dataset}/config.json")
            decoder = ExpressionDecoder(cfg["input_dim"], cfg["hidden_dims"])
            weights_path = hf_hub_download(
                OFFICIAL_REPO_ID, f"decoders/{dataset}/model.safetensors"
            )
            decoder.load_state_dict(safetensors.torch.load_file(weights_path))
            decoder.eval()
            mean_deltas_raw = load_hf_json(f"decoders/{dataset}/mean_delta_global.json")
            mean_deltas = {k.upper(): float(v) for k, v in mean_deltas_raw.items()}
            self._decoders[dataset] = (decoder, mean_deltas)
        return self._decoders[dataset]

    @staticmethod
    def format_drug(name: str, smiles: str, concentration_um: float) -> str:
        canon = canonicalize_smiles(smiles)
        return (
            f"Drug name: {name}\n"
            f"Drug SMILES: {canon}\n"
            f"Concentration: {concentration_um:g} uM"
        )

    @staticmethod
    def format_drug_combo(drugs: list[tuple[str, str, float]]) -> str:
        return "\n".join(
            CellGemmaDrugEngine.format_drug(n, s, c) for n, s, c in drugs
        )

    @staticmethod
    def top_genes(v: np.ndarray, genes: list[str], k: int = 1000) -> str:
        ranked = [genes[i] for i in np.argsort(v)[::-1] if v[i] > 0]
        return " ".join(ranked[:k])

    @staticmethod
    def build_prompt(
        perturbation_text: str,
        genes: list[str],
        ctrl_expr: np.ndarray,
        baseline: np.ndarray,
    ) -> str:
        return (
            f"{PREAMBLE}\n\n{perturbation_text}\n\n"
            f"Source: {CellGemmaDrugEngine.top_genes(ctrl_expr, genes)}\n\n"
            f"Mean Global prediction: {CellGemmaDrugEngine.top_genes(baseline, genes)}\n"
            "Target: "
        )

    @staticmethod
    def parse_genes(text: str, gene_to_idx: dict[str, int]) -> tuple[list[str], list[str]]:
        tokens = text.split()
        up_seen, down_seen = set(), set()
        up, down = [], []
        for t in tokens:
            if t.startswith("+"):
                g = t[1:].upper()
                if g in gene_to_idx and g not in up_seen:
                    up.append(g)
                    up_seen.add(g)
            elif t.startswith("-"):
                g = t[1:].upper()
                if g in gene_to_idx and g not in down_seen:
                    down.append(g)
                    down_seen.add(g)
        return up, down

    def predict(
        self,
        label: str,
        perturbation_text: str,
        genes: list[str],
        ctrl_expr: np.ndarray,
        dataset: str = "tahoe",
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> DrugPredictionResult:
        self.load_llm()
        decoder, mean_deltas = self.load_decoder(dataset)
        genes_upper = [g.upper() for g in genes]
        mean_vec = np.array(
            [mean_deltas.get(g, 0.0) for g in genes_upper], dtype=np.float32
        )
        baseline = np.maximum(0.0, ctrl_expr.astype(np.float32) + mean_vec)
        prompt = self.build_prompt(perturbation_text, genes_upper, ctrl_expr, baseline)

        wrapped = f"<bos><|turn>user\n{prompt}<turn|>\n<|turn>model\n"
        prompt_ids = self.tokenizer.encode(wrapped, add_special_tokens=False)
        sampler = make_sampler(temp=temperature)
        t0 = time.time()
        raw_text = mlx_generate(
            self.model,
            self.tokenizer,
            prompt=prompt_ids,
            max_tokens=max_tokens,
            sampler=sampler,
            verbose=False,
        )
        elapsed = time.time() - t0
        if "<turn|>" in raw_text:
            raw_text = raw_text.split("<turn|>")[0]
        raw_text = raw_text.strip()

        gene_to_idx = {g: i for i, g in enumerate(genes_upper)}
        up, down = self.parse_genes(raw_text, gene_to_idx)
        residual_vec = np.zeros_like(baseline, dtype=np.float32)
        if up or down:
            task_oh = [0.0] * 7 + [1.0]
            feats, ctrl_vals, idxs = [], [], []
            for is_up, g_list in ((1.0, up), (0.0, down)):
                for rank, g in enumerate(g_list):
                    idx = gene_to_idx[g]
                    feats.append(
                        [is_up, float(rank), float(len(up)), float(len(down))] + task_oh
                    )
                    ctrl_vals.append(float(baseline[idx]))
                    idxs.append(idx)
            with torch.no_grad():
                deltas = decoder(
                    torch.tensor(feats, dtype=torch.float32),
                    torch.tensor(ctrl_vals, dtype=torch.float32),
                )
            residual_vec[idxs] = deltas.cpu().numpy().flatten()

        predicted_expr = baseline + residual_vec
        predicted_lfc = predicted_expr - ctrl_expr
        return DrugPredictionResult(
            label=label,
            raw_text=raw_text,
            up_genes=up,
            down_genes=down,
            predicted_expr=predicted_expr,
            predicted_lfc=predicted_lfc,
            genes=genes_upper,
            elapsed_sec=elapsed,
        )
