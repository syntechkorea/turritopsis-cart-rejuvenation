"""Step 2: Turritopsis dohrnii (Cell 2026)-inspired Pharmacological Partial Rejuvenation Screen.

Runs 18 small-molecule & combinatorial drug perturbations on clinical Non-Responder (PD)
CD19 CAR-T cells (GSE151511, 32,460 cells) using CellGemma E4B (MLX 8-bit Stage 1 +
official `tahoe` small-molecule ExpressionDecoder Stage 2 + RDKit Canonical SMILES).

Evaluates the Partial Rejuvenation Trade-Off:
  - Memory / FOXO1 Rejuvenation (TCF7, FOXO1, IL7R, CCR7, LEF1, SELL, BACH2)
  - Exhaustion Suppression (PDCD1, HAVCR2, LAG3, TIGIT, TOX, PRDM1, NR4A3, EGR2)
  - Cytotoxicity Preservation (GZMB, PRF1, IFNG, TNF, NKG7, GNLY, GZMA, FASLG)
  - Clinical Reversal Alignment (CR - PD) & Decoder-Independent Stage 1 Concordance
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import pearsonr

from cellgemma_drug_engine import CellGemmaDrugEngine

RESULTS_DIR = Path("results")

# PubChem-verified, RDKit-canonicalized SMILES
DRUG_LIBRARY = {
    "Vorinostat": {
        "smiles": "O=C(CCCCCCC(=O)Nc1ccccc1)NO",
        "pathway": "Epigenetic (HDACi / SAHA)",
        "rationale": "Cell 2026 jellyfish chromatin-unlocking rejuvenation compound",
    },
    "MK-2206": {
        "smiles": "NC1(c2ccc(-c3nc4ccn5c(=O)[nH]nc5c4cc3-c3ccccc3)cc2)CCC1",
        "pathway": "PI3K-AKT (AKT inhibitor)",
        "rationale": "Blocks AKT phosphorylation to restore nuclear FOXO1",
    },
    "Trametinib": {
        "smiles": "CC(=O)Nc1cccc(-n2c(=O)n(C3CC3)c(=O)c3c(Nc4ccc(I)cc4F)n(C)c(=O)c(C)c32)c1",
        "pathway": "RAS-MAPK (MEK1/2 inhibitor)",
        "rationale": "Cell 2026 jellyfish RAS axis; memory T-cell reprogramming",
    },
    "Idelalisib": {
        "smiles": "CCC(Nc1ncnc2nc[nH]c12)c1nc2cccc(F)c2c(=O)n1-c1ccccc1",
        "pathway": "PI3K-AKT (PI3Kd inhibitor)",
        "rationale": "Clinically tested in CAR-T manufacturing to enrich T_SCM",
    },
    "Ipatasertib": {
        "smiles": "CC(C)NCC(C(=O)N1CCN(c2ncnc3c2C(C)CC3O)CC1)c1ccc(Cl)cc1",
        "pathway": "PI3K-AKT (AKT inhibitor)",
        "rationale": "Clinical AKT inhibitor preserving FOXO1 memory program",
    },
    "Sirolimus": {
        "smiles": "COC1CC2CCC(C)C(O)(O2)C(=O)C(=O)N2CCCCC2C(=O)OC(C(C)CC2CCC(O)C(OC)C2)CC(=O)C(C)C=C(C)C(O)C(OC)C(=O)C(C)CC(C)C=CC=CC=C1C",
        "pathway": "PI3K-AKT (mTORC1 / Rapamycin)",
        "rationale": "Canonical T-cell memory & metabolic rejuvenation control",
    },
    "Entinostat": {
        "smiles": "Nc1ccccc1NC(=O)c1ccc(CNC(=O)OCc2cccnc2)cc1",
        "pathway": "Epigenetic (Class I HDAC1/3i)",
        "rationale": "Selective HDACi alternative with lower broad toxicity than SAHA",
    },
    "Decitabine": {
        "smiles": "Nc1ncn(C2CC(O)C(CO)O2)c(=O)n1",
        "pathway": "Epigenetic (DNMT inhibitor)",
        "rationale": "Reverses exhaustion-associated DNA methylation locks",
    },
    "Lonafarnib": {
        "smiles": "NC(=O)N1CCC(CC(=O)N2CCC(C3c4ncc(Br)cc4CCc4cc(Cl)cc(Br)c43)CC2)CC1",
        "pathway": "RAS-MAPK (RAS FTase inhibitor)",
        "rationale": "Direct RAS farnesylation inhibitor mirroring jellyfish RAS axis",
    },
}

SIGNATURES = {
    "Memory_FOXO1": ["TCF7", "LEF1", "CCR7", "SELL", "FOXO1", "IL7R", "BACH2", "MYB", "MAL"],
    "Exhaustion": ["PDCD1", "HAVCR2", "LAG3", "TIGIT", "TOX", "PRDM1", "NR4A3", "EGR2", "ENTPD1", "CTLA4"],
    "Cytotoxicity": ["GZMB", "PRF1", "IFNG", "TNF", "NKG7", "GNLY", "GZMA", "FASLG"],
    "TRM": ["ITGAE", "CD69", "ZNF683", "CXCR6", "ITGA1", "RGS1", "RUNX3"],
}


def compute_drug_metrics(
    lfc: np.ndarray,
    up_genes: list[str],
    down_genes: list[str],
    genes: list[str],
    delta_clinical: np.ndarray,
    top_deg_mask: np.ndarray,
) -> dict:
    gene_to_idx = {g: i for i, g in enumerate(genes)}

    a = lfc[top_deg_mask]
    b = delta_clinical[top_deg_mask]
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    cos_sim = float(np.dot(a, b) / denom) if denom > 0 else 0.0
    r_val = float(pearsonr(a, b)[0]) if np.std(a) > 0 and np.std(b) > 0 else 0.0

    sig_deltas = {}
    for sname, slist in SIGNATURES.items():
        vals = [float(lfc[gene_to_idx[g]]) for g in slist if g in gene_to_idx]
        sig_deltas[sname] = float(np.mean(vals)) if vals else 0.0

    foxo1_lfc = float(lfc[gene_to_idx["FOXO1"]]) if "FOXO1" in gene_to_idx else 0.0
    tcf7_lfc = float(lfc[gene_to_idx["TCF7"]]) if "TCF7" in gene_to_idx else 0.0

    rejuv_score = sig_deltas["Memory_FOXO1"] - sig_deltas["Exhaustion"]
    sweetspot_score = rejuv_score + 0.5 * sig_deltas["Cytotoxicity"]

    # Decoder-independent Stage 1 clinical concordance
    up_set, down_set = set(up_genes), set(down_genes)
    clinical_up = {genes[i] for i in np.argsort(delta_clinical)[::-1][:500]}
    clinical_dn = {genes[i] for i in np.argsort(delta_clinical)[:500]}
    concordant = len(up_set & clinical_up) + len(down_set & clinical_dn)
    discordant = len(up_set & clinical_dn) + len(down_set & clinical_up)

    return {
        "clinical_reversal_cosine": round(cos_sim, 4),
        "clinical_reversal_pearson": round(r_val, 4),
        "delta_memory": round(sig_deltas["Memory_FOXO1"], 4),
        "delta_exhaustion": round(sig_deltas["Exhaustion"], 4),
        "delta_cytotoxicity": round(sig_deltas["Cytotoxicity"], 4),
        "delta_trm": round(sig_deltas["TRM"], 4),
        "foxo1_lfc": round(foxo1_lfc, 4),
        "tcf7_lfc": round(tcf7_lfc, 4),
        "rejuv_score": round(rejuv_score, 4),
        "sweetspot_score": round(sweetspot_score, 4),
        "stage1_concordant": concordant,
        "stage1_discordant": discordant,
        "stage1_net_reversal": concordant - discordant,
    }


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    data = np.load("data/gse151511_processed.npz", allow_pickle=True)
    genes = [str(g) for g in data["genes"]]
    pd_mean = data["pd_mean"].astype(np.float32)
    delta_clinical = data["delta_clinical"].astype(np.float32)

    top_deg_idx = np.argsort(np.abs(delta_clinical))[::-1][:500]
    top_deg_mask = np.zeros(len(genes), dtype=bool)
    top_deg_mask[top_deg_idx] = True

    engine = CellGemmaDrugEngine()
    _, mean_deltas = engine.load_decoder("tahoe")
    mean_vec = np.array([mean_deltas.get(g, 0.0) for g in genes], dtype=np.float32)
    baseline_lfc = np.maximum(0.0, pd_mean + mean_vec) - pd_mean
    baseline_metrics = compute_drug_metrics(
        baseline_lfc, [], [], genes, delta_clinical, top_deg_mask
    )
    print(
        f"[Tahoe Mean-Shift Baseline] cos={baseline_metrics['clinical_reversal_cosine']:+.4f} | "
        f"Mem={baseline_metrics['delta_memory']:+.4f}, Exh={baseline_metrics['delta_exhaustion']:+.4f}, "
        f"Cyto={baseline_metrics['delta_cytotoxicity']:+.4f}"
    )

    # Build 18-condition experimental schedule
    conditions = []

    # 1. Dose-Response Panel (3 drugs x 3 doses = 9)
    for dname in ["Vorinostat", "MK-2206", "Trametinib"]:
        info = DRUG_LIBRARY[dname]
        for conc in [0.1, 1.0, 5.0]:
            conditions.append({
                "panel": "Dose_Response",
                "label": f"{dname} ({conc:g} uM)",
                "drug": dname,
                "concentration_um": conc,
                "pathway": info["pathway"],
                "prompt_text": engine.format_drug(dname, info["smiles"], conc),
            })

    # 2. Extended Single-Drug Panel at 1.0 uM (6 drugs)
    for dname in ["Idelalisib", "Ipatasertib", "Sirolimus", "Entinostat", "Decitabine", "Lonafarnib"]:
        info = DRUG_LIBRARY[dname]
        conditions.append({
            "panel": "Single_Drug",
            "label": f"{dname} (1 uM)",
            "drug": dname,
            "concentration_um": 1.0,
            "pathway": info["pathway"],
            "prompt_text": engine.format_drug(dname, info["smiles"], 1.0),
        })

    # 3. Combinatorial Partial-Rejuvenation Dual-Drug Regimens (3 combos)
    combos = [
        ("MK-2206 + Vorinostat", "PI3K-AKT + HDACi Synergy", [("MK-2206", 1.0), ("Vorinostat", 0.5)]),
        ("Idelalisib + Vorinostat", "PI3Kd + HDACi Synergy", [("Idelalisib", 1.0), ("Vorinostat", 0.5)]),
        ("Trametinib + Vorinostat", "RAS-MAPK + HDACi Synergy", [("Trametinib", 1.0), ("Vorinostat", 0.5)]),
    ]
    for clabel, pway, pair in combos:
        drug_tuples = [(dn, DRUG_LIBRARY[dn]["smiles"], conc) for dn, conc in pair]
        conditions.append({
            "panel": "Dual_Combo",
            "label": clabel,
            "drug": clabel,
            "concentration_um": 1.5,
            "pathway": pway,
            "prompt_text": engine.format_drug_combo(drug_tuples),
        })

    records = []
    lfc_store = {}

    for idx, cond in enumerate(conditions, 1):
        print(f"\n[{idx:2d}/{len(conditions)}] {cond['label']} [{cond['pathway']}]...")
        res = engine.predict(
            label=cond["label"],
            perturbation_text=cond["prompt_text"],
            genes=genes,
            ctrl_expr=pd_mean,
            dataset="tahoe",
            temperature=0.7,
            max_tokens=1024,
        )
        m = compute_drug_metrics(
            res.predicted_lfc, res.up_genes, res.down_genes, genes, delta_clinical, top_deg_mask
        )
        key = cond["label"].replace(" ", "_").replace("(", "").replace(")", "").replace("+", "plus")
        lfc_store[key] = res.predicted_lfc
        rec = {
            "panel": cond["panel"],
            "label": cond["label"],
            "drug": cond["drug"],
            "concentration_um": cond["concentration_um"],
            "pathway": cond["pathway"],
            "elapsed_sec": round(res.elapsed_sec, 2),
            "n_up": len(res.up_genes),
            "n_down": len(res.down_genes),
            "top_up": res.up_genes[:12],
            "top_down": res.down_genes[:12],
            **m,
        }
        records.append(rec)
        print(
            f"  -> {res.elapsed_sec:.1f}s | cos={m['clinical_reversal_cosine']:+.4f} | "
            f"Mem={m['delta_memory']:+.4f}, Exh={m['delta_exhaustion']:+.4f}, Cyto={m['delta_cytotoxicity']:+.4f} | "
            f"SweetSpot={m['sweetspot_score']:+.4f} | Stage1Net={m['stage1_net_reversal']:+d}"
        )

    out_json = RESULTS_DIR / "turritopsis_drug_screen.json"
    out_json.write_text(
        json.dumps(
            {
                "baseline_cell": "GSE151511_PD_mean (4 non-responder patients, 19,277 CAR-T cells)",
                "decoder": "tahoe",
                "mean_shift_baseline": baseline_metrics,
                "results": records,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    np.savez_compressed("results/turritopsis_drug_lfcs.npz", genes=np.array(genes), **lfc_store)

    print("\n=== Top Partial Rejuvenation Sweet-Spot Candidates ===")
    for rank, r in enumerate(sorted(records, key=lambda x: x["sweetspot_score"], reverse=True), 1):
        print(
            f"  {rank:2d}. {r['label']:24s} [{r['panel']:13s}] SweetSpot={r['sweetspot_score']:+.4f} | "
            f"Mem={r['delta_memory']:+.4f} | Exh={r['delta_exhaustion']:+.4f} | "
            f"Cyto={r['delta_cytotoxicity']:+.4f} | cos={r['clinical_reversal_cosine']:+.4f} | S1={r['stage1_net_reversal']:+d}"
        )
    print(f"\n[Saved] {out_json}")


if __name__ == "__main__":
    main()
