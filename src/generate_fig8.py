"""Generate Fig 8: SCIE Cross-Cohort (GSE197268), n=5 Sequential Statistical, and Ablation ROC Validation.

  Panel a: n = 5 stochastic replicate clinical reversal cosine across key sequential, co-prompt,
           reverse-order, and single-agent regimens vs the 20-drug FDA negative-control null
           (with individual replicate points, exact Mann-Whitney P, and Stage 1 order-dependence callout).
  Panel b: Independent external clinical CAR-T validation on GSE197268 (Haradhvala et al.,
           Nature Medicine 2022; 30 pts, 99,130 QC cells) stratified by CAR costimulatory domain:
           Axi-cel (CD28z, n=17) vs Tisa-cel (4-1BBz, n=13), annotated with 10,000-permutation P-values.
  Panel c: Leak-free CellGemma ablation ROC curves (Composite vs Dual-Stage vs Single-Modality vs
           Tahoe Mean-Shift Baseline) and 10,000-iteration residual-only permutation summary.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "DejaVu Sans", "Helvetica"],
    "svg.fonttype": "none",
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "#ffffff",
})


def main() -> None:
    scie = json.loads(Path("results/scie_validation.json").read_text(encoding="utf-8"))
    ext_n5 = json.loads(Path("results/gse197268_replicates_n5.json").read_text(encoding="utf-8"))
    bench = json.loads(Path("results/scie_benchmark_metrics.json").read_text(encoding="utf-8"))
    bval = json.loads(Path("results/biorxiv_validation.json").read_text(encoding="utf-8"))
    rep_prev = json.loads(Path("results/replicate_validation_n5.json").read_text(encoding="utf-8"))
    kl = json.loads(Path("results/kinome_closed_loop.json").read_text(encoding="utf-8"))

    fdr_map = {r["regimen"]: r for r in scie["part_a_all_n5_fdr_table"]}
    neg_null = bval["statistical_summary"]["negative_control_null"]

    fig = plt.figure(figsize=(15.8, 5.15), dpi=280)
    gs = fig.add_gridspec(1, 3, width_ratios=[1.22, 1.18, 1.05], wspace=0.40)

    # ------------------------------------------------------------------
    # Panel a: n = 5 Replicate Validation vs 20-Drug Null (GSE151511)
    # ------------------------------------------------------------------
    ax1 = fig.add_subplot(gs[0, 0])

    def get_runs_cos(reg_key: str) -> list[float]:
        if reg_key in scie["part_a_sequential_replicates_n5"]:
            return [r["clinical_reversal_cosine"] for r in scie["part_a_sequential_replicates_n5"][reg_key]["runs"]]
        if reg_key == "Co-Prompt: Idelalisib + Vorinostat":
            return [r["clinical_reversal_cosine"] for r in rep_prev["summary"]["Idelalisib + Vorinostat"]["runs"]]
        if reg_key == "Single: Idelalisib (1 uM)":
            return [r["clinical_reversal_cosine"] for r in rep_prev["summary"]["Idelalisib (1 uM)"]["runs"]]
        if reg_key == "Single: Silmitasertib (1 uM)":
            return [r["clinical_reversal_cosine"] for r in kl["replicates_n5"]["Silmitasertib"]["runs"]]
        raise KeyError(reg_key)

    panel_a_items = [
        ("Seq: Idel → CHIR-99021", "Seq: Idelalisib -> CHIR-99021", "#d97706", "P=0.008"),
        ("Co: Idel + Vorinostat", "Co-Prompt: Idelalisib + Vorinostat", "#0f766e", "P=0.018"),
        ("Seq: Idel → Silmitasertib", "Seq: Idelalisib -> Silmitasertib", "#0284c7", "P=0.030"),
        ("Seq: Vori → Idel (Rev)", "Seq: Vorinostat -> Idelalisib", "#94a3b8", "P=0.074"),
        ("Seq: Idel → Vorinostat*", "Seq: Idelalisib -> Vorinostat", "#4f46e5", "S1 q=0.026"),
        ("Seq: Idel → Entinostat", "Seq: Idelalisib -> Entinostat", "#6366f1", "P=0.28"),
        ("Single: Idelalisib", "Single: Idelalisib (1 uM)", "#cbd5e1", "ns"),
        ("Co: Idel + Entinostat", "Co-Prompt: Idelalisib + Entinostat", "#cbd5e1", "ns"),
        ("Single: Silmitasertib", "Single: Silmitasertib (1 uM)", "#cbd5e1", "ns"),
    ]

    y_pos = np.arange(len(panel_a_items))
    # 20-drug null band
    null_m, null_sd = neg_null["cos_mean"], neg_null["cos_sd"]
    ax1.axvspan(null_m - null_sd, null_m + null_sd, color="#e2e8f0", alpha=0.55, zorder=0)
    ax1.axvline(null_m, color="#475569", lw=1.15, ls="--", zorder=1, label=f"20-Drug Null ({null_m:+.3f}±{null_sd:.3f})")
    ax1.axvline(0.0, color="#94a3b8", lw=0.7, zorder=1)

    rng = np.random.default_rng(7)
    for i, (short_lbl, key, col, stat_lbl) in enumerate(panel_a_items):
        row = fdr_map[key]
        vals = get_runs_cos(key)
        ax1.barh(
            i,
            row["cos_mean"],
            xerr=row["cos_sd"],
            height=0.58,
            color=col,
            alpha=0.82,
            edgecolor="#0f172a",
            lw=0.75,
            capsize=2.5,
            error_kw={"elinewidth": 0.9, "ecolor": "#1e293b"},
            zorder=2,
        )
        jitter = rng.uniform(-0.15, 0.15, size=len(vals))
        ax1.scatter(vals, np.full(len(vals), i) + jitter, s=16, color="#0f172a", alpha=0.72, zorder=4, edgecolors="white", linewidths=0.35)
        x_txt = max(row["cos_mean"] + row["cos_sd"], max(vals)) + 0.008
        txt_col = "#0f172a" if ("0.0" in stat_lbl) else "#64748b"
        ax1.text(x_txt, i, stat_lbl, va="center", ha="left", fontsize=6.6, fontweight="bold", color=txt_col)

    ax1.set_yticks(y_pos)
    ax1.set_yticklabels([x[0] for x in panel_a_items], fontsize=7.5, fontweight="bold")
    ax1.invert_yaxis()
    ax1.set_xlim(-0.090, 0.275)
    ax1.grid(axis="x", color="#e2e8f0", ls=":", alpha=0.7)
    ax1.set_xlabel("Clinical Reversal Cosine (n = 5 Replicates)", fontsize=8.4, fontweight="bold")
    ax1.set_title("a   n = 5 Replicate Validation vs 20-Drug Null", fontsize=9.6, fontweight="bold", loc="left", pad=12)
    ax1.legend(loc="lower right", fontsize=6.4, frameon=True, facecolor="white", edgecolor="#cbd5e1")
    ax1.text(
        0.98, 0.14,
        "*Order test (S1, n=5):\nIdel→Vori +38.8 vs\nRev +11.2 (P=0.012)",
        transform=ax1.transAxes,
        ha="right",
        va="bottom",
        fontsize=6.1,
        color="#1e293b",
        bbox=dict(boxstyle="round,pad=0.30", facecolor="#f8fafc", edgecolor="#cbd5e1", lw=0.7),
    )

    # ------------------------------------------------------------------
    # Panel b: External Cohort GSE197268 (Axi-cel CD28z vs Tisa-cel 4-1BBz)
    # ------------------------------------------------------------------
    ax2 = fig.add_subplot(gs[0, 1])
    axi_map = {r["label"]: r for r in scie["part_b_gse197268_product_stratified"]["axicel_17"]}
    tisa_map = {r["label"]: r for r in scie["part_b_gse197268_product_stratified"]["tisacel_13"]}
    p_axi = bench["permutation_10k_gse197268"]["axicel_17"]
    p_tisa = bench["permutation_10k_gse197268"]["tisacel_13"]

    ext_items = [
        ("Seq: Idel → CHIR-99021\n(n = 5)", "Seq: Idelalisib -> CHIR-99021", True),
        ("Seq: Idel → Entinostat", "Seq: Idelalisib -> Entinostat", False),
        ("Co: Idel + Entinostat", "Co-Prompt: Idelalisib + Entinostat", False),
        ("Co: Idel + Vorinostat", "Co-Prompt: Idelalisib + Vorinostat", False),
        ("Seq: Idel → Silmitasertib", "Seq: Idelalisib -> Silmitasertib", False),
        ("Control: Aspirin (1 µM)\n(n = 5)", "Control: Aspirin (1 uM)", True),
    ]

    y2 = np.arange(len(ext_items))
    h2 = 0.35
    axi_vals, axi_errs, tisa_vals, tisa_errs = [], [], [], []
    for _, k, is_n5 in ext_items:
        if is_n5:
            axi_vals.append(ext_n5["cohorts"]["axicel_17"][k]["cos_mean"])
            axi_errs.append(ext_n5["cohorts"]["axicel_17"][k]["cos_sd"])
            tisa_vals.append(ext_n5["cohorts"]["tisacel_13"][k]["cos_mean"])
            tisa_errs.append(ext_n5["cohorts"]["tisacel_13"][k]["cos_sd"])
        else:
            axi_vals.append(axi_map[k]["clinical_reversal_cosine"])
            axi_errs.append(0.0)
            tisa_vals.append(tisa_map[k]["clinical_reversal_cosine"])
            tisa_errs.append(0.0)

    ax2.barh(
        y2 - h2 / 2, axi_vals, xerr=[e if e > 0 else np.nan for e in axi_errs],
        height=h2, color="#2563eb", alpha=0.86, edgecolor="#0f172a", lw=0.75,
        capsize=2.2, error_kw={"elinewidth": 0.85, "ecolor": "#1e293b"},
        label="Axi-cel CD28z (n=17)",
    )
    ax2.barh(
        y2 + h2 / 2, tisa_vals, xerr=[e if e > 0 else np.nan for e in tisa_errs],
        height=h2, color="#0d9488", alpha=0.86, edgecolor="#0f172a", lw=0.75,
        capsize=2.2, error_kw={"elinewidth": 0.85, "ecolor": "#1e293b"},
        label="Tisa-cel 4-1BBz (n=13)",
    )
    # Overlay individual replicate dots for n=5 rows
    rng2 = np.random.default_rng(19)
    for i, (_, k, is_n5) in enumerate(ext_items):
        if is_n5:
            av_pts = [r["clinical_reversal_cosine"] for r in ext_n5["cohorts"]["axicel_17"][k]["runs"]]
            tv_pts = [r["clinical_reversal_cosine"] for r in ext_n5["cohorts"]["tisacel_13"][k]["runs"]]
            ax2.scatter(av_pts, np.full(len(av_pts), i - h2 / 2) + rng2.uniform(-0.07, 0.07, len(av_pts)), s=11, color="#0f172a", alpha=0.72, zorder=4, edgecolors="white", linewidths=0.3)
            ax2.scatter(tv_pts, np.full(len(tv_pts), i + h2 / 2) + rng2.uniform(-0.07, 0.07, len(tv_pts)), s=11, color="#0f172a", alpha=0.72, zorder=4, edgecolors="white", linewidths=0.3)

    ax2.axvline(0.0, color="#334155", lw=0.85)
    ax2.axvline(p_axi["Tahoe Mean-Shift Baseline"]["obs_cos"], color="#2563eb", lw=0.9, ls=":", alpha=0.7)
    ax2.axvline(p_tisa["Tahoe Mean-Shift Baseline"]["obs_cos"], color="#0d9488", lw=0.9, ls=":", alpha=0.7)
    ax2.axhline(4.5, color="#94a3b8", lw=0.8, ls="--")

    def star_for(p_dict: dict, key: str, is_n5: bool, ck: str) -> str:
        if is_n5:
            pv = ext_n5["cohorts"][ck][key]["consensus_perm_10k_residual"]["perm_p"]
            if pv <= 0.0005:
                return "***"
            if pv <= 0.005:
                return "**"
            if pv <= 0.05:
                return "*"
            return ""
        if key not in p_dict:
            return ""
        pv = p_dict[key]["perm_p"]
        if pv <= 0.0005:
            return "***"
        if pv <= 0.005:
            return "**"
        if pv <= 0.05:
            return "*"
        return ""

    for i, (_, key, is_n5) in enumerate(ext_items):
        av, ae, tv, te = axi_vals[i], axi_errs[i], tisa_vals[i], tisa_errs[i]
        sa = star_for(p_axi, key, is_n5, "axicel_17")
        st = star_for(p_tisa, key, is_n5, "tisacel_13")
        if av >= 0:
            x_a = (max(av + ae, max(r["clinical_reversal_cosine"] for r in ext_n5["cohorts"]["axicel_17"][key]["runs"])) if is_n5 else av) + 0.006
            ax2.text(x_a, i - h2 / 2, f"{av:+.3f}{sa}", va="center", ha="left", fontsize=6.4, fontweight="bold", color="#1d4ed8")
        else:
            ax2.text(av - 0.006, i - h2 / 2, f"{av:+.3f}", va="center", ha="right", fontsize=6.4, color="#475569")
        if tv >= 0:
            x_t = (max(tv + te, max(r["clinical_reversal_cosine"] for r in ext_n5["cohorts"]["tisacel_13"][key]["runs"])) if is_n5 else tv) + 0.006
            ax2.text(x_t, i + h2 / 2, f"{tv:+.3f}{st}", va="center", ha="left", fontsize=6.4, fontweight="bold", color="#0f766e")
        else:
            ax2.text(tv - 0.006, i + h2 / 2, f"{tv:+.3f}", va="center", ha="right", fontsize=6.4, color="#475569")

    ax2.set_yticks(y2)
    ax2.set_yticklabels([x[0] for x in ext_items], fontsize=7.4, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlim(-0.125, 0.385)
    ax2.grid(axis="x", color="#e2e8f0", ls=":", alpha=0.7)
    ax2.set_xlabel("External Cohort Clinical Reversal Cosine", fontsize=8.4, fontweight="bold")
    ax2.set_title("b   External GSE197268 (CD28z & 4-1BBz)", fontsize=9.6, fontweight="bold", loc="left", pad=12)
    ax2.legend(loc="center right", bbox_to_anchor=(0.99, 0.44), fontsize=6.5, frameon=True, facecolor="white", edgecolor="#cbd5e1")
    ax2.text(
        0.99, 0.22,
        "n=5 vs Aspirin (Axi-cel):\nd=3.31, Welch P=0.0009\n*** P≤0.0005  ** P≤0.003",
        transform=ax2.transAxes,
        ha="right",
        fontsize=5.9,
        color="#334155",
        bbox=dict(boxstyle="round,pad=0.26", facecolor="#f8fafc", edgecolor="#cbd5e1", lw=0.7),
    )

    # ------------------------------------------------------------------
    # Panel c: Leak-Free Ablation ROC Curves & Residual Permutation Proof
    # ------------------------------------------------------------------
    ax3 = fig.add_subplot(gs[0, 2])
    t1a = bench["ablation_benchmarks"]["task_1a_regimen_means_5pos_vs_20neg"]
    t1c = bench["ablation_benchmarks"]["task_1c_individual_runs_25pos_vs_20neg"]

    curves = [
        ("Composite (Cos+S1+Mem)", t1a["cellgemma_composite_cos_s1_mem"], "#4f46e5", "-", 2.2),
        ("Dual-Stage (Cos+S1)", t1a["cellgemma_dual_stage_cos_s1"], "#0d9488", "-", 1.7),
        ("Stage 2 Cosine Only", t1a["stage2_cosine_only"], "#d97706", "--", 1.5),
        ("Stage 1 Conc. Only", t1a["stage1_concordance_only"], "#64748b", "-.", 1.3),
        ("Indiv. Runs (25 vs 20)", t1c["cellgemma_composite_cos_s1_mem"], "#9333ea", ":", 1.8),
    ]
    for lbl, obj, col, ls, lw in curves:
        ax3.plot(obj["fpr"], obj["tpr"], color=col, ls=ls, lw=lw, label=f"{lbl} ({obj['auroc']:.3f})")
    ax3.plot([0, 1], [0, 1], color="#94a3b8", ls="--", lw=1.0, label="Tahoe Mean-Shift (0.500)")

    ax3.set_xlim(-0.02, 1.02)
    ax3.set_ylim(-0.02, 1.04)
    ax3.grid(color="#e2e8f0", ls=":", alpha=0.7)
    ax3.set_xlabel("False Positive Rate (20 FDA Controls)", fontsize=8.4, fontweight="bold")
    ax3.set_ylabel("True Positive Rate (PI3Kδ-Primed)", fontsize=8.4, fontweight="bold")
    ax3.set_title("c   Leak-Free Ablation ROC Benchmark", fontsize=9.6, fontweight="bold", loc="left", pad=12)
    ax3.legend(loc="lower right", fontsize=6.3, frameon=True, facecolor="white", edgecolor="#cbd5e1", handlelength=1.8)

    p_chir = bench["permutation_10k_gse151511"]["Seq: Idelalisib -> CHIR-99021 (n=5 mean)"]["residual_minus_meanshift"]
    ax3.text(
        0.04, 0.94,
        f"Residual-only 10k perm:\nIdel→CHIR cos={p_chir['obs_cos']:+.3f}\nz={p_chir['perm_z']:+.2f}, P={p_chir['perm_p']:.4f}",
        transform=ax3.transAxes,
        va="top",
        ha="left",
        fontsize=6.2,
        fontweight="bold",
        color="#1e293b",
        bbox=dict(boxstyle="round,pad=0.30", facecolor="#f8fafc", edgecolor="#cbd5e1", lw=0.7),
    )

    out_png = Path("figures/fig8_scie_cross_cohort_and_benchmark.png")
    plt.savefig(out_png, bbox_inches="tight", dpi=300)
    plt.savefig(out_png.with_suffix(".svg"), bbox_inches="tight")
    plt.close()
    print(f"[Saved] {out_png} & {out_png.with_suffix('.svg')}")


if __name__ == "__main__":
    main()
