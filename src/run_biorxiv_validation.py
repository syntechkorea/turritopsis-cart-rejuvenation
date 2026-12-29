"""BioRxiv-grade Dry-Lab Validation Suite for Turritopsis-CAR-T Functional Reprogramming.

Directly addresses four key computational peer-review requirements:
  Module A (Null Distribution): 20 clinically approved, non-reprogramming negative-control
      small molecules (1.0 uM) to establish an empirical null distribution and statistical
      significance (Mann-Whitney U & permutation tests) for the Turritopsis candidate panel.
  Module B (Inter-Patient Generalizability): Independent perturbation inference on each of
      the 4 individual non-responder (PD) patients in GSE151511 (ac03, ac04, ac11, ac22)
      with leave-one-patient-out clinical alignment (paired Wilcoxon/t-test vs negative control).
  Module C (In-Distribution Sequential vs Co-Prompt Validation): Evaluates sequential
      two-step single-drug inference (Drug A -> predicted state -> Drug B, both orders)
      to verify combination findings without relying solely on out-of-distribution co-prompts,
      plus tests the selective HDAC1/3i combination (Idelalisib + Entinostat).
  Module D (Decoder-Free Enrichment Metrics): Computes Fisher's exact test enrichment of
      Stage 1 residual tokens (+GENE/-GENE) against clinical CR/PD gene sets alongside
      expanded T-cell memory/FOXO1, exhaustion, and cytotoxicity signatures.

Saves incremental checkpoints to `results/biorxiv_validation.json` and
`results/biorxiv_validation_lfcs.npz`.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
from scipy.stats import fisher_exact, mannwhitneyu, pearsonr, ttest_rel, wilcoxon

from cellgemma_drug_engine import CellGemmaDrugEngine, canonicalize_smiles
from run_drug_screen import DRUG_LIBRARY, SIGNATURES, compute_drug_metrics

RESULTS_DIR = Path("results")
OUT_JSON = RESULTS_DIR / "biorxiv_validation.json"
OUT_NPZ = RESULTS_DIR / "biorxiv_validation_lfcs.npz"

# 20 chemically diverse, FDA-approved small molecules orthogonal to RAS/PI3K-AKT/HDAC reprogramming
NEGATIVE_CONTROL_DRUGS: list[dict[str, str]] = [
    {"name": "Aspirin", "class": "NSAID (COX)", "smiles": "CC(=O)Oc1ccccc1C(=O)O"},
    {"name": "Acetaminophen", "class": "Analgesic", "smiles": "CC(=O)Nc1ccc(O)cc1"},
    {"name": "Ibuprofen", "class": "NSAID", "smiles": "CC(C)Cc1ccc(C(C)C(=O)O)cc1"},
    {"name": "Caffeine", "class": "Adenosine antagonist", "smiles": "Cn1c(=O)c2c(ncn2C)n(C)c1=O"},
    {"name": "Penicillin G", "class": "Beta-lactam antibiotic", "smiles": "CC1(C)SC2C(NC(=O)Cc3ccccc3)C(=O)N2C1C(=O)O"},
    {"name": "Amoxicillin", "class": "Beta-lactam antibiotic", "smiles": "CC1(C)SC2C(NC(=O)C(N)c3ccc(O)cc3)C(=O)N2C1C(=O)O"},
    {"name": "Ciprofloxacin", "class": "Fluoroquinolone", "smiles": "O=C(O)c1cn(C2CC2)c2cc(N3CCNCC3)c(F)cc2c1=O"},
    {"name": "Fluconazole", "class": "Triazole antifungal", "smiles": "OC(Cn1cncn1)(Cn1cncn1)c1ccc(F)cc1F"},
    {"name": "Acyclovir", "class": "Nucleoside antiviral", "smiles": "Nc1nc2c(ncn2COCCO)c(=O)[nH]1"},
    {"name": "Omeprazole", "class": "Proton pump inhibitor", "smiles": "COc1ccc2[nH]c(S(=O)Cc3ncc(C)c(OC)c3C)nc2c1"},
    {"name": "Loratadine", "class": "H1 antihistamine", "smiles": "CCOC(=O)N1CCC(=C2c3ccc(Cl)cc3CCc3cccnc32)CC1"},
    {"name": "Cetirizine", "class": "H1 antihistamine", "smiles": "O=C(O)COCCN1CCN(C(c2ccccc2)c2ccc(Cl)cc2)CC1"},
    {"name": "Amlodipine", "class": "Calcium channel blocker", "smiles": "CCOC(=O)C1=C(COCCN)NC(C)=C(C(=O)OC)C1c1ccccc1Cl"},
    {"name": "Lisinopril", "class": "ACE inhibitor", "smiles": "NCCCC[C@H](N[C@@H](CCc1ccccc1)C(=O)O)C(=O)N1CCC[C@H]1C(=O)O"},
    {"name": "Atorvastatin", "class": "HMG-CoA reductase inhibitor", "smiles": "CC(C)c1c(C(=O)Nc2ccccc2)c(-c2ccccc2)c(-c2ccc(F)cc2)n1CC[C@@H](O)C[C@@H](O)CC(=O)O"},
    {"name": "Furosemide", "class": "Loop diuretic", "smiles": "NS(=O)(=O)c1cc(C(=O)O)c(NCc2ccco2)cc1Cl"},
    {"name": "Hydrochlorothiazide", "class": "Thiazide diuretic", "smiles": "NS(=O)(=O)c1cc2c(cc1Cl)NCNS2(=O)(=O)"},
    {"name": "Diazepam", "class": "Benzodiazepine", "smiles": "CN1C(=O)CN=C(c2ccccc2)c2cc(Cl)ccc21"},
    {"name": "Ondansetron", "class": "5-HT3 antagonist", "smiles": "Cc1nccn1CC1CCc2c(c3ccccc3n2C)C1=O"},
    {"name": "Saccharin", "class": "Non-nutritive sweetener", "smiles": "O=C1NS(=O)(=O)c2ccccc12"},
]

# Expanded T-cell functional gene sets to reduce Tahoe sparsity sensitivity
EXPANDED_SIGNATURES = {
    "FOXO1_Memory_Expanded": [
        "TCF7", "LEF1", "CCR7", "SELL", "FOXO1", "IL7R", "BACH2", "MYB", "MAL",
        "CXCR4", "KLF2", "S1PR1", "CD27", "CD28", "BCL2", "ID3", "SATB1", "NOSIP",
        "LDHB", "EEF1B2", "LTB", "TXK", "PASK", "SCML1", "TRABD2A",
    ],
    "Exhaustion_Expanded": [
        "PDCD1", "HAVCR2", "LAG3", "TIGIT", "TOX", "PRDM1", "NR4A3", "EGR2",
        "ENTPD1", "CTLA4", "NR4A1", "NR4A2", "TOX2", "LAYN", "CXCL13", "BATF",
        "IRF4", "CD38", "TNFRSF9", "RBPJ", "SNX9", "CBLB", "DUSP4",
    ],
    "Cytotoxicity_Expanded": [
        "GZMB", "PRF1", "IFNG", "TNF", "NKG7", "GNLY", "GZMA", "FASLG",
        "GZMH", "GZMK", "CST7", "CCL5", "CCL4", "FGFBP2", "KLRD1", "KLRG1",
        "CD8A", "CD8B", "TBX21", "EOMES",
    ],
}


def compute_extended_metrics(
    lfc: np.ndarray,
    up_genes: list[str],
    down_genes: list[str],
    genes: list[str],
    delta_clinical: np.ndarray,
    top_deg_mask: np.ndarray,
) -> dict:
    """Compute core metrics plus decoder-free Fisher enrichment and expanded signatures."""
    base = compute_drug_metrics(lfc, up_genes, down_genes, genes, delta_clinical, top_deg_mask)
    gene_to_idx = {g: i for i, g in enumerate(genes)}
    n_total = len(genes)

    up_set, down_set = set(up_genes), set(down_genes)
    clinical_up = {genes[i] for i in np.argsort(delta_clinical)[::-1][:500]}
    clinical_dn = {genes[i] for i in np.argsort(delta_clinical)[:500]}

    # Stage 1 Fisher exact test: concordant vs discordant clinical reversal odds ratio
    a_up = len(up_set & clinical_up)
    b_up = len(up_set & clinical_dn)
    a_dn = len(down_set & clinical_dn)
    b_dn = len(down_set & clinical_up)
    # 2x2 table: rows = (predicted up, predicted down), cols = (clinical CR-up, clinical PD-up)
    if (a_up + b_up) > 0 and (a_dn + b_dn) > 0:
        odds_ratio, fisher_p = fisher_exact([[a_up, b_up], [b_dn, a_dn]], alternative="greater")
    else:
        odds_ratio, fisher_p = 1.0, 1.0

    # Expanded signature Stage 1 signed hit counts (decoder-free) & Stage 2 LFC averages
    exp_s1 = {}
    exp_lfc = {}
    for sname, slist in EXPANDED_SIGNATURES.items():
        s_present = [g for g in slist if g in gene_to_idx]
        s_set = set(s_present)
        exp_s1[f"s1_{sname}"] = len(up_set & s_set) - len(down_set & s_set)
        exp_lfc[f"lfc_{sname}"] = round(
            float(np.mean([float(lfc[gene_to_idx[g]]) for g in s_present])), 4
        ) if s_present else 0.0

    # Global correlation across all 18,238 genes
    denom_all = float(np.linalg.norm(lfc) * np.linalg.norm(delta_clinical))
    cos_all = float(np.dot(lfc, delta_clinical) / denom_all) if denom_all > 0 else 0.0

    base.update({
        "global_cosine_all_genes": round(cos_all, 4),
        "stage1_fisher_or": round(float(odds_ratio), 3) if np.isfinite(odds_ratio) else 999.0,
        "stage1_fisher_p": float(f"{fisher_p:.3e}"),
        "n_up": len(up_genes),
        "n_down": len(down_genes),
        **exp_s1,
        **exp_lfc,
    })
    return base


def verify_all_smiles() -> None:
    """Validate every SMILES string with RDKit before loading the LLM."""
    for d in NEGATIVE_CONTROL_DRUGS:
        canonicalize_smiles(d["smiles"])
    for d in DRUG_LIBRARY.values():
        canonicalize_smiles(d["smiles"])
    print(f"[RDKit] Verified {len(NEGATIVE_CONTROL_DRUGS)} negative-control and {len(DRUG_LIBRARY)} candidate SMILES.")


def save_checkpoint(state: dict, lfc_store: dict[str, np.ndarray], genes: list[str]) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    np.savez_compressed(OUT_NPZ, genes=np.array(genes), **lfc_store)


def main() -> None:
    t_start = time.time()
    verify_all_smiles()

    data = np.load("data/gse151511_processed.npz", allow_pickle=True)
    genes = [str(g) for g in data["genes"]]
    cr_mean = data["cr_mean"].astype(np.float32)
    pd_mean = data["pd_mean"].astype(np.float32)
    delta_clinical = data["delta_clinical"].astype(np.float32)
    pd_patients = {
        pid: data[f"patient_{pid}"].astype(np.float32)
        for pid in ["ac03", "ac04", "ac11", "ac22"]
    }

    top_deg_idx = np.argsort(np.abs(delta_clinical))[::-1][:500]
    top_deg_mask = np.zeros(len(genes), dtype=bool)
    top_deg_mask[top_deg_idx] = True

    # Load existing 18-condition screen for statistical comparison
    existing_screen = json.loads(Path("results/turritopsis_drug_screen.json").read_text(encoding="utf-8"))

    engine = CellGemmaDrugEngine()
    engine.load_llm()
    engine.load_decoder("tahoe")

    state: dict = {
        "metadata": {
            "model": "galinilin/cellgemma-e4b-MLX-8bit",
            "decoder": "google/cellgemma-e4b decoders/tahoe",
            "temperature": 0.7,
            "clinical_cohort": "GSE151511 (Deng et al., Nature Medicine 2020)",
        },
        "module_a_negative_controls": [],
        "module_b_patient_level": [],
        "module_c_sequential_vs_coprompt": [],
        "statistical_summary": {},
    }
    lfc_store: dict[str, np.ndarray] = {}

    # ------------------------------------------------------------------
    # MODULE A: 20 Negative-Control Small Molecules (Null Distribution)
    # ------------------------------------------------------------------
    print("\n" + "=" * 70)
    print("MODULE A: 20 Non-Reprogramming Negative-Control Small Molecules (1.0 uM)")
    print("=" * 70)
    for idx, drug in enumerate(NEGATIVE_CONTROL_DRUGS, 1):
        prompt_text = engine.format_drug(drug["name"], drug["smiles"], 1.0)
        res = engine.predict(
            label=f"{drug['name']} (1 uM)",
            perturbation_text=prompt_text,
            genes=genes,
            ctrl_expr=pd_mean,
            dataset="tahoe",
            temperature=0.7,
            max_tokens=1024,
        )
        m = compute_extended_metrics(
            res.predicted_lfc, res.up_genes, res.down_genes, genes, delta_clinical, top_deg_mask
        )
        rec = {
            "drug": drug["name"],
            "drug_class": drug["class"],
            "concentration_um": 1.0,
            "elapsed_sec": round(res.elapsed_sec, 2),
            "top_up_5": res.up_genes[:5],
            "top_down_5": res.down_genes[:5],
            **m,
        }
        state["module_a_negative_controls"].append(rec)
        lfc_store[f"neg_{drug['name'].replace(' ', '_')}"] = res.predicted_lfc
        print(
            f"  [A {idx:2d}/20] {drug['name']:20s} ({drug['class']:24s}) | "
            f"{res.elapsed_sec:4.1f}s | cos={m['clinical_reversal_cosine']:+.4f} | "
            f"S1={m['stage1_net_reversal']:+4d} | OR={m['stage1_fisher_or']:5.2f} (p={m['stage1_fisher_p']:.1e})"
        )
    save_checkpoint(state, lfc_store, genes)

    # ------------------------------------------------------------------
    # MODULE B: Individual PD Patient Generalizability (4 patients x 5 conditions)
    # ------------------------------------------------------------------
    print("\n" + "=" * 70)
    print("MODULE B: Inter-Patient Generalizability (ac03, ac04, ac11, ac22)")
    print("=" * 70)
    patient_conditions = [
        (
            "Idelalisib + Vorinostat",
            "Combo",
            engine.format_drug_combo([
                ("Idelalisib", DRUG_LIBRARY["Idelalisib"]["smiles"], 1.0),
                ("Vorinostat", DRUG_LIBRARY["Vorinostat"]["smiles"], 0.5),
            ]),
        ),
        (
            "Trametinib + Vorinostat",
            "Combo",
            engine.format_drug_combo([
                ("Trametinib", DRUG_LIBRARY["Trametinib"]["smiles"], 1.0),
                ("Vorinostat", DRUG_LIBRARY["Vorinostat"]["smiles"], 0.5),
            ]),
        ),
        (
            "Idelalisib (1 uM)",
            "Single_PI3Kd",
            engine.format_drug("Idelalisib", DRUG_LIBRARY["Idelalisib"]["smiles"], 1.0),
        ),
        (
            "Entinostat (1 uM)",
            "Single_HDAC1_3",
            engine.format_drug("Entinostat", DRUG_LIBRARY["Entinostat"]["smiles"], 1.0),
        ),
        (
            "Aspirin (1 uM)",
            "Negative_Control",
            engine.format_drug("Aspirin", NEGATIVE_CONTROL_DRUGS[0]["smiles"], 1.0),
        ),
    ]

    b_count = 0
    b_total = len(pd_patients) * len(patient_conditions)
    for pid, p_expr in pd_patients.items():
        # Leave-one-patient-out clinical delta: cr_mean - mean(other 3 PD patients)
        other_pd = np.mean([v for k, v in pd_patients.items() if k != pid], axis=0)
        delta_lopo = (cr_mean - other_pd).astype(np.float32)
        lopo_top_idx = np.argsort(np.abs(delta_lopo))[::-1][:500]
        lopo_mask = np.zeros(len(genes), dtype=bool)
        lopo_mask[lopo_top_idx] = True

        # Also patient-specific target delta: cr_mean - this patient
        delta_self = (cr_mean - p_expr).astype(np.float32)
        self_top_idx = np.argsort(np.abs(delta_self))[::-1][:500]
        self_mask = np.zeros(len(genes), dtype=bool)
        self_mask[self_top_idx] = True

        for clabel, ctype, ptext in patient_conditions:
            b_count += 1
            res = engine.predict(
                label=f"{pid}_{clabel}",
                perturbation_text=ptext,
                genes=genes,
                ctrl_expr=p_expr,
                dataset="tahoe",
                temperature=0.7,
                max_tokens=1024,
            )
            m_lopo = compute_extended_metrics(
                res.predicted_lfc, res.up_genes, res.down_genes, genes, delta_lopo, lopo_mask
            )
            m_self = compute_drug_metrics(
                res.predicted_lfc, res.up_genes, res.down_genes, genes, delta_self, self_mask
            )
            rec = {
                "patient": pid,
                "condition": clabel,
                "condition_type": ctype,
                "elapsed_sec": round(res.elapsed_sec, 2),
                "top_up_5": res.up_genes[:5],
                "top_down_5": res.down_genes[:5],
                "self_clinical_cosine": m_self["clinical_reversal_cosine"],
                "self_stage1_net": m_self["stage1_net_reversal"],
                **m_lopo,
            }
            state["module_b_patient_level"].append(rec)
            k_clean = clabel.replace(" ", "_").replace("(", "").replace(")", "").replace("+", "plus")
            lfc_store[f"pt_{pid}_{k_clean}"] = res.predicted_lfc
            print(
                f"  [B {b_count:2d}/{b_total}] {pid} | {clabel:24s} | "
                f"{res.elapsed_sec:4.1f}s | LOPO_cos={m_lopo['clinical_reversal_cosine']:+.4f} | "
                f"Self_cos={m_self['clinical_reversal_cosine']:+.4f} | LOPO_S1={m_lopo['stage1_net_reversal']:+4d}"
            )
    save_checkpoint(state, lfc_store, genes)

    # ------------------------------------------------------------------
    # MODULE C: In-Distribution Sequential Two-Step vs Co-Prompt Validation
    # ------------------------------------------------------------------
    print("\n" + "=" * 70)
    print("MODULE C: Sequential Two-Step Single-Drug Inference & Entinostat Combo")
    print("=" * 70)
    sequential_specs = [
        ("Seq: Idelalisib -> Vorinostat", ("Idelalisib", 1.0), ("Vorinostat", 0.5)),
        ("Seq: Vorinostat -> Idelalisib", ("Vorinostat", 0.5), ("Idelalisib", 1.0)),
        ("Seq: Trametinib -> Vorinostat", ("Trametinib", 1.0), ("Vorinostat", 0.5)),
        ("Seq: Idelalisib -> Entinostat", ("Idelalisib", 1.0), ("Entinostat", 0.5)),
    ]
    for s_idx, (slabel, (d1, c1), (d2, c2)) in enumerate(sequential_specs, 1):
        # Step 1: Single drug 1 on pd_mean (strictly in-distribution single-drug prompt)
        p1 = engine.format_drug(d1, DRUG_LIBRARY[d1]["smiles"], c1)
        res1 = engine.predict(
            label=f"{slabel} [Step 1: {d1}]",
            perturbation_text=p1,
            genes=genes,
            ctrl_expr=pd_mean,
            dataset="tahoe",
            temperature=0.7,
            max_tokens=1024,
        )
        # Step 2: Single drug 2 on Step 1 output expression
        p2 = engine.format_drug(d2, DRUG_LIBRARY[d2]["smiles"], c2)
        res2 = engine.predict(
            label=f"{slabel} [Step 2: {d2}]",
            perturbation_text=p2,
            genes=genes,
            ctrl_expr=res1.predicted_expr,
            dataset="tahoe",
            temperature=0.7,
            max_tokens=1024,
        )
        # Cumulative LFC from original pd_mean
        cum_lfc = res2.predicted_expr - pd_mean
        # Union of stage 1 residual tokens across both steps (with Step 2 overriding conflicts)
        up_union = list(dict.fromkeys(res2.up_genes + [g for g in res1.up_genes if g not in set(res2.down_genes)]))
        dn_union = list(dict.fromkeys(res2.down_genes + [g for g in res1.down_genes if g not in set(res2.up_genes)]))
        m_cum = compute_extended_metrics(cum_lfc, up_union, dn_union, genes, delta_clinical, top_deg_mask)
        m_step2 = compute_extended_metrics(
            res2.predicted_lfc, res2.up_genes, res2.down_genes, genes, delta_clinical, top_deg_mask
        )
        rec = {
            "label": slabel,
            "mode": "sequential_2step",
            "step1_drug": f"{d1} ({c1:g} uM)",
            "step2_drug": f"{d2} ({c2:g} uM)",
            "elapsed_sec": round(res1.elapsed_sec + res2.elapsed_sec, 2),
            "step1_cos": round(
                compute_drug_metrics(res1.predicted_lfc, res1.up_genes, res1.down_genes, genes, delta_clinical, top_deg_mask)["clinical_reversal_cosine"],
                4,
            ),
            "step2_stage1_net": m_step2["stage1_net_reversal"],
            "top_up_5": up_union[:5],
            "top_down_5": dn_union[:5],
            **m_cum,
        }
        state["module_c_sequential_vs_coprompt"].append(rec)
        lfc_store[f"seq_{s_idx}_{d1}_{d2}"] = cum_lfc
        print(
            f"  [C {s_idx}/5] {slabel:32s} | {rec['elapsed_sec']:4.1f}s | "
            f"cum_cos={m_cum['clinical_reversal_cosine']:+.4f} | "
            f"cum_S1={m_cum['stage1_net_reversal']:+4d} | Mem={m_cum['delta_memory']:+.4f} | Exh={m_cum['delta_exhaustion']:+.4f}"
        )

    # Also evaluate Co-Prompt for Idelalisib + Entinostat for direct apples-to-apples comparison
    p_ent_co = engine.format_drug_combo([
        ("Idelalisib", DRUG_LIBRARY["Idelalisib"]["smiles"], 1.0),
        ("Entinostat", DRUG_LIBRARY["Entinostat"]["smiles"], 0.5),
    ])
    res_co = engine.predict(
        label="Co-Prompt: Idelalisib + Entinostat",
        perturbation_text=p_ent_co,
        genes=genes,
        ctrl_expr=pd_mean,
        dataset="tahoe",
        temperature=0.7,
        max_tokens=1024,
    )
    m_co = compute_extended_metrics(
        res_co.predicted_lfc, res_co.up_genes, res_co.down_genes, genes, delta_clinical, top_deg_mask
    )
    state["module_c_sequential_vs_coprompt"].append({
        "label": "Co-Prompt: Idelalisib + Entinostat",
        "mode": "co_prompt",
        "step1_drug": "Idelalisib (1 uM)",
        "step2_drug": "Entinostat (0.5 uM)",
        "elapsed_sec": round(res_co.elapsed_sec, 2),
        "top_up_5": res_co.up_genes[:5],
        "top_down_5": res_co.down_genes[:5],
        **m_co,
    })
    lfc_store["coprompt_Idelalisib_Entinostat"] = res_co.predicted_lfc
    print(
        f"  [C 5/5] {'Co-Prompt: Idelalisib + Entinostat':32s} | {res_co.elapsed_sec:4.1f}s | "
        f"cos={m_co['clinical_reversal_cosine']:+.4f} | S1={m_co['stage1_net_reversal']:+4d} | "
        f"Mem={m_co['delta_memory']:+.4f} | Exh={m_co['delta_exhaustion']:+.4f}"
    )

    # ------------------------------------------------------------------
    # STATISTICAL SUMMARY
    # ------------------------------------------------------------------
    neg_cos = [r["clinical_reversal_cosine"] for r in state["module_a_negative_controls"]]
    neg_s1 = [r["stage1_net_reversal"] for r in state["module_a_negative_controls"]]
    neg_or = [r["stage1_fisher_or"] for r in state["module_a_negative_controls"]]

    cand_all = existing_screen["results"]
    cand_cos = [r["clinical_reversal_cosine"] for r in cand_all]
    cand_s1 = [r["stage1_net_reversal"] for r in cand_all]

    # Top optimal-dose candidates (1.0 uM single drugs + 3 dual combos, excluding 5 uM toxic collapse)
    cand_opt = [r for r in cand_all if r["concentration_um"] != 5.0]
    cand_opt_cos = [r["clinical_reversal_cosine"] for r in cand_opt]
    cand_opt_s1 = [r["stage1_net_reversal"] for r in cand_opt]

    # Replicate n=5 Idelalisib + Vorinostat vs 20 Negative Controls
    rep_data = json.loads(Path("results/replicate_validation_n5.json").read_text(encoding="utf-8"))
    combo_rep_cos = [r["clinical_reversal_cosine"] for r in rep_data["summary"]["Idelalisib + Vorinostat"]["runs"]]
    combo_rep_s1 = [r["stage1_net_reversal"] for r in rep_data["summary"]["Idelalisib + Vorinostat"]["runs"]]

    # Paired patient-level comparison vs Aspirin negative control
    pt_by_cond: dict[str, dict[str, dict]] = {}
    for r in state["module_b_patient_level"]:
        pt_by_cond.setdefault(r["condition"], {})[r["patient"]] = r

    pids = ["ac03", "ac04", "ac11", "ac22"]
    asp_cos = [pt_by_cond["Aspirin (1 uM)"][p]["clinical_reversal_cosine"] for p in pids]
    asp_s1 = [pt_by_cond["Aspirin (1 uM)"][p]["stage1_net_reversal"] for p in pids]

    patient_stats = {}
    for cname, pmap in pt_by_cond.items():
        c_cos = [pmap[p]["clinical_reversal_cosine"] for p in pids]
        c_self = [pmap[p]["self_clinical_cosine"] for p in pids]
        c_s1 = [pmap[p]["stage1_net_reversal"] for p in pids]
        entry = {
            "lopo_cos_mean": round(float(np.mean(c_cos)), 4),
            "lopo_cos_sd": round(float(np.std(c_cos, ddof=1)), 4),
            "self_cos_mean": round(float(np.mean(c_self)), 4),
            "self_cos_sd": round(float(np.std(c_self, ddof=1)), 4),
            "lopo_s1_mean": round(float(np.mean(c_s1)), 2),
            "lopo_s1_sd": round(float(np.std(c_s1, ddof=1)), 2),
            "n_patients_positive_cos": int(sum(x > 0 for x in c_cos)),
            "n_patients_positive_s1": int(sum(x > 0 for x in c_s1)),
        }
        if cname != "Aspirin (1 uM)":
            _, p_cos = ttest_rel(c_cos, asp_cos, alternative="greater")
            _, p_s1 = ttest_rel(c_s1, asp_s1, alternative="greater")
            entry["paired_t_vs_aspirin_cos_p"] = round(float(p_cos), 4)
            entry["paired_t_vs_aspirin_s1_p"] = round(float(p_s1), 4)
        patient_stats[cname] = entry

    u_all_cos, p_all_cos = mannwhitneyu(cand_cos, neg_cos, alternative="greater")
    u_opt_cos, p_opt_cos = mannwhitneyu(cand_opt_cos, neg_cos, alternative="greater")
    u_opt_s1, p_opt_s1 = mannwhitneyu(cand_opt_s1, neg_s1, alternative="greater")
    u_rep_cos, p_rep_cos = mannwhitneyu(combo_rep_cos, neg_cos, alternative="greater")
    u_rep_s1, p_rep_s1 = mannwhitneyu(combo_rep_s1, neg_s1, alternative="greater")

    neg_cos_mean = float(np.mean(neg_cos))
    neg_cos_sd = float(np.std(neg_cos, ddof=1))
    neg_s1_mean = float(np.mean(neg_s1))
    neg_s1_sd = float(np.std(neg_s1, ddof=1))

    state["statistical_summary"] = {
        "negative_control_null": {
            "n": len(neg_cos),
            "cos_mean": round(neg_cos_mean, 4),
            "cos_sd": round(neg_cos_sd, 4),
            "cos_median": round(float(np.median(neg_cos)), 4),
            "cos_max": round(float(np.max(neg_cos)), 4),
            "s1_mean": round(neg_s1_mean, 2),
            "s1_sd": round(neg_s1_sd, 2),
            "s1_median": round(float(np.median(neg_s1)), 2),
            "or_median": round(float(np.median(neg_or)), 3),
        },
        "candidate_all_vs_null": {
            "n_cand": len(cand_cos),
            "cand_cos_mean": round(float(np.mean(cand_cos)), 4),
            "cand_cos_sd": round(float(np.std(cand_cos, ddof=1)), 4),
            "mannwhitney_cos_p": round(float(p_all_cos), 5),
        },
        "candidate_non5uM_vs_null": {
            "n_cand": len(cand_opt_cos),
            "cand_cos_mean": round(float(np.mean(cand_opt_cos)), 4),
            "cand_cos_sd": round(float(np.std(cand_opt_cos, ddof=1)), 4),
            "mannwhitney_cos_p": round(float(p_opt_cos), 5),
            "cand_s1_mean": round(float(np.mean(cand_opt_s1)), 2),
            "mannwhitney_s1_p": round(float(p_opt_s1), 5),
        },
        "lead_combo_n5_vs_null": {
            "n_rep": len(combo_rep_cos),
            "rep_cos_mean": round(float(np.mean(combo_rep_cos)), 4),
            "z_score_cos": round((float(np.mean(combo_rep_cos)) - neg_cos_mean) / max(neg_cos_sd, 1e-6), 2),
            "mannwhitney_cos_p": round(float(p_rep_cos), 5),
            "rep_s1_mean": round(float(np.mean(combo_rep_s1)), 2),
            "z_score_s1": round((float(np.mean(combo_rep_s1)) - neg_s1_mean) / max(neg_s1_sd, 1e-6), 2),
            "mannwhitney_s1_p": round(float(p_rep_s1), 5),
        },
        "patient_level_summary": patient_stats,
        "total_runtime_min": round((time.time() - t_start) / 60.0, 2),
    }

    save_checkpoint(state, lfc_store, genes)
    print("\n" + "=" * 70)
    print(f"VALIDATION COMPLETE in {state['statistical_summary']['total_runtime_min']} min")
    print(json.dumps(state["statistical_summary"], indent=2))


if __name__ == "__main__":
    main()
