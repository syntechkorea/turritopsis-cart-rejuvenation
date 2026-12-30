"""Step 3: Quantitative Baseline, Ablation (AUROC/AUPRC), Residual-Only & 10,000-Permutation Benchmark.

Evaluates strictly leak-free CellGemma ablations and 10,000-iteration gene-label
permutation significance across both discovery (GSE151511) and external validation
(GSE197268 Axi-cel CD28z & Tisa-cel 4-1BBz) clinical CAR-T cohorts.

Saves outputs to `results/scie_benchmark_metrics.json`.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu

from cellgemma_drug_engine import CellGemmaDrugEngine

RESULTS_DIR = Path("results")
OUT_JSON = RESULTS_DIR / "scie_benchmark_metrics.json"


def compute_roc_pr(y_true: np.ndarray, scores: np.ndarray) -> dict:
    """Compute exact AUROC, AUPRC (average precision), ROC curve points, and bootstrap 95% CI."""
    y_true = np.asarray(y_true, dtype=int)
    scores = np.asarray(scores, dtype=float)
    n_pos = int(y_true.sum())
    n_neg = len(y_true) - n_pos

    # Constant/uninformative score tie handling: return exact random expectation
    if float(np.ptp(scores)) == 0.0:
        prevalence = float(n_pos / len(y_true))
        return {
            "auroc": 0.5,
            "auroc_ci95": [0.5, 0.5],
            "auprc": round(prevalence, 4),
            "precision_at_3": round(prevalence, 4),
            "precision_at_5": round(prevalence, 4),
            "mw_p": 0.5,
            "fpr": [0.0, 1.0],
            "tpr": [0.0, 1.0],
        }

    # Exact AUROC via Mann-Whitney U (handles ties properly)
    pos_scores = scores[y_true == 1]
    neg_scores = scores[y_true == 0]
    u_stat, mw_p = mannwhitneyu(pos_scores, neg_scores, alternative="greater")
    auroc = float(u_stat / (n_pos * n_neg))

    # ROC curve coordinates
    order = np.argsort(scores)[::-1]
    y_sorted = y_true[order]
    s_sorted = scores[order]
    tps = np.cumsum(y_sorted)
    fps = np.cumsum(1 - y_sorted)
    # Collapse tied thresholds
    distinct = np.r_[np.where(np.diff(s_sorted) != 0)[0], len(s_sorted) - 1]
    tpr = np.r_[0.0, tps[distinct] / n_pos]
    fpr = np.r_[0.0, fps[distinct] / n_neg]

    # Exact Average Precision (AUPRC)
    prec_at_k = tps / (tps + fps)
    auprc = float(np.sum(prec_at_k * y_sorted) / n_pos)

    # Precision@3 and Precision@5
    p_at_3 = float(np.mean(y_sorted[:3]))
    p_at_5 = float(np.mean(y_sorted[:5]))

    # Stratified 2,000-bootstrap 95% CI for AUROC
    rng = np.random.default_rng(42)
    boot_aucs = []
    for _ in range(2000):
        ps = rng.choice(pos_scores, size=n_pos, replace=True)
        ns = rng.choice(neg_scores, size=n_neg, replace=True)
        u_b, _ = mannwhitneyu(ps, ns, alternative="greater")
        boot_aucs.append(u_b / (n_pos * n_neg))
    ci_lo, ci_hi = np.percentile(boot_aucs, [2.5, 97.5])

    return {
        "auroc": round(auroc, 4),
        "auroc_ci95": [round(float(ci_lo), 4), round(float(ci_hi), 4)],
        "auprc": round(auprc, 4),
        "precision_at_3": round(p_at_3, 4),
        "precision_at_5": round(p_at_5, 4),
        "mw_p": round(float(mw_p), 5),
        "fpr": [round(float(x), 4) for x in fpr],
        "tpr": [round(float(x), 4) for x in tpr],
    }


def gene_permutation_test(
    lfc: np.ndarray,
    delta_clinical: np.ndarray,
    top_deg_mask: np.ndarray,
    n_perm: int = 10_000,
    seed: int = 42,
) -> dict:
    """10,000-iteration gene-label permutation test for clinical reversal cosine."""
    rng = np.random.default_rng(seed)
    b = delta_clinical[top_deg_mask].astype(np.float64)
    b_norm = float(np.linalg.norm(b))

    a_obs = lfc[top_deg_mask].astype(np.float64)
    a_norm = float(np.linalg.norm(a_obs))
    obs_cos = float(np.dot(a_obs, b) / (a_norm * b_norm)) if (a_norm > 0 and b_norm > 0) else 0.0

    # Sample 500 random genes without replacement from the 18,238-gene lfc vector
    n_genes = len(lfc)
    k = int(top_deg_mask.sum())
    lfc64 = lfc.astype(np.float64)
    perm_cos = np.empty(n_perm, dtype=np.float64)
    for i in range(n_perm):
        idx = rng.choice(n_genes, size=k, replace=False)
        ai = lfc64[idx]
        an = np.linalg.norm(ai)
        perm_cos[i] = np.dot(ai, b) / (an * b_norm) if an > 0 else 0.0

    p_emp = float((np.sum(perm_cos >= obs_cos) + 1) / (n_perm + 1))
    null_mean = float(np.mean(perm_cos))
    null_sd = float(np.std(perm_cos, ddof=1))
    z_score = float((obs_cos - null_mean) / null_sd) if null_sd > 0 else 0.0

    return {
        "obs_cos": round(obs_cos, 4),
        "perm_null_mean": round(null_mean, 4),
        "perm_null_sd": round(null_sd, 4),
        "perm_z": round(z_score, 2),
        "perm_p": float(f"{p_emp:.5f}"),
        "n_perm": n_perm,
    }


def main() -> None:
    d15 = np.load("data/gse151511_processed.npz", allow_pickle=True)
    d19 = np.load("data/gse197268_processed.npz", allow_pickle=True)
    genes = [str(g) for g in d15["genes"]]
    pd15 = d15["pd_mean"].astype(np.float32)
    delta15 = d15["delta_clinical"].astype(np.float32)
    mask15 = np.zeros(len(genes), dtype=bool)
    mask15[np.argsort(np.abs(delta15))[::-1][:500]] = True

    delta19_all = d19["delta_all"].astype(np.float32)
    delta19_axi = d19["delta_axicel"].astype(np.float32)
    delta19_tisa = d19["delta_tisacel"].astype(np.float32)
    mask19_axi = np.zeros(len(genes), dtype=bool)
    mask19_axi[np.argsort(np.abs(delta19_axi))[::-1][:500]] = True
    mask19_tisa = np.zeros(len(genes), dtype=bool)
    mask19_tisa[np.argsort(np.abs(delta19_tisa))[::-1][:500]] = True
    mask19_all = np.zeros(len(genes), dtype=bool)
    mask19_all[np.argsort(np.abs(delta19_all))[::-1][:500]] = True

    # Load Tahoe Mean-Shift Baseline vector
    engine = CellGemmaDrugEngine()
    _, mean_deltas = engine.load_decoder("tahoe")
    mean_vec = np.array([mean_deltas.get(g, 0.0) for g in genes], dtype=np.float32)
    ms_lfc_15 = np.maximum(0.0, pd15 + mean_vec) - pd15
    ms_lfc_axi = np.maximum(0.0, d19["axicel_nr_mean"].astype(np.float32) + mean_vec) - d19["axicel_nr_mean"].astype(np.float32)
    ms_lfc_tisa = np.maximum(0.0, d19["tisacel_nr_mean"].astype(np.float32) + mean_vec) - d19["tisacel_nr_mean"].astype(np.float32)

    bval = json.loads(Path("results/biorxiv_validation.json").read_text(encoding="utf-8"))
    scie = json.loads(Path("results/scie_validation.json").read_text(encoding="utf-8"))
    kl = json.loads(Path("results/kinome_closed_loop.json").read_text(encoding="utf-8"))
    rep_prev = json.loads(Path("results/replicate_validation_n5.json").read_text(encoding="utf-8"))

    # ------------------------------------------------------------------
    # 1. LEAK-FREE ABLATION BENCHMARK (AUROC / AUPRC)
    # ------------------------------------------------------------------
    # Task 1A: Regimen-level n=5 mean classification
    #   Positive class (n = 5): Forward PI3Kd-primed dual/sequential regimens
    #     (Seq: Idel->CHIR, Seq: Idel->Silm, Seq: Idel->Vori, Seq: Idel->Ent, Co-Prompt: Idel+Vori)
    #   Negative class (n = 20): 20 unrelated FDA negative-control small molecules
    # Task 1B (Strict): All 6 forward PI3Kd-primed regimens (including OOD Co-Prompt Idel+Ent)
    #   vs 20 negative controls + 4 single agents (n = 24 negatives)
    # Task 1C (Replicate-level, zero averaging): All 25 individual runs (5 forward regimens x 5 reps)
    #   vs 20 negative controls

    neg20 = bval["module_a_negative_controls"]
    fdr_map = {r["regimen"]: r for r in scie["part_a_all_n5_fdr_table"]}

    pos5_names = [
        "Seq: Idelalisib -> CHIR-99021",
        "Seq: Idelalisib -> Silmitasertib",
        "Seq: Idelalisib -> Vorinostat",
        "Seq: Idelalisib -> Entinostat",
        "Co-Prompt: Idelalisib + Vorinostat",
    ]
    pos6_names = pos5_names + ["Co-Prompt: Idelalisib + Entinostat"]
    single4_names = [
        "Single: Idelalisib (1 uM)",
        "Single: Umbralisib (1 uM)",
        "Single: Vorinostat (5 uM)",
        "Single: Silmitasertib (1 uM)",
    ]

    def eval_task(pos_recs: list[dict], neg_recs: list[dict]) -> dict:
        all_recs = pos_recs + neg_recs
        y = np.array([1] * len(pos_recs) + [0] * len(neg_recs), dtype=int)
        cos = np.array([r["cos"] for r in all_recs], dtype=float)
        s1 = np.array([r["s1"] for r in all_recs], dtype=float)
        mem = np.array([r["mem"] for r in all_recs], dtype=float)

        # Standardize each modality using ONLY the negative control distribution (unsupervised baseline z-scoring)
        neg_cos = np.array([r["cos"] for r in neg_recs], dtype=float)
        neg_s1 = np.array([r["s1"] for r in neg_recs], dtype=float)
        neg_mem = np.array([r["mem"] for r in neg_recs], dtype=float)
        z_cos = (cos - np.mean(neg_cos)) / max(np.std(neg_cos, ddof=1), 1e-6)
        z_s1 = (s1 - np.mean(neg_s1)) / max(np.std(neg_s1, ddof=1), 1e-6)
        z_mem = (mem - np.mean(neg_mem)) / max(np.std(neg_mem, ddof=1), 1e-6)

        dual_stage_z = (z_cos + z_s1) / 2.0
        tri_modal_z = (z_cos + z_s1 + z_mem) / 3.0
        mean_shift_const = np.zeros_like(cos)

        return {
            "n_pos": len(pos_recs),
            "n_neg": len(neg_recs),
            "tahoe_mean_shift_baseline": compute_roc_pr(y, mean_shift_const),
            "stage1_concordance_only": compute_roc_pr(y, s1),
            "stage2_cosine_only": compute_roc_pr(y, cos),
            "memory_foxo1_only": compute_roc_pr(y, mem),
            "cellgemma_dual_stage_cos_s1": compute_roc_pr(y, dual_stage_z),
            "cellgemma_composite_cos_s1_mem": compute_roc_pr(y, tri_modal_z),
        }

    neg20_recs = [
        {"name": r["drug"], "cos": r["clinical_reversal_cosine"], "s1": r["stage1_net_reversal"], "mem": r["delta_memory"]}
        for r in neg20
    ]
    pos5_recs = [
        {"name": nm, "cos": fdr_map[nm]["cos_mean"], "s1": fdr_map[nm]["s1_mean"], "mem": fdr_map[nm]["mem_mean"]}
        for nm in pos5_names
    ]
    pos6_recs = [
        {"name": nm, "cos": fdr_map[nm]["cos_mean"], "s1": fdr_map[nm]["s1_mean"], "mem": fdr_map[nm]["mem_mean"]}
        for nm in pos6_names
    ]
    single4_recs = [
        {"name": nm, "cos": fdr_map[nm]["cos_mean"], "s1": fdr_map[nm]["s1_mean"], "mem": fdr_map[nm]["mem_mean"]}
        for nm in single4_names
    ]

    # Replicate-level (25 individual runs vs 20 negative controls)
    rep25_recs = []
    for nm in pos5_names:
        if nm == "Co-Prompt: Idelalisib + Vorinostat":
            runs = rep_prev["summary"]["Idelalisib + Vorinostat"]["runs"]
        else:
            runs = scie["part_a_sequential_replicates_n5"][nm]["runs"]
        for r in runs:
            rep25_recs.append({
                "name": nm,
                "cos": r["clinical_reversal_cosine"],
                "s1": r["stage1_net_reversal"],
                "mem": r["delta_memory"],
            })

    # Task 1D: Within-Candidate Mechanistic Prior Ablation (All 11 n=5 regimens:
    #   4 in-distribution forward PI3Kd-primed sequential regimens vs 7 non-sequential/reverse/single regimens)
    seq4_fwd_recs = [
        {"name": nm, "cos": fdr_map[nm]["cos_mean"], "s1": fdr_map[nm]["s1_mean"], "mem": fdr_map[nm]["mem_mean"]}
        for nm in [
            "Seq: Idelalisib -> CHIR-99021",
            "Seq: Idelalisib -> Silmitasertib",
            "Seq: Idelalisib -> Vorinostat",
            "Seq: Idelalisib -> Entinostat",
        ]
    ]
    other7_recs = [
        {"name": r["regimen"], "cos": r["cos_mean"], "s1": r["s1_mean"], "mem": r["mem_mean"]}
        for r in scie["part_a_all_n5_fdr_table"]
        if r["regimen"] not in {x["name"] for x in seq4_fwd_recs}
    ]

    ablation_results = {
        "task_1a_regimen_means_5pos_vs_20neg": eval_task(pos5_recs, neg20_recs),
        "task_1b_strict_all6pos_vs_24neg_incl_singles": eval_task(pos6_recs, neg20_recs + single4_recs),
        "task_1c_individual_runs_25pos_vs_20neg": eval_task(rep25_recs, neg20_recs),
        "task_1d_within_candidates_4seq_fwd_vs_7other": eval_task(seq4_fwd_recs, other7_recs),
    }

    # ------------------------------------------------------------------
    # 2. RESIDUAL-ONLY (MEAN-SHIFT-SUBTRACTED) COSINE + 10,000-PERM TESTS
    # ------------------------------------------------------------------
    bval_npz = np.load("results/biorxiv_validation_lfcs.npz", allow_pickle=True)
    kl_npz = np.load("results/kinome_closed_loop_lfcs.npz", allow_pickle=True)
    scie_npz = np.load("results/scie_validation_lfcs.npz", allow_pickle=True)
    ds_npz = np.load("results/turritopsis_drug_lfcs.npz", allow_pickle=True)

    # Build n=5 mean LFCs for key sequential regimens on GSE151511
    def avg_lfc(arrays: list[np.ndarray]) -> np.ndarray:
        return np.mean(np.stack(arrays, axis=0), axis=0).astype(np.float32)

    lfc_seq_chir = avg_lfc([kl_npz["kinome_seq_Idel_CHIR_99021"]] + [scie_npz[f"partA_Seq_Idelalisib_to_CHIR_99021_rep{i}"] for i in range(2, 6)])
    lfc_seq_silm = avg_lfc([kl_npz["kinome_seq_Idel_Silmitasertib"]] + [scie_npz[f"partA_Seq_Idelalisib_to_Silmitasertib_rep{i}"] for i in range(2, 6)])
    lfc_seq_vori = avg_lfc([bval_npz["seq_1_Idelalisib_Vorinostat"]] + [scie_npz[f"partA_Seq_Idelalisib_to_Vorinostat_rep{i}"] for i in range(2, 6)])
    lfc_seq_rev = avg_lfc([bval_npz["seq_2_Vorinostat_Idelalisib"]] + [scie_npz[f"partA_Seq_Vorinostat_to_Idelalisib_rep{i}"] for i in range(2, 6)])
    lfc_seq_ent = avg_lfc([bval_npz["seq_4_Idelalisib_Entinostat"]] + [scie_npz[f"partA_Seq_Idelalisib_to_Entinostat_rep{i}"] for i in range(2, 6)])
    lfc_co_idel_vori = ds_npz["Idelalisib_plus_Vorinostat"]

    # Residual-only cosine (subtracting Tahoe mean-shift LFC) for 20 negative controls vs mean-averaged top regimens
    neg_res_cos = []
    for r in neg20:
        k = f"neg_{r['drug'].replace(' ', '_')}"
        lfc_r = bval_npz[k] - ms_lfc_15
        a, b = lfc_r[mask15], delta15[mask15]
        c = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))) if np.linalg.norm(a) > 0 else 0.0
        neg_res_cos.append(c)

    perm_gse151511 = {}
    for label, vec, is_2step in [
        ("Tahoe Mean-Shift Baseline", ms_lfc_15, False),
        ("Seq: Idelalisib -> CHIR-99021 (n=5 mean)", lfc_seq_chir, True),
        ("Seq: Idelalisib -> Silmitasertib (n=5 mean)", lfc_seq_silm, True),
        ("Seq: Idelalisib -> Vorinostat (n=5 mean)", lfc_seq_vori, True),
        ("Seq: Vorinostat -> Idelalisib (n=5 mean)", lfc_seq_rev, True),
        ("Seq: Idelalisib -> Entinostat (n=5 mean)", lfc_seq_ent, True),
        ("Co-Prompt: Idelalisib + Vorinostat", lfc_co_idel_vori, False),
    ]:
        full_p = gene_permutation_test(vec, delta15, mask15, n_perm=10_000, seed=42)
        # Subtract 1x mean-shift for single-step, 2x mean-shift approximation for 2-step to isolate drug residual!
        res_vec = vec - (2.0 * ms_lfc_15 if is_2step else ms_lfc_15)
        res_p = gene_permutation_test(res_vec, delta15, mask15, n_perm=10_000, seed=43)
        perm_gse151511[label] = {"full_prediction": full_p, "residual_minus_meanshift": res_p}

    # 10,000-permutation tests on External Cohort GSE197268 (Axi-cel CD28z & Tisa-cel 4-1BBz)
    perm_gse197268 = {
        "axicel_17": {
            "Tahoe Mean-Shift Baseline": gene_permutation_test(ms_lfc_axi, delta19_axi, mask19_axi, n_perm=10_000, seed=101),
            "Seq: Idelalisib -> CHIR-99021": gene_permutation_test(scie_npz["ext_axicel_17_Seq_Idelalisib_to_CHIR_99021"], delta19_axi, mask19_axi, n_perm=10_000, seed=102),
            "Seq: Idelalisib -> Entinostat": gene_permutation_test(scie_npz["ext_axicel_17_Seq_Idelalisib_to_Entinostat"], delta19_axi, mask19_axi, n_perm=10_000, seed=103),
            "Co-Prompt: Idelalisib + Vorinostat": gene_permutation_test(scie_npz["ext_axicel_17_Co_Prompt_Idelalisib_plus_Vorinostat"], delta19_axi, mask19_axi, n_perm=10_000, seed=104),
            "Control: Aspirin (1 uM)": gene_permutation_test(scie_npz["ext_axicel_17_Control_Aspirin_1_uM"], delta19_axi, mask19_axi, n_perm=10_000, seed=105),
        },
        "tisacel_13": {
            "Tahoe Mean-Shift Baseline": gene_permutation_test(ms_lfc_tisa, delta19_tisa, mask19_tisa, n_perm=10_000, seed=201),
            "Seq: Idelalisib -> CHIR-99021": gene_permutation_test(scie_npz["ext_tisacel_13_Seq_Idelalisib_to_CHIR_99021"], delta19_tisa, mask19_tisa, n_perm=10_000, seed=202),
            "Co-Prompt: Idelalisib + Entinostat": gene_permutation_test(scie_npz["ext_tisacel_13_Co_Prompt_Idelalisib_plus_Entinostat"], delta19_tisa, mask19_tisa, n_perm=10_000, seed=203),
            "Seq: Idelalisib -> Entinostat": gene_permutation_test(scie_npz["ext_tisacel_13_Seq_Idelalisib_to_Entinostat"], delta19_tisa, mask19_tisa, n_perm=10_000, seed=204),
            "Control: Aspirin (1 uM)": gene_permutation_test(scie_npz["ext_tisacel_13_Control_Aspirin_1_uM"], delta19_tisa, mask19_tisa, n_perm=10_000, seed=205),
        },
        "all_30": {
            "Seq: Idelalisib -> CHIR-99021": gene_permutation_test(scie_npz["ext_all30_Seq_Idelalisib_to_CHIR_99021"], delta19_all, mask19_all, n_perm=10_000, seed=301),
            "Single: Silmitasertib (1 uM)": gene_permutation_test(scie_npz["ext_all30_Single_Silmitasertib_1_uM"], delta19_all, mask19_all, n_perm=10_000, seed=302),
            "Seq: Idelalisib -> Entinostat": gene_permutation_test(scie_npz["ext_all30_Seq_Idelalisib_to_Entinostat"], delta19_all, mask19_all, n_perm=10_000, seed=303),
        },
    }

    out = {
        "ablation_benchmarks": ablation_results,
        "neg20_residual_cosine_mean": round(float(np.mean(neg_res_cos)), 4),
        "neg20_residual_cosine_sd": round(float(np.std(neg_res_cos, ddof=1)), 4),
        "permutation_10k_gse151511": perm_gse151511,
        "permutation_10k_gse197268": perm_gse197268,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=" * 72)
    print("ABLATION BENCHMARK SUMMARY (AUROC / AUPRC)")
    print("=" * 72)
    for tname, tdata in ablation_results.items():
        print(f"\n[{tname}] (n_pos={tdata['n_pos']}, n_neg={tdata['n_neg']})")
        for mname in [
            "tahoe_mean_shift_baseline",
            "stage1_concordance_only",
            "stage2_cosine_only",
            "memory_foxo1_only",
            "cellgemma_dual_stage_cos_s1",
            "cellgemma_composite_cos_s1_mem",
        ]:
            m = tdata[mname]
            print(f"  {mname:34s} | AUROC={m['auroc']:.4f} {m['auroc_ci95']} | AUPRC={m['auprc']:.4f} | P@3={m['precision_at_3']:.2f} | P@5={m['precision_at_5']:.2f} | MW p={m['mw_p']:.5f}")

    print("\n" + "=" * 72)
    print("10,000-ITERATION GENE-LABEL PERMUTATION TESTS (GSE151511)")
    print("=" * 72)
    print(f"  20-Drug Null residual-only cosine = {out['neg20_residual_cosine_mean']:+.4f} +/- {out['neg20_residual_cosine_sd']:.4f}")
    for lbl, v in perm_gse151511.items():
        fp, rp = v["full_prediction"], v["residual_minus_meanshift"]
        print(f"  {lbl:42s} | Full: cos={fp['obs_cos']:+.4f} (z={fp['perm_z']:+5.2f}, p={fp['perm_p']:.5f}) | Residual: cos={rp['obs_cos']:+.4f} (z={rp['perm_z']:+5.2f}, p={rp['perm_p']:.5f})")

    print("\n" + "=" * 72)
    print("10,000-ITERATION GENE-LABEL PERMUTATION TESTS (GSE197268 EXTERNAL)")
    print("=" * 72)
    for grp, gdict in perm_gse197268.items():
        print(f"  [{grp}]")
        for lbl, fp in gdict.items():
            print(f"    {lbl:38s} | cos={fp['obs_cos']:+.4f} (z={fp['perm_z']:+5.2f}, p={fp['perm_p']:.5f})")
    print(f"\n[Saved] {OUT_JSON}")


if __name__ == "__main__":
    main()
