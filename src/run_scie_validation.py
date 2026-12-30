"""Cross-Cohort Statistical and External Clinical Validation Suite (Parts A & B).

Part A (Statistical Rigor for Sequential & Lead Regimens on GSE151511):
  Completes n = 5 independent stochastic replicates (temperature = 0.7) for all five
  in-distribution sequential two-step regimens plus Co-Prompt Idelalisib + Entinostat
  (reusing rep 1 from biorxiv_validation.json / kinome_closed_loop.json and running
  reps 2-5), then computes:
    - Exact Mann-Whitney U, Welch's t-test, and Cohen's d vs the 20-drug null
    - Direct forward vs reverse order-dependence test (Idel->Vori vs Vori->Idel, n=5 each)
    - Benjamini-Hochberg FDR q-values across all 11 n=5 regimens in the study

Part B (Independent External Clinical Cohort Cross-Validation on GSE197268):
  Haradhvala et al., Nature Medicine 28, 1848-1859 (2022) — 30 response-evaluable
  primary infusion products (99,130 QC-passing cells) spanning BOTH Axi-cel (CD28z, 17 pts)
  and Tisa-cel (4-1BBz, 13 pts):
    - B1: 10 candidate regimens + 10 negative-control drugs on GSE197268 All-30 NR baseline
    - B2: 6 key regimens (incl. Aspirin control) separately on Axi-cel NR and Tisa-cel NR
    - Cross-cohort ranking concordance between GSE151511 and GSE197268

Saves incremental checkpoints to `results/scie_validation.json` and
`results/scie_validation_lfcs.npz`.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu, pearsonr, spearmanr, ttest_ind

from cellgemma_drug_engine import CellGemmaDrugEngine, canonicalize_smiles
from run_biorxiv_validation import NEGATIVE_CONTROL_DRUGS, compute_extended_metrics
from run_drug_screen import DRUG_LIBRARY
from run_kinome_closed_loop import KINOME_DRUGS

RESULTS_DIR = Path("results")
OUT_JSON = RESULTS_DIR / "scie_validation.json"
OUT_NPZ = RESULTS_DIR / "scie_validation_lfcs.npz"

ALL_SMILES: dict[str, str] = {
    **{k: v["smiles"] for k, v in DRUG_LIBRARY.items()},
    **{k: v["smiles"] for k, v in KINOME_DRUGS.items()},
    **{d["name"]: d["smiles"] for d in NEGATIVE_CONTROL_DRUGS},
}

EXT_NEG_NAMES = [
    "Aspirin", "Acetaminophen", "Ibuprofen", "Caffeine", "Penicillin G",
    "Ciprofloxacin", "Omeprazole", "Loratadine", "Atorvastatin", "Furosemide",
]


def bh_fdr(pvals: list[float]) -> list[float]:
    """Benjamini-Hochberg FDR adjustment."""
    m = len(pvals)
    order = np.argsort(pvals)
    q = np.empty(m, dtype=float)
    prev = 1.0
    for rank_rev, idx in enumerate(order[::-1]):
        rank = m - rank_rev
        val = min(prev, pvals[idx] * m / rank)
        q[idx] = val
        prev = val
    return [round(float(x), 5) for x in q]


def cohens_d(a: list[float], b: list[float]) -> float:
    a_arr, b_arr = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    na, nb = len(a_arr), len(b_arr)
    va, vb = np.var(a_arr, ddof=1), np.var(b_arr, ddof=1)
    pooled = np.sqrt(((na - 1) * va + (nb - 1) * vb) / max(na + nb - 2, 1))
    return float((np.mean(a_arr) - np.mean(b_arr)) / pooled) if pooled > 0 else 0.0


def run_regimen(
    engine: CellGemmaDrugEngine,
    spec: dict,
    genes: list[str],
    ctrl_expr: np.ndarray,
    delta_target: np.ndarray,
    top_deg_mask: np.ndarray,
) -> tuple[dict, np.ndarray]:
    """Run either a single-drug, co-prompt, or sequential 2-step regimen."""
    mode = spec["mode"]
    if mode == "single":
        d1, c1 = spec["drugs"][0]
        ptext = engine.format_drug(d1, ALL_SMILES[d1], c1)
        res = engine.predict(spec["label"], ptext, genes, ctrl_expr, dataset="tahoe", temperature=0.7, max_tokens=1024)
        lfc = res.predicted_lfc
        up, dn = res.up_genes, res.down_genes
        elapsed = res.elapsed_sec
    elif mode == "co_prompt":
        pairs = [(d, ALL_SMILES[d], c) for d, c in spec["drugs"]]
        ptext = engine.format_drug_combo(pairs)
        res = engine.predict(spec["label"], ptext, genes, ctrl_expr, dataset="tahoe", temperature=0.7, max_tokens=1024)
        lfc = res.predicted_lfc
        up, dn = res.up_genes, res.down_genes
        elapsed = res.elapsed_sec
    elif mode == "sequential_2step":
        (d1, c1), (d2, c2) = spec["drugs"]
        res1 = engine.predict(
            f"{spec['label']} [S1:{d1}]",
            engine.format_drug(d1, ALL_SMILES[d1], c1),
            genes,
            ctrl_expr,
            dataset="tahoe",
            temperature=0.7,
            max_tokens=1024,
        )
        res2 = engine.predict(
            f"{spec['label']} [S2:{d2}]",
            engine.format_drug(d2, ALL_SMILES[d2], c2),
            genes,
            res1.predicted_expr,
            dataset="tahoe",
            temperature=0.7,
            max_tokens=1024,
        )
        lfc = res2.predicted_expr - ctrl_expr
        up = list(dict.fromkeys(res2.up_genes + [g for g in res1.up_genes if g not in set(res2.down_genes)]))
        dn = list(dict.fromkeys(res2.down_genes + [g for g in res1.down_genes if g not in set(res2.up_genes)]))
        elapsed = res1.elapsed_sec + res2.elapsed_sec
    else:
        raise ValueError(f"Unknown mode: {mode}")

    m = compute_extended_metrics(lfc, up, dn, genes, delta_target, top_deg_mask)
    rec = {
        "label": spec["label"],
        "mode": mode,
        "elapsed_sec": round(elapsed, 2),
        "top_up_6": up[:6],
        "top_down_6": dn[:6],
        **m,
    }
    return rec, lfc


def save_checkpoint(state: dict, lfcs: dict[str, np.ndarray], genes: list[str]) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    np.savez_compressed(OUT_NPZ, genes=np.array(genes), **lfcs)


def main() -> None:
    t0 = time.time()
    for name, smi in ALL_SMILES.items():
        canonicalize_smiles(smi)
    print(f"[RDKit] Verified {len(ALL_SMILES)} unique compound SMILES.")

    # Load Discovery Cohort (GSE151511) & External Validation Cohort (GSE197268)
    d15 = np.load("data/gse151511_processed.npz", allow_pickle=True)
    d19 = np.load("data/gse197268_processed.npz", allow_pickle=True)
    genes = [str(g) for g in d15["genes"]]
    assert [str(g) for g in d19["genes"]] == genes, "Gene vocabulary mismatch!"

    pd15 = d15["pd_mean"].astype(np.float32)
    delta15 = d15["delta_clinical"].astype(np.float32)
    mask15 = np.zeros(len(genes), dtype=bool)
    mask15[np.argsort(np.abs(delta15))[::-1][:500]] = True

    cohorts19 = {
        "all_30": (d19["all_nr_mean"].astype(np.float32), d19["delta_all"].astype(np.float32)),
        "axicel_17": (d19["axicel_nr_mean"].astype(np.float32), d19["delta_axicel"].astype(np.float32)),
        "tisacel_13": (d19["tisacel_nr_mean"].astype(np.float32), d19["delta_tisacel"].astype(np.float32)),
    }
    masks19 = {}
    for ck, (_, dvec) in cohorts19.items():
        m = np.zeros(len(genes), dtype=bool)
        m[np.argsort(np.abs(dvec))[::-1][:500]] = True
        masks19[ck] = m

    # Load existing rep 1 and 20-drug null results
    bval = json.loads(Path("results/biorxiv_validation.json").read_text(encoding="utf-8"))
    kl = json.loads(Path("results/kinome_closed_loop.json").read_text(encoding="utf-8"))
    rep_prev = json.loads(Path("results/replicate_validation_n5.json").read_text(encoding="utf-8"))

    neg_cos = [r["clinical_reversal_cosine"] for r in bval["module_a_negative_controls"]]
    neg_s1 = [r["stage1_net_reversal"] for r in bval["module_a_negative_controls"]]
    neg_mem = [r["delta_memory"] for r in bval["module_a_negative_controls"]]
    neg_rej = [r["rejuv_score"] for r in bval["module_a_negative_controls"]]

    bval_c_map = {r["label"]: r for r in bval["module_c_sequential_vs_coprompt"]}
    kl_c_map = {r["label"]: r for r in kl["combinations"]}

    engine = CellGemmaDrugEngine()
    engine.load_llm()
    engine.load_decoder("tahoe")

    if OUT_JSON.exists():
        state = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        print(f"[Resume] Loaded existing checkpoint with {len(state.get('part_a_sequential_replicates_n5', {}))} Part A regimens.")
    else:
        state = {
            "metadata": {
                "model": "galinilin/cellgemma-e4b-MLX-8bit",
                "decoder": "google/cellgemma-e4b decoders/tahoe",
                "temperature": 0.7,
                "discovery_cohort": "GSE151511 (Deng et al., Nature Medicine 2020, 8 pts)",
                "external_cohort": "GSE197268 (Haradhvala et al., Nature Medicine 2022, 30 pts, 99,130 QC cells)",
            },
            "part_a_sequential_replicates_n5": {},
            "part_a_order_dependence_test": {},
            "part_a_all_n5_fdr_table": [],
            "part_b_gse197268_all30_candidates": [],
            "part_b_gse197268_all30_neg_controls": [],
            "part_b_gse197268_product_stratified": {"axicel_17": [], "tisacel_13": []},
            "part_b_cross_cohort_summary": {},
        }
    lfcs: dict[str, np.ndarray] = {}
    if OUT_NPZ.exists():
        prev_npz = np.load(OUT_NPZ, allow_pickle=True)
        for k in prev_npz.files:
            if k != "genes":
                lfcs[k] = prev_npz[k]

    # ------------------------------------------------------------------
    # PART A: Complete n = 5 Replicates for 5 Sequential + 1 Co-Prompt Regimen
    # ------------------------------------------------------------------
    print("\n" + "=" * 72)
    print("PART A: Completing n = 5 Stochastic Replicates (Sequential + Idel+Ent)")
    print("=" * 72)
    part_a_specs = [
        {"label": "Seq: Idelalisib -> Entinostat", "mode": "sequential_2step", "drugs": [("Idelalisib", 1.0), ("Entinostat", 0.5)], "rep1": bval_c_map["Seq: Idelalisib -> Entinostat"]},
        {"label": "Seq: Idelalisib -> CHIR-99021", "mode": "sequential_2step", "drugs": [("Idelalisib", 1.0), ("CHIR-99021", 1.0)], "rep1": kl_c_map["Seq: Idelalisib -> CHIR-99021"]},
        {"label": "Seq: Idelalisib -> Silmitasertib", "mode": "sequential_2step", "drugs": [("Idelalisib", 1.0), ("Silmitasertib", 1.0)], "rep1": kl_c_map["Seq: Idelalisib -> Silmitasertib"]},
        {"label": "Seq: Idelalisib -> Vorinostat", "mode": "sequential_2step", "drugs": [("Idelalisib", 1.0), ("Vorinostat", 0.5)], "rep1": bval_c_map["Seq: Idelalisib -> Vorinostat"]},
        {"label": "Seq: Vorinostat -> Idelalisib", "mode": "sequential_2step", "drugs": [("Vorinostat", 0.5), ("Idelalisib", 1.0)], "rep1": bval_c_map["Seq: Vorinostat -> Idelalisib"]},
        {"label": "Co-Prompt: Idelalisib + Entinostat", "mode": "co_prompt", "drugs": [("Idelalisib", 1.0), ("Entinostat", 0.5)], "rep1": bval_c_map["Co-Prompt: Idelalisib + Entinostat"]},
    ]

    for spec in part_a_specs:
        lbl = spec["label"]
        if lbl in state["part_a_sequential_replicates_n5"] and state["part_a_sequential_replicates_n5"][lbl].get("n") == 5:
            print(f"  [Skip cached Part A] {lbl}")
            continue
        runs = [{"rep": 1, "source": "existing", **{k: v for k, v in spec["rep1"].items() if k in (
            "clinical_reversal_cosine", "stage1_net_reversal", "delta_memory",
            "delta_exhaustion", "delta_cytotoxicity", "rejuv_score", "sweetspot_score",
            "stage1_fisher_or", "stage1_fisher_p", "elapsed_sec"
        )}}]
        print(f"\n[{lbl}] (rep 1 existing: cos={runs[0]['clinical_reversal_cosine']:+.4f}, S1={runs[0]['stage1_net_reversal']:+d}, Mem={runs[0]['delta_memory']:+.4f}, Rej={runs[0]['rejuv_score']:+.4f})")
        for rep_i in range(2, 6):
            rec, lfc = run_regimen(engine, spec, genes, pd15, delta15, mask15)
            rec["rep"] = rep_i
            runs.append(rec)
            k_clean = lbl.replace(" ", "_").replace(":", "").replace("->", "to").replace("+", "plus").replace("-", "_")
            lfcs[f"partA_{k_clean}_rep{rep_i}"] = lfc
            print(
                f"  rep {rep_i}/5 | {rec['elapsed_sec']:4.1f}s | cos={rec['clinical_reversal_cosine']:+.4f} | "
                f"S1={rec['stage1_net_reversal']:+4d} | Mem={rec['delta_memory']:+.4f} | "
                f"Exh={rec['delta_exhaustion']:+.4f} | Rej={rec['rejuv_score']:+.4f}"
            )

        cos_v = [r["clinical_reversal_cosine"] for r in runs]
        s1_v = [r["stage1_net_reversal"] for r in runs]
        mem_v = [r["delta_memory"] for r in runs]
        exh_v = [r["delta_exhaustion"] for r in runs]
        cyto_v = [r["delta_cytotoxicity"] for r in runs]
        rej_v = [r["rejuv_score"] for r in runs]

        _, mw_cos_p = mannwhitneyu(cos_v, neg_cos, alternative="greater")
        _, mw_s1_p = mannwhitneyu(s1_v, neg_s1, alternative="greater")
        _, mw_mem_p = mannwhitneyu(mem_v, neg_mem, alternative="greater")
        _, mw_rej_p = mannwhitneyu(rej_v, neg_rej, alternative="greater")
        _, wt_cos_p = ttest_ind(cos_v, neg_cos, equal_var=False, alternative="greater")
        _, wt_rej_p = ttest_ind(rej_v, neg_rej, equal_var=False, alternative="greater")

        summary_obj = {
            "n": 5,
            "mode": spec["mode"],
            "cos_mean": round(float(np.mean(cos_v)), 4),
            "cos_sd": round(float(np.std(cos_v, ddof=1)), 4),
            "s1_mean": round(float(np.mean(s1_v)), 2),
            "s1_sd": round(float(np.std(s1_v, ddof=1)), 2),
            "mem_mean": round(float(np.mean(mem_v)), 4),
            "mem_sd": round(float(np.std(mem_v, ddof=1)), 4),
            "exh_mean": round(float(np.mean(exh_v)), 4),
            "exh_sd": round(float(np.std(exh_v, ddof=1)), 4),
            "cyto_mean": round(float(np.mean(cyto_v)), 4),
            "cyto_sd": round(float(np.std(cyto_v, ddof=1)), 4),
            "rejuv_mean": round(float(np.mean(rej_v)), 4),
            "rejuv_sd": round(float(np.std(rej_v, ddof=1)), 4),
            "cohens_d_cos_vs_null": round(cohens_d(cos_v, neg_cos), 3),
            "cohens_d_rejuv_vs_null": round(cohens_d(rej_v, neg_rej), 3),
            "mw_cos_p": round(float(mw_cos_p), 5),
            "mw_s1_p": round(float(mw_s1_p), 5),
            "mw_mem_p": round(float(mw_mem_p), 5),
            "mw_rejuv_p": round(float(mw_rej_p), 5),
            "welch_cos_p": round(float(wt_cos_p), 5),
            "welch_rejuv_p": round(float(wt_rej_p), 5),
            "runs": runs,
        }
        state["part_a_sequential_replicates_n5"][lbl] = summary_obj
        print(
            f"  ==> SUMMARY {lbl} (n=5): cos={summary_obj['cos_mean']:+.4f}+/-{summary_obj['cos_sd']:.4f} (MW p={mw_cos_p:.4f}) | "
            f"S1={summary_obj['s1_mean']:+.1f}+/-{summary_obj['s1_sd']:.1f} (MW p={mw_s1_p:.4f}) | "
            f"Mem={summary_obj['mem_mean']:+.4f} (MW p={mw_mem_p:.4f}) | Rej={summary_obj['rejuv_mean']:+.4f} (MW p={mw_rej_p:.4f})"
        )
        save_checkpoint(state, lfcs, genes)

    # Direct Order-Dependence Test (Forward vs Reverse, n=5 each)
    fwd = state["part_a_sequential_replicates_n5"]["Seq: Idelalisib -> Vorinostat"]["runs"]
    rev = state["part_a_sequential_replicates_n5"]["Seq: Vorinostat -> Idelalisib"]["runs"]
    order_tests = {}
    for metric_key, short in [
        ("clinical_reversal_cosine", "cos"),
        ("stage1_net_reversal", "s1"),
        ("delta_memory", "mem"),
        ("rejuv_score", "rejuv"),
    ]:
        fv = [r[metric_key] for r in fwd]
        rv = [r[metric_key] for r in rev]
        _, p_mw = mannwhitneyu(fv, rv, alternative="greater")
        _, p_wt = ttest_ind(fv, rv, equal_var=False, alternative="greater")
        order_tests[short] = {
            "fwd_mean": round(float(np.mean(fv)), 4),
            "fwd_sd": round(float(np.std(fv, ddof=1)), 4),
            "rev_mean": round(float(np.mean(rv)), 4),
            "rev_sd": round(float(np.std(rv, ddof=1)), 4),
            "cohens_d": round(cohens_d(fv, rv), 3),
            "mw_p_one_sided": round(float(p_mw), 5),
            "welch_p_one_sided": round(float(p_wt), 5),
        }
    state["part_a_order_dependence_test"] = order_tests
    print("\n=== Forward (Idel->Vori) vs Reverse (Vori->Idel) n=5 Order Test ===")
    print(json.dumps(order_tests, indent=2))

    # Build unified 11-regimen n=5 table with Benjamini-Hochberg FDR q-values
    fdr_rows = []
    # 3 previous n=5 conditions from replicate_validation_n5.json
    prev_specs = [
        ("Idelalisib + Vorinostat", "Co-Prompt: Idelalisib + Vorinostat", "co_prompt"),
        ("Idelalisib (1 uM)", "Single: Idelalisib (1 uM)", "single"),
        ("Vorinostat (5 uM)", "Single: Vorinostat (5 uM)", "single"),
    ]
    for raw_name, disp_name, mode_name in prev_specs:
        runs = rep_prev["summary"][raw_name]["runs"]
        cv = [r["clinical_reversal_cosine"] for r in runs]
        sv = [r["stage1_net_reversal"] for r in runs]
        mv = [r["delta_memory"] for r in runs]
        rv = [r["rejuv_score"] for r in runs]
        fdr_rows.append({
            "regimen": disp_name,
            "mode": mode_name,
            "cos_mean": round(float(np.mean(cv)), 4), "cos_sd": round(float(np.std(cv, ddof=1)), 4),
            "s1_mean": round(float(np.mean(sv)), 2), "s1_sd": round(float(np.std(sv, ddof=1)), 2),
            "mem_mean": round(float(np.mean(mv)), 4), "rejuv_mean": round(float(np.mean(rv)), 4),
            "mw_cos_p": round(float(mannwhitneyu(cv, neg_cos, alternative="greater")[1]), 5),
            "mw_s1_p": round(float(mannwhitneyu(sv, neg_s1, alternative="greater")[1]), 5),
            "mw_mem_p": round(float(mannwhitneyu(mv, neg_mem, alternative="greater")[1]), 5),
            "mw_rejuv_p": round(float(mannwhitneyu(rv, neg_rej, alternative="greater")[1]), 5),
            "cohens_d_cos": round(cohens_d(cv, neg_cos), 3),
            "cohens_d_rejuv": round(cohens_d(rv, neg_rej), 3),
        })
    # 2 previous kinome single agents
    for dname in ["Umbralisib", "Silmitasertib"]:
        runs = kl["replicates_n5"][dname]["runs"]
        cv = [r["clinical_reversal_cosine"] for r in runs]
        sv = [r["stage1_net_reversal"] for r in runs]
        mv = [r["delta_memory"] for r in runs]
        rv = [r["rejuv_score"] for r in runs]
        fdr_rows.append({
            "regimen": f"Single: {dname} (1 uM)",
            "mode": "single",
            "cos_mean": round(float(np.mean(cv)), 4), "cos_sd": round(float(np.std(cv, ddof=1)), 4),
            "s1_mean": round(float(np.mean(sv)), 2), "s1_sd": round(float(np.std(sv, ddof=1)), 2),
            "mem_mean": round(float(np.mean(mv)), 4), "rejuv_mean": round(float(np.mean(rv)), 4),
            "mw_cos_p": round(float(mannwhitneyu(cv, neg_cos, alternative="greater")[1]), 5),
            "mw_s1_p": round(float(mannwhitneyu(sv, neg_s1, alternative="greater")[1]), 5),
            "mw_mem_p": round(float(mannwhitneyu(mv, neg_mem, alternative="greater")[1]), 5),
            "mw_rejuv_p": round(float(mannwhitneyu(rv, neg_rej, alternative="greater")[1]), 5),
            "cohens_d_cos": round(cohens_d(cv, neg_cos), 3),
            "cohens_d_rejuv": round(cohens_d(rv, neg_rej), 3),
        })
    # 6 new Part A regimens
    for lbl, obj in state["part_a_sequential_replicates_n5"].items():
        fdr_rows.append({
            "regimen": lbl,
            "mode": obj["mode"],
            "cos_mean": obj["cos_mean"], "cos_sd": obj["cos_sd"],
            "s1_mean": obj["s1_mean"], "s1_sd": obj["s1_sd"],
            "mem_mean": obj["mem_mean"], "rejuv_mean": obj["rejuv_mean"],
            "mw_cos_p": obj["mw_cos_p"],
            "mw_s1_p": obj["mw_s1_p"],
            "mw_mem_p": obj["mw_mem_p"],
            "mw_rejuv_p": obj["mw_rejuv_p"],
            "cohens_d_cos": obj["cohens_d_cos_vs_null"],
            "cohens_d_rejuv": obj["cohens_d_rejuv_vs_null"],
        })

    q_cos = bh_fdr([r["mw_cos_p"] for r in fdr_rows])
    q_s1 = bh_fdr([r["mw_s1_p"] for r in fdr_rows])
    q_mem = bh_fdr([r["mw_mem_p"] for r in fdr_rows])
    q_rej = bh_fdr([r["mw_rejuv_p"] for r in fdr_rows])
    for r, qc, qs, qm, qr in zip(fdr_rows, q_cos, q_s1, q_mem, q_rej):
        r["fdr_q_cos"] = qc
        r["fdr_q_s1"] = qs
        r["fdr_q_mem"] = qm
        r["fdr_q_rejuv"] = qr
    state["part_a_all_n5_fdr_table"] = fdr_rows
    save_checkpoint(state, lfcs, genes)

    # ------------------------------------------------------------------
    # PART B1: External Cohort GSE197268 (All 30 patients, 99,130 QC cells)
    # ------------------------------------------------------------------
    print("\n" + "=" * 72)
    print("PART B1: External Cohort GSE197268 All-30 NR Reversal + 10-Drug Null")
    print("=" * 72)
    all30_nr, delta_all30 = cohorts19["all_30"]
    mask_all30 = masks19["all_30"]

    ext_cand_specs = [
        {"label": "Co-Prompt: Idelalisib + Vorinostat", "mode": "co_prompt", "drugs": [("Idelalisib", 1.0), ("Vorinostat", 0.5)]},
        {"label": "Co-Prompt: Idelalisib + Entinostat", "mode": "co_prompt", "drugs": [("Idelalisib", 1.0), ("Entinostat", 0.5)]},
        {"label": "Co-Prompt: Trametinib + Vorinostat", "mode": "co_prompt", "drugs": [("Trametinib", 1.0), ("Vorinostat", 0.5)]},
        {"label": "Seq: Idelalisib -> Entinostat", "mode": "sequential_2step", "drugs": [("Idelalisib", 1.0), ("Entinostat", 0.5)]},
        {"label": "Seq: Idelalisib -> CHIR-99021", "mode": "sequential_2step", "drugs": [("Idelalisib", 1.0), ("CHIR-99021", 1.0)]},
        {"label": "Seq: Idelalisib -> Silmitasertib", "mode": "sequential_2step", "drugs": [("Idelalisib", 1.0), ("Silmitasertib", 1.0)]},
        {"label": "Seq: Idelalisib -> Vorinostat", "mode": "sequential_2step", "drugs": [("Idelalisib", 1.0), ("Vorinostat", 0.5)]},
        {"label": "Seq: Vorinostat -> Idelalisib", "mode": "sequential_2step", "drugs": [("Vorinostat", 0.5), ("Idelalisib", 1.0)]},
        {"label": "Single: Idelalisib (1 uM)", "mode": "single", "drugs": [("Idelalisib", 1.0)]},
        {"label": "Single: Silmitasertib (1 uM)", "mode": "single", "drugs": [("Silmitasertib", 1.0)]},
    ]

    for idx, spec in enumerate(ext_cand_specs, 1):
        rec, lfc = run_regimen(engine, spec, genes, all30_nr, delta_all30, mask_all30)
        # Also score cross-projection onto GSE151511 top-500 clinical vector
        a15, b15 = lfc[mask15], delta15[mask15]
        cos_on_15 = float(np.dot(a15, b15) / (np.linalg.norm(a15) * np.linalg.norm(b15))) if np.linalg.norm(a15) > 0 else 0.0
        rec["cross_cos_on_gse151511"] = round(cos_on_15, 4)
        state["part_b_gse197268_all30_candidates"].append(rec)
        k_clean = spec["label"].replace(" ", "_").replace(":", "").replace("->", "to").replace("+", "plus").replace("-", "_").replace("(", "").replace(")", "")
        lfcs[f"ext_all30_{k_clean}"] = lfc
        print(
            f"  [B1 {idx:2d}/10] {spec['label']:34s} | {rec['elapsed_sec']:4.1f}s | "
            f"cos19={rec['clinical_reversal_cosine']:+.4f} | cos15={cos_on_15:+.4f} | "
            f"S1={rec['stage1_net_reversal']:+4d} | Mem={rec['delta_memory']:+.4f} | Exh={rec['delta_exhaustion']:+.4f}"
        )
    save_checkpoint(state, lfcs, genes)

    print("\n--- GSE197268 All-30 Negative Controls (10 FDA drugs) ---")
    for idx, dname in enumerate(EXT_NEG_NAMES, 1):
        spec = {"label": f"{dname} (1 uM)", "mode": "single", "drugs": [(dname, 1.0)]}
        rec, lfc = run_regimen(engine, spec, genes, all30_nr, delta_all30, mask_all30)
        state["part_b_gse197268_all30_neg_controls"].append(rec)
        lfcs[f"ext_all30_neg_{dname.replace(' ', '_')}"] = lfc
        print(
            f"  [Neg {idx:2d}/10] {dname:16s} | {rec['elapsed_sec']:4.1f}s | "
            f"cos19={rec['clinical_reversal_cosine']:+.4f} | S1={rec['stage1_net_reversal']:+4d} | "
            f"Mem={rec['delta_memory']:+.4f} | Exh={rec['delta_exhaustion']:+.4f}"
        )
    save_checkpoint(state, lfcs, genes)

    # ------------------------------------------------------------------
    # PART B2: Product-Stratified External Cohorts (Axi-cel CD28z & Tisa-cel 4-1BBz)
    # ------------------------------------------------------------------
    print("\n" + "=" * 72)
    print("PART B2: Product-Stratified External Cross-Validation (Axi-cel vs Tisa-cel)")
    print("=" * 72)
    prod_specs = [
        {"label": "Co-Prompt: Idelalisib + Vorinostat", "mode": "co_prompt", "drugs": [("Idelalisib", 1.0), ("Vorinostat", 0.5)]},
        {"label": "Co-Prompt: Idelalisib + Entinostat", "mode": "co_prompt", "drugs": [("Idelalisib", 1.0), ("Entinostat", 0.5)]},
        {"label": "Seq: Idelalisib -> Entinostat", "mode": "sequential_2step", "drugs": [("Idelalisib", 1.0), ("Entinostat", 0.5)]},
        {"label": "Seq: Idelalisib -> CHIR-99021", "mode": "sequential_2step", "drugs": [("Idelalisib", 1.0), ("CHIR-99021", 1.0)]},
        {"label": "Seq: Idelalisib -> Silmitasertib", "mode": "sequential_2step", "drugs": [("Idelalisib", 1.0), ("Silmitasertib", 1.0)]},
        {"label": "Control: Aspirin (1 uM)", "mode": "single", "drugs": [("Aspirin", 1.0)]},
    ]
    for ck in ["axicel_17", "tisacel_13"]:
        nr_vec, d_vec = cohorts19[ck]
        m_vec = masks19[ck]
        print(f"\n--- Cohort: {ck} ---")
        for spec in prod_specs:
            rec, lfc = run_regimen(engine, spec, genes, nr_vec, d_vec, m_vec)
            state["part_b_gse197268_product_stratified"][ck].append(rec)
            k_clean = spec["label"].replace(" ", "_").replace(":", "").replace("->", "to").replace("+", "plus").replace("-", "_").replace("(", "").replace(")", "")
            lfcs[f"ext_{ck}_{k_clean}"] = lfc
            print(
                f"  [{ck:10s}] {spec['label']:34s} | {rec['elapsed_sec']:4.1f}s | "
                f"cos={rec['clinical_reversal_cosine']:+.4f} | S1={rec['stage1_net_reversal']:+4d} | "
                f"Mem={rec['delta_memory']:+.4f} | Exh={rec['delta_exhaustion']:+.4f} | Rej={rec['rejuv_score']:+.4f}"
            )
        save_checkpoint(state, lfcs, genes)

    # ------------------------------------------------------------------
    # PART B SUMMARY & CROSS-COHORT CORRELATION
    # ------------------------------------------------------------------
    ext_neg_cos = [r["clinical_reversal_cosine"] for r in state["part_b_gse197268_all30_neg_controls"]]
    ext_neg_s1 = [r["stage1_net_reversal"] for r in state["part_b_gse197268_all30_neg_controls"]]
    ext_neg_mem = [r["delta_memory"] for r in state["part_b_gse197268_all30_neg_controls"]]
    ext_neg_rej = [r["rejuv_score"] for r in state["part_b_gse197268_all30_neg_controls"]]

    # Compare PI3Kd-primed regimens (7 active regimens, excluding reverse control & single Silmitasertib) vs 10 external negative controls
    active_labels = {
        "Co-Prompt: Idelalisib + Vorinostat",
        "Co-Prompt: Idelalisib + Entinostat",
        "Co-Prompt: Trametinib + Vorinostat",
        "Seq: Idelalisib -> Entinostat",
        "Seq: Idelalisib -> CHIR-99021",
        "Seq: Idelalisib -> Silmitasertib",
        "Seq: Idelalisib -> Vorinostat",
    }
    ext_act = [r for r in state["part_b_gse197268_all30_candidates"] if r["label"] in active_labels]
    ext_act_cos = [r["clinical_reversal_cosine"] for r in ext_act]
    ext_act_s1 = [r["stage1_net_reversal"] for r in ext_act]
    ext_act_mem = [r["delta_memory"] for r in ext_act]
    ext_act_rej = [r["rejuv_score"] for r in ext_act]

    # Cross-cohort correlation of regimen metrics between GSE151511 (n=5 means / matched runs) and GSE197268 All-30
    fdr_map = {r["regimen"]: r for r in fdr_rows}
    ds = json.loads(Path("results/turritopsis_drug_screen.json").read_text(encoding="utf-8"))
    tram_15 = next(r for r in ds["results"] if r["label"] == "Trametinib + Vorinostat")
    g15_cos, g19_cos, g15_rej, g19_rej, g15_mem, g19_mem, matched_labels = [], [], [], [], [], [], []
    for r19 in state["part_b_gse197268_all30_candidates"]:
        lbl = r19["label"]
        if lbl in fdr_map:
            g15_cos.append(fdr_map[lbl]["cos_mean"])
            g15_rej.append(fdr_map[lbl]["rejuv_mean"])
            g15_mem.append(fdr_map[lbl]["mem_mean"])
            g19_cos.append(r19["clinical_reversal_cosine"])
            g19_rej.append(r19["rejuv_score"])
            g19_mem.append(r19["delta_memory"])
            matched_labels.append(lbl)
        elif lbl == "Co-Prompt: Trametinib + Vorinostat":
            g15_cos.append(tram_15["clinical_reversal_cosine"])
            g15_rej.append(tram_15["rejuv_score"])
            g15_mem.append(tram_15["delta_memory"])
            g19_cos.append(r19["clinical_reversal_cosine"])
            g19_rej.append(r19["rejuv_score"])
            g19_mem.append(r19["delta_memory"])
            matched_labels.append(lbl)

    # Also include the 10 matched negative controls for full 20-condition cross-cohort concordance!
    bval_neg_map = {f"{r['drug']} (1 uM)": r for r in bval["module_a_negative_controls"]}
    g15_cos_all, g19_cos_all, g15_rej_all, g19_rej_all = list(g15_cos), list(g19_cos), list(g15_rej), list(g19_rej)
    for r19 in state["part_b_gse197268_all30_neg_controls"]:
        r15 = bval_neg_map[r19["label"]]
        g15_cos_all.append(r15["clinical_reversal_cosine"])
        g19_cos_all.append(r19["clinical_reversal_cosine"])
        g15_rej_all.append(r15["rejuv_score"])
        g19_rej_all.append(r19["rejuv_score"])

    state["part_b_cross_cohort_summary"] = {
        "gse197268_all30_null_n10": {
            "cos_mean": round(float(np.mean(ext_neg_cos)), 4),
            "cos_sd": round(float(np.std(ext_neg_cos, ddof=1)), 4),
            "s1_mean": round(float(np.mean(ext_neg_s1)), 2),
            "s1_sd": round(float(np.std(ext_neg_s1, ddof=1)), 2),
            "mem_mean": round(float(np.mean(ext_neg_mem)), 4),
            "rejuv_mean": round(float(np.mean(ext_neg_rej)), 4),
        },
        "gse197268_all30_active_n7_vs_null_n10": {
            "act_cos_mean": round(float(np.mean(ext_act_cos)), 4),
            "act_cos_sd": round(float(np.std(ext_act_cos, ddof=1)), 4),
            "mw_cos_p": round(float(mannwhitneyu(ext_act_cos, ext_neg_cos, alternative="greater")[1]), 5),
            "act_s1_mean": round(float(np.mean(ext_act_s1)), 2),
            "mw_s1_p": round(float(mannwhitneyu(ext_act_s1, ext_neg_s1, alternative="greater")[1]), 5),
            "act_mem_mean": round(float(np.mean(ext_act_mem)), 4),
            "mw_mem_p": round(float(mannwhitneyu(ext_act_mem, ext_neg_mem, alternative="greater")[1]), 5),
            "act_rejuv_mean": round(float(np.mean(ext_act_rej)), 4),
            "mw_rejuv_p": round(float(mannwhitneyu(ext_act_rej, ext_neg_rej, alternative="greater")[1]), 5),
            "cohens_d_cos": round(cohens_d(ext_act_cos, ext_neg_cos), 3),
            "cohens_d_rejuv": round(cohens_d(ext_act_rej, ext_neg_rej), 3),
        },
        "cross_cohort_transfer_n20_conditions": {
            "n_conditions": len(g15_cos_all),
            "cos_pearson_r": round(float(pearsonr(g15_cos_all, g19_cos_all)[0]), 4),
            "cos_pearson_p": float(f"{pearsonr(g15_cos_all, g19_cos_all)[1]:.3e}"),
            "cos_spearman_rho": round(float(spearmanr(g15_cos_all, g19_cos_all)[0]), 4),
            "cos_spearman_p": float(f"{spearmanr(g15_cos_all, g19_cos_all)[1]:.3e}"),
            "rejuv_pearson_r": round(float(pearsonr(g15_rej_all, g19_rej_all)[0]), 4),
            "rejuv_pearson_p": float(f"{pearsonr(g15_rej_all, g19_rej_all)[1]:.3e}"),
            "rejuv_spearman_rho": round(float(spearmanr(g15_rej_all, g19_rej_all)[0]), 4),
            "rejuv_spearman_p": float(f"{spearmanr(g15_rej_all, g19_rej_all)[1]:.3e}"),
        },
        "total_runtime_min": round((time.time() - t0) / 60.0, 2),
    }

    save_checkpoint(state, lfcs, genes)
    print("\n" + "=" * 72)
    print(f"SCIE VALIDATION SUITE COMPLETE in {state['part_b_cross_cohort_summary']['total_runtime_min']} min")
    print(json.dumps(state["part_b_cross_cohort_summary"], indent=2))


if __name__ == "__main__":
    main()
