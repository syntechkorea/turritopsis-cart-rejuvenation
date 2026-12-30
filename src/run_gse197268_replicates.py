"""Complete n = 5 stochastic replicate validation on external clinical cohort GSE197268.

Tests the top cross-cohort candidate (Seq: Idelalisib -> CHIR-99021) against matched
negative control (Aspirin 1 uM) across n = 5 independent replicates (temperature = 0.7;
combining rep 1 from scie_validation.json with reps 2-5) separately on:
  - GSE197268 Axi-cel (CD28z, n = 17 patients)
  - GSE197268 Tisa-cel (4-1BBz, n = 13 patients)

Computes exact Mann-Whitney U, Welch's t-test, Cohen's d, and 10,000-iteration
gene-label permutation tests on both full and mean-shift-subtracted n = 5 consensus LFCs.
Saves outputs to `results/gse197268_replicates_n5.json` and `.npz`.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu, ttest_ind

from cellgemma_drug_engine import CellGemmaDrugEngine
from run_scie_benchmark import gene_permutation_test
from run_scie_validation import cohens_d, run_regimen

RESULTS_DIR = Path("results")
OUT_JSON = RESULTS_DIR / "gse197268_replicates_n5.json"
OUT_NPZ = RESULTS_DIR / "gse197268_replicates_n5_lfcs.npz"


def main() -> None:
    t0 = time.time()
    d19 = np.load("data/gse197268_processed.npz", allow_pickle=True)
    genes = [str(g) for g in d19["genes"]]

    scie = json.loads(Path("results/scie_validation.json").read_text(encoding="utf-8"))
    scie_npz = np.load("results/scie_validation_lfcs.npz", allow_pickle=True)

    engine = CellGemmaDrugEngine()
    engine.load_llm()
    _, mean_deltas = engine.load_decoder("tahoe")
    mean_vec = np.array([mean_deltas.get(g, 0.0) for g in genes], dtype=np.float32)

    specs = [
        {
            "label": "Seq: Idelalisib -> CHIR-99021",
            "short": "seq_idel_chir",
            "mode": "sequential_2step",
            "drugs": [("Idelalisib", 1.0), ("CHIR-99021", 1.0)],
            "is_2step": True,
            "npz_suffix": "Seq_Idelalisib_to_CHIR_99021",
        },
        {
            "label": "Control: Aspirin (1 uM)",
            "short": "ctrl_aspirin",
            "mode": "single",
            "drugs": [("Aspirin", 1.0)],
            "is_2step": False,
            "npz_suffix": "Control_Aspirin_1_uM",
        },
    ]

    cohorts = [
        ("axicel_17", d19["axicel_nr_mean"].astype(np.float32), d19["delta_axicel"].astype(np.float32)),
        ("tisacel_13", d19["tisacel_nr_mean"].astype(np.float32), d19["delta_tisacel"].astype(np.float32)),
    ]

    out: dict = {"metadata": {"n_replicates": 5, "temperature": 0.7}, "cohorts": {}}
    lfcs: dict[str, np.ndarray] = {}

    for ck, nr_vec, delta_vec in cohorts:
        print("\n" + "=" * 72)
        print(f"GSE197268 EXTERNAL n = 5 REPLICATES: {ck}")
        print("=" * 72)
        mask = np.zeros(len(genes), dtype=bool)
        mask[np.argsort(np.abs(delta_vec))[::-1][:500]] = True
        ms_lfc = np.maximum(0.0, nr_vec + mean_vec) - nr_vec

        rep1_map = {r["label"]: r for r in scie["part_b_gse197268_product_stratified"][ck]}
        cohort_res: dict = {}

        for sp in specs:
            lbl = sp["label"]
            r1 = rep1_map[lbl]
            lfc1 = scie_npz[f"ext_{ck}_{sp['npz_suffix']}"].astype(np.float32)
            runs = [{
                "rep": 1,
                "source": "scie_validation",
                "clinical_reversal_cosine": r1["clinical_reversal_cosine"],
                "stage1_net_reversal": r1["stage1_net_reversal"],
                "delta_memory": r1["delta_memory"],
                "delta_exhaustion": r1["delta_exhaustion"],
                "rejuv_score": r1["rejuv_score"],
                "elapsed_sec": r1["elapsed_sec"],
            }]
            lfc_list = [lfc1]
            print(f"\n[{ck} | {lbl}] rep 1 existing: cos={r1['clinical_reversal_cosine']:+.4f}, S1={r1['stage1_net_reversal']:+d}")

            for rep_i in range(2, 6):
                rec, lfc = run_regimen(engine, sp, genes, nr_vec, delta_vec, mask)
                rec["rep"] = rep_i
                runs.append(rec)
                lfc_list.append(lfc)
                lfcs[f"{ck}_{sp['short']}_rep{rep_i}"] = lfc
                print(
                    f"  rep {rep_i}/5 | {rec['elapsed_sec']:4.1f}s | cos={rec['clinical_reversal_cosine']:+.4f} | "
                    f"S1={rec['stage1_net_reversal']:+4d} | Mem={rec['delta_memory']:+.4f} | Exh={rec['delta_exhaustion']:+.4f}"
                )

            cons_lfc = np.mean(np.stack(lfc_list, axis=0), axis=0).astype(np.float32)
            lfcs[f"{ck}_{sp['short']}_n5_mean"] = cons_lfc
            res_lfc = cons_lfc - (2.0 * ms_lfc if sp["is_2step"] else ms_lfc)

            perm_full = gene_permutation_test(cons_lfc, delta_vec, mask, n_perm=10_000, seed=700)
            perm_res = gene_permutation_test(res_lfc, delta_vec, mask, n_perm=10_000, seed=701)

            cos_v = [r["clinical_reversal_cosine"] for r in runs]
            s1_v = [r["stage1_net_reversal"] for r in runs]
            mem_v = [r["delta_memory"] for r in runs]
            exh_v = [r["delta_exhaustion"] for r in runs]

            cohort_res[lbl] = {
                "n": 5,
                "cos_mean": round(float(np.mean(cos_v)), 4),
                "cos_sd": round(float(np.std(cos_v, ddof=1)), 4),
                "s1_mean": round(float(np.mean(s1_v)), 2),
                "s1_sd": round(float(np.std(s1_v, ddof=1)), 2),
                "mem_mean": round(float(np.mean(mem_v)), 4),
                "exh_mean": round(float(np.mean(exh_v)), 4),
                "n_positive_cos": int(sum(x > 0 for x in cos_v)),
                "n_positive_s1": int(sum(x > 0 for x in s1_v)),
                "consensus_perm_10k_full": perm_full,
                "consensus_perm_10k_residual": perm_res,
                "runs": runs,
            }
            print(
                f"  ==> {ck} {lbl} (n=5): cos={cohort_res[lbl]['cos_mean']:+.4f}+/-{cohort_res[lbl]['cos_sd']:.4f} | "
                f"S1={cohort_res[lbl]['s1_mean']:+.1f}+/-{cohort_res[lbl]['s1_sd']:.1f} | "
                f"Residual 10k perm: cos={perm_res['obs_cos']:+.4f} (z={perm_res['perm_z']:+.2f}, p={perm_res['perm_p']:.5f})"
            )

        # Direct statistical comparison: Seq: Idel -> CHIR vs Aspirin (n = 5 each)
        chir_runs = cohort_res["Seq: Idelalisib -> CHIR-99021"]["runs"]
        asp_runs = cohort_res["Control: Aspirin (1 uM)"]["runs"]
        c_cos = [r["clinical_reversal_cosine"] for r in chir_runs]
        a_cos = [r["clinical_reversal_cosine"] for r in asp_runs]
        c_s1 = [r["stage1_net_reversal"] for r in chir_runs]
        a_s1 = [r["stage1_net_reversal"] for r in asp_runs]

        cohort_res["vs_aspirin_n5_test"] = {
            "cos_mw_p": round(float(mannwhitneyu(c_cos, a_cos, alternative="greater")[1]), 5),
            "cos_welch_p": round(float(ttest_ind(c_cos, a_cos, equal_var=False, alternative="greater")[1]), 5),
            "cos_cohens_d": round(cohens_d(c_cos, a_cos), 3),
            "s1_mw_p": round(float(mannwhitneyu(c_s1, a_s1, alternative="greater")[1]), 5),
            "s1_welch_p": round(float(ttest_ind(c_s1, a_s1, equal_var=False, alternative="greater")[1]), 5),
            "s1_cohens_d": round(cohens_d(c_s1, a_s1), 3),
        }
        out["cohorts"][ck] = cohort_res
        OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
        np.savez_compressed(OUT_NPZ, genes=np.array(genes), **lfcs)

    out["metadata"]["runtime_min"] = round((time.time() - t0) / 60.0, 2)
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n" + "=" * 72)
    print(f"GSE197268 n = 5 VALIDATION COMPLETE in {out['metadata']['runtime_min']} min")
    for ck in ("axicel_17", "tisacel_13"):
        print(f"  [{ck}] vs Aspirin:", json.dumps(out["cohorts"][ck]["vs_aspirin_n5_test"]))


if __name__ == "__main__":
    main()
