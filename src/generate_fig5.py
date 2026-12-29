"""Generate Fig 5: Replicate Consensus Validation (n=5, mean +/- SD + Welch t-test) for turritopsis-cart-rejuvenation."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import ttest_ind

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "svg.fonttype": "none",
    "axes.edgecolor": "#cbd5e1",
    "axes.linewidth": 1.0,
    "axes.grid": True,
    "grid.color": "#e2e8f0",
    "grid.linestyle": "--",
    "grid.alpha": 0.7,
    "figure.facecolor": "white",
    "axes.facecolor": "#fcfcfd",
})


def main() -> None:
    d = json.loads(Path("results/replicate_validation_n5.json").read_text())
    s = d["summary"]
    order = ["Idelalisib + Vorinostat", "Idelalisib (1 uM)", "Vorinostat (5 uM)"]
    labels = ["Idelalisib +\nVorinostat\n(1.0 + 0.5 uM)", "Idelalisib\n(1.0 uM\nSingle)", "Vorinostat\n(5.0 uM\nHigh-Dose)"]
    colors = ["#7c3aed", "#2563eb", "#e11d48"]

    # Compute exact Welch p-values for Stage 1 and Clinical Reversal Cosine
    combo_cos = [r["clinical_reversal_cosine"] for r in s["Idelalisib + Vorinostat"]["runs"]]
    saha5_cos = [r["clinical_reversal_cosine"] for r in s["Vorinostat (5 uM)"]["runs"]]
    _, p_cos = ttest_ind(combo_cos, saha5_cos, equal_var=False)

    combo_s1 = [r["stage1_net_reversal"] for r in s["Idelalisib + Vorinostat"]["runs"]]
    idel_s1 = [r["stage1_net_reversal"] for r in s["Idelalisib (1 uM)"]["runs"]]
    _, p_s1 = ttest_ind(combo_s1, idel_s1, equal_var=False)

    d["stat_tests"]["Combo_vs_Idelalisib (1 uM)"]["p_stage1_welch"] = round(float(p_s1), 5)
    Path("results/replicate_validation_n5.json").write_text(
        json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"[turritopsis] Combo vs SAHA 5uM p_cos={p_cos:.5f} | Combo vs Idelalisib p_stage1={p_s1:.5f}")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.7), dpi=220)
    x = np.arange(len(order))
    rng = np.random.default_rng(42)

    # Panel A: Clinical Reversal Cosine (n=5)
    c_means = [s[k]["cos_mean"] for k in order]
    c_sds = [s[k]["cos_sd"] for k in order]
    ax1.bar(x, c_means, yerr=c_sds, capsize=6, color=colors, alpha=0.82, edgecolor="#0f172a", linewidth=1.0, width=0.52,
            error_kw=dict(ecolor="#0f172a", lw=1.4))
    for i, k in enumerate(order):
        pts = [r["clinical_reversal_cosine"] for r in s[k]["runs"]]
        jitter = rng.uniform(-0.11, 0.11, size=len(pts))
        ax1.scatter(np.full(len(pts), i) + jitter, pts, color="#ffffff", edgecolor="#0f172a", s=46, linewidth=1.2, zorder=5)
    ax1.axhline(0.0458, color="#64748b", linestyle="--", lw=1.4, label="Tahoe Baseline (+0.046)")
    y_br = 0.155
    ax1.plot([0, 0, 2, 2], [y_br - 0.006, y_br, y_br, y_br - 0.006], color="#0f172a", lw=1.3)
    ax1.text(1.0, y_br + 0.004, f"Welch p = {p_cos:.4f} (**)", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#5b21b6")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9.3, fontweight="bold")
    ax1.set_ylim(-0.04, 0.185)
    ax1.set_ylabel("Clinical Reversal Cosine (vs CR − PD, n=5)", fontsize=9.8, fontweight="bold")
    ax1.set_title("A. Clinical Reversal Reproducibility (temp=0.7)", fontsize=10.6, fontweight="bold", pad=10)
    ax1.legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#cbd5e1", fontsize=8.5)

    # Panel B: Decoder-Independent Stage 1 Concordance (n=5)
    s1_means = [s[k]["s1_mean"] for k in order]
    s1_sds = [s[k]["s1_sd"] for k in order]
    ax2.bar(x, s1_means, yerr=s1_sds, capsize=6, color=colors, alpha=0.82, edgecolor="#0f172a", linewidth=1.0, width=0.52,
            error_kw=dict(ecolor="#0f172a", lw=1.4))
    for i, k in enumerate(order):
        pts = [r["stage1_net_reversal"] for r in s[k]["runs"]]
        jitter = rng.uniform(-0.11, 0.11, size=len(pts))
        ax2.scatter(np.full(len(pts), i) + jitter, pts, color="#ffffff", edgecolor="#0f172a", s=46, linewidth=1.2, zorder=5)
    ax2.axhline(0.0, color="#64748b", lw=1.0)
    y_br2 = 41.0
    ax2.plot([0, 0, 1, 1], [y_br2 - 2.0, y_br2, y_br2, y_br2 - 2.0], color="#0f172a", lw=1.3)
    ax2.text(0.5, y_br2 + 1.2, f"Welch p = {p_s1:.4f} (**)", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#5b21b6")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9.3, fontweight="bold")
    ax2.set_ylim(-24, 50)
    ax2.set_ylabel("Stage 1 Net Clinical Concordance (n=5)", fontsize=9.8, fontweight="bold")
    ax2.set_title("B. Decoder-Independent Stage 1 Synergy Reproducibility", fontsize=10.5, fontweight="bold", pad=10)

    plt.tight_layout()
    plt.savefig("figures/fig5_replicate_validation.png", bbox_inches="tight", dpi=300)
    plt.savefig("figures/fig5_replicate_validation.svg", bbox_inches="tight")
    plt.close()
    print("[Saved] figures/fig5_replicate_validation.png")


if __name__ == "__main__":
    main()
