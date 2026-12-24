"""Replicate Consensus Validation (n=5, temperature=0.7) for turritopsis-cart-rejuvenation.

Quantifies stochastic sampling variance (mean +/- SD) and Welch t-test significance
comparing:
  1. Idelalisib (1 uM) + Vorinostat (0.5 uM)  [Top Synergy]
  2. Idelalisib (1 uM)                        [Single PI3Kd Comparator]
  3. Vorinostat (5 uM)                        [High-Dose Collapse Comparator]
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import ttest_ind

from cellgemma_drug_engine import CellGemmaDrugEngine
from run_drug_screen import DRUG_LIBRARY, compute_drug_metrics

N_REPS = 5


def main() -> None:
    data = np.load("data/gse151511_processed.npz", allow_pickle=True)
    genes = [str(g) for g in data["genes"]]
    pd_mean = data["pd_mean"].astype(np.float32)
    delta_clinical = data["delta_clinical"].astype(np.float32)

    top_deg_idx = np.argsort(np.abs(delta_clinical))[::-1][:500]
    top_deg_mask = np.zeros(len(genes), dtype=bool)
    top_deg_mask[top_deg_idx] = True

    engine = CellGemmaDrugEngine()

    conditions = [
        (
            "Idelalisib + Vorinostat",
            "PI3Kd + HDACi Synergy (1.0 + 0.5 uM)",
            engine.format_drug_combo([
                ("Idelalisib", DRUG_LIBRARY["Idelalisib"]["smiles"], 1.0),
                ("Vorinostat", DRUG_LIBRARY["Vorinostat"]["smiles"], 0.5),
            ]),
        ),
        (
            "Idelalisib (1 uM)",
            "Single PI3Kd Comparator",
            engine.format_drug("Idelalisib", DRUG_LIBRARY["Idelalisib"]["smiles"], 1.0),
        ),
        (
            "Vorinostat (5 uM)",
            "High-Dose SAHA Collapse Comparator",
            engine.format_drug("Vorinostat", DRUG_LIBRARY["Vorinostat"]["smiles"], 5.0),
        ),
    ]

    summary = {}
    for label, role, prompt_text in conditions:
        runs = []
        print(f"\n=== [turritopsis] {label} ({role}) — n={N_REPS} replicates ===")
        for rep in range(1, N_REPS + 1):
            res = engine.predict(
                label=f"{label}_rep{rep}",
                perturbation_text=prompt_text,
                genes=genes,
                ctrl_expr=pd_mean,
                dataset="tahoe",
                temperature=0.7,
                max_tokens=768,
            )
            m = compute_drug_metrics(
                res.predicted_lfc, res.up_genes, res.down_genes, genes, delta_clinical, top_deg_mask
            )
            runs.append({
                "rep": rep,
                "elapsed_sec": round(res.elapsed_sec, 2),
                "top_up_5": res.up_genes[:5],
                "top_down_5": res.down_genes[:5],
                **m,
            })
            print(
                f"  rep {rep}/{N_REPS} ({res.elapsed_sec:.1f}s) | cos={m['clinical_reversal_cosine']:+.4f} | "
                f"Mem={m['delta_memory']:+.4f} | Exh={m['delta_exhaustion']:+.4f} | "
                f"Cyto={m['delta_cytotoxicity']:+.4f} | S1={m['stage1_net_reversal']:+d} | up[:3]={res.up_genes[:3]}"
            )

        cos_arr = [r["clinical_reversal_cosine"] for r in runs]
        mem_arr = [r["delta_memory"] for r in runs]
        exh_arr = [r["delta_exhaustion"] for r in runs]
        cyto_arr = [r["delta_cytotoxicity"] for r in runs]
        rejuv_arr = [r["rejuv_score"] for r in runs]
        s1_arr = [r["stage1_net_reversal"] for r in runs]

        summary[label] = {
            "role": role,
            "n": N_REPS,
            "cos_mean": round(float(np.mean(cos_arr)), 4),
            "cos_sd": round(float(np.std(cos_arr, ddof=1)), 4),
            "mem_mean": round(float(np.mean(mem_arr)), 4),
            "mem_sd": round(float(np.std(mem_arr, ddof=1)), 4),
            "exh_mean": round(float(np.mean(exh_arr)), 4),
            "exh_sd": round(float(np.std(exh_arr, ddof=1)), 4),
            "cyto_mean": round(float(np.mean(cyto_arr)), 4),
            "cyto_sd": round(float(np.std(cyto_arr, ddof=1)), 4),
            "rejuv_mean": round(float(np.mean(rejuv_arr)), 4),
            "rejuv_sd": round(float(np.std(rejuv_arr, ddof=1)), 4),
            "s1_mean": round(float(np.mean(s1_arr)), 2),
            "s1_sd": round(float(np.std(s1_arr, ddof=1)), 2),
            "runs": runs,
        }

    combo_cos = [r["clinical_reversal_cosine"] for r in summary["Idelalisib + Vorinostat"]["runs"]]
    combo_mem = [r["delta_memory"] for r in summary["Idelalisib + Vorinostat"]["runs"]]
    combo_rejuv = [r["rejuv_score"] for r in summary["Idelalisib + Vorinostat"]["runs"]]

    tests = {}
    for comp in ("Idelalisib (1 uM)", "Vorinostat (5 uM)"):
        c_cos = [r["clinical_reversal_cosine"] for r in summary[comp]["runs"]]
        c_mem = [r["delta_memory"] for r in summary[comp]["runs"]]
        c_rejuv = [r["rejuv_score"] for r in summary[comp]["runs"]]
        _, p_cos = ttest_ind(combo_cos, c_cos, equal_var=False)
        _, p_mem = ttest_ind(combo_mem, c_mem, equal_var=False)
        _, p_rejuv = ttest_ind(combo_rejuv, c_rejuv, equal_var=False)
        tests[f"Combo_vs_{comp}"] = {
            "p_cos_welch": round(float(p_cos), 5) if np.isfinite(p_cos) else None,
            "p_mem_welch": round(float(p_mem), 5) if np.isfinite(p_mem) else None,
            "p_rejuv_welch": round(float(p_rejuv), 5) if np.isfinite(p_rejuv) else None,
        }

    out = {"n_replicates": N_REPS, "temperature": 0.7, "summary": summary, "stat_tests": tests}
    Path("results/replicate_validation_n5.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("\n=== Replicate Summary (turritopsis-cart-rejuvenation) ===")
    for k, s in summary.items():
        print(
            f"  {k:24s}: cos={s['cos_mean']:+.4f}±{s['cos_sd']:.4f} | "
            f"Mem={s['mem_mean']:+.4f}±{s['mem_sd']:.4f} | "
            f"Rejuv={s['rejuv_mean']:+.4f}±{s['rejuv_sd']:.4f} | S1={s['s1_mean']:+.1f}±{s['s1_sd']:.1f}"
        )
    print("  Welch t-tests:", tests)


if __name__ == "__main__":
    main()
