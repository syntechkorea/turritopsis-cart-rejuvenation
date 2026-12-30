"""Generate Fig 6: Empirical Null, Individual PD LOPO, and Sequential Two-Step Validation.

  Panel A: Empirical Null Distribution (20 FDA-approved Negative-Control small molecules)
           vs Turritopsis candidate panel and n=5 Lead Combination (Mann-Whitney U test).
  Panel B: Inter-Patient Generalizability across all 4 individual PD patients
           (ac03, ac04, ac11, ac22) using Leave-One-Patient-Out (LOPO) clinical vectors.
  Panel C: Strictly In-Distribution Sequential Two-Step Single-Drug Inference
           (order dependence: Idelalisib -> Vorinostat vs reverse, plus selective HDAC1/3i
           Idelalisib -> Entinostat) compared with Co-Prompt regimens.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "svg.fonttype": "none",
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#e2e8f0",
    "grid.linestyle": "--",
    "grid.alpha": 0.65,
    "figure.facecolor": "white",
    "axes.facecolor": "#ffffff",
})


def main() -> None:
    val = json.loads(Path("results/biorxiv_validation.json").read_text(encoding="utf-8"))
    screen = json.loads(Path("results/turritopsis_drug_screen.json").read_text(encoding="utf-8"))
    rep = json.loads(Path("results/replicate_validation_n5.json").read_text(encoding="utf-8"))

    stats = val["statistical_summary"]
    neg_runs = val["module_a_negative_controls"]
    pt_runs = val["module_b_patient_level"]
    seq_runs = val["module_c_sequential_vs_coprompt"]

    fig = plt.figure(figsize=(14.4, 4.7), dpi=280)
    gs = fig.add_gridspec(1, 3, width_ratios=[1.12, 1.18, 1.12], wspace=0.44)

    # ------------------------------------------------------------------
    # Panel A: Empirical 20-Drug Null Distribution vs Lead Combination
    # ------------------------------------------------------------------
    ax1 = fig.add_subplot(gs[0, 0])
    neg_cos = [r["clinical_reversal_cosine"] for r in neg_runs]
    cand_single = [r["clinical_reversal_cosine"] for r in screen["results"] if r["panel"] != "Dual_Combo"]
    lead_n5 = [r["clinical_reversal_cosine"] for r in rep["summary"]["Idelalisib + Vorinostat"]["runs"]]
    co_ent = [r["clinical_reversal_cosine"] for r in seq_runs if r["label"] == "Co-Prompt: Idelalisib + Entinostat"][0]

    groups = [neg_cos, cand_single, lead_n5]
    positions = [0, 1, 2]
    g_colors = ["#94a3b8", "#3b82f6", "#7c3aed"]
    g_labels = [
        "Negative Controls\n(20 FDA Drugs,\n1.0 uM)",
        "Turritopsis Single\nScreen Panel\n(n = 15)",
        "Idelalisib + SAHA\nReplicates\n(n = 5)",
    ]

    bp = ax1.boxplot(
        groups,
        positions=positions,
        widths=0.46,
        patch_artist=True,
        showfliers=False,
        medianprops=dict(color="#0f172a", lw=1.8),
        whiskerprops=dict(color="#475569", lw=1.1),
        capprops=dict(color="#475569", lw=1.1),
    )
    for patch, col in zip(bp["boxes"], g_colors):
        patch.set_facecolor(col)
        patch.set_alpha(0.35)
        patch.set_edgecolor("#0f172a")
        patch.set_linewidth(1.0)

    rng = np.random.default_rng(7)
    for pos, vals, col in zip(positions, groups, g_colors):
        jit = rng.uniform(-0.12, 0.12, size=len(vals))
        ax1.scatter(
            np.full(len(vals), pos) + jit,
            vals,
            color=col,
            edgecolor="#0f172a",
            s=36,
            linewidth=0.8,
            alpha=0.9,
            zorder=4,
        )

    # Highlight Idelalisib + Entinostat star on Panel A
    ax1.scatter([2.24], [co_ent], marker="*", s=160, color="#d97706", edgecolor="#0f172a", lw=0.8, zorder=6)
    ax1.annotate(
        f"Idel+Ent\n(+{co_ent:.3f})",
        xy=(2.24, co_ent),
        xytext=(1.58, 0.143),
        fontsize=7.6,
        fontweight="bold",
        color="#b45309",
        arrowprops=dict(arrowstyle="->", color="#b45309", lw=0.95),
    )

    ax1.axhline(0.0458, color="#64748b", linestyle=":", lw=1.2, label="Tahoe Baseline (+0.046)")
    p_mw = stats["lead_combo_n5_vs_null"]["mannwhitney_cos_p"]
    p_s1 = stats["lead_combo_n5_vs_null"]["mannwhitney_s1_p"]
    y_br = 0.178
    ax1.plot([0, 0, 2, 2], [y_br - 0.006, y_br, y_br, y_br - 0.006], color="#0f172a", lw=1.1)
    ax1.text(
        1.0,
        y_br + 0.004,
        f"Mann-Whitney p = {p_mw:.3f} (*)\n(Stage 1 p = {p_s1:.3f})",
        ha="center",
        va="bottom",
        fontsize=7.8,
        fontweight="bold",
        color="#5b21b6",
    )

    ax1.set_xticks(positions)
    ax1.set_xticklabels(g_labels, fontsize=7.8, fontweight="bold")
    ax1.set_ylim(-0.025, 0.218)
    ax1.set_ylabel("Clinical Reversal Cosine (CR − PD)", fontsize=9.0, fontweight="bold")
    ax1.set_title("a   Empirical 20-Drug Null Distribution", fontsize=10.0, fontweight="bold", loc="left", pad=8)
    ax1.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#cbd5e1", fontsize=7.4)

    # ------------------------------------------------------------------
    # Panel B: Inter-Patient Generalizability (LOPO Stage 1 across 4 PD patients)
    # ------------------------------------------------------------------
    ax2 = fig.add_subplot(gs[0, 1])
    cond_order = [
        "Trametinib + Vorinostat",
        "Idelalisib + Vorinostat",
        "Idelalisib (1 uM)",
        "Entinostat (1 uM)",
        "Aspirin (1 uM)",
    ]
    cond_short = [
        "Tram+\nSAHA\n(4/4 +)",
        "Idel+\nSAHA\n(4/4 cos+)",
        "Idel.\n(1 uM)",
        "Ent.\n(1 uM)",
        "Aspirin\n(Neg)",
    ]
    cond_cols = ["#0f766e", "#7c3aed", "#2563eb", "#d97706", "#94a3b8"]
    pt_markers = {"ac03": "o", "ac04": "s", "ac11": "^", "ac22": "D"}
    pt_colors = {"ac03": "#1e293b", "ac04": "#b91c1c", "ac11": "#0369a1", "ac22": "#15803d"}

    by_c: dict[str, dict[str, dict]] = {}
    for r in pt_runs:
        by_c.setdefault(r["condition"], {})[r["patient"]] = r

    x2 = np.arange(len(cond_order))
    means = [np.mean([by_c[c][p]["stage1_net_reversal"] for p in pt_markers]) for c in cond_order]
    sds = [np.std([by_c[c][p]["stage1_net_reversal"] for p in pt_markers], ddof=1) for c in cond_order]

    ax2.bar(
        x2,
        means,
        yerr=sds,
        capsize=4,
        color=cond_cols,
        alpha=0.35,
        edgecolor="#0f172a",
        lw=0.95,
        width=0.56,
        error_kw=dict(ecolor="#334155", lw=1.1),
    )
    offsets = {"ac03": -0.14, "ac04": -0.05, "ac11": 0.05, "ac22": 0.14}
    for pid, mk in pt_markers.items():
        ys = [by_c[c][pid]["stage1_net_reversal"] for c in cond_order]
        ax2.scatter(
            x2 + offsets[pid],
            ys,
            marker=mk,
            s=40,
            color=pt_colors[pid],
            edgecolor="white",
            lw=0.6,
            zorder=5,
            label=pid,
        )

    ax2.axhline(0.0, color="#475569", lw=0.9)
    p_tram = stats["patient_level_summary"]["Trametinib + Vorinostat"]["paired_t_vs_aspirin_s1_p"]
    p_idel = stats["patient_level_summary"]["Idelalisib (1 uM)"]["paired_t_vs_aspirin_s1_p"]
    y_b1 = 74
    ax2.plot([0, 0, 4, 4], [y_b1 - 4, y_b1, y_b1, y_b1 - 4], color="#0f172a", lw=1.0)
    ax2.text(2.0, y_b1 + 2, f"Paired t-test p = {p_tram:.3f} (*)", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#0f766e")

    ax2.set_xticks(x2)
    ax2.set_xticklabels(cond_short, fontsize=7.6, fontweight="bold")
    ax2.set_ylim(-92, 92)
    ax2.set_ylabel("LOPO Stage 1 Net Reversal (per patient)", fontsize=8.8, fontweight="bold")
    ax2.set_title("b   Inter-Patient Generalizability (4 PD Patients)", fontsize=10.0, fontweight="bold", loc="left", pad=8)
    ax2.legend(title="PD Patient", title_fontsize=7.2, fontsize=7.0, ncol=2, loc="lower left", frameon=True, facecolor="white", edgecolor="#cbd5e1")

    # ------------------------------------------------------------------
    # Panel C: Strictly In-Distribution Sequential 2-Step vs Co-Prompt
    # ------------------------------------------------------------------
    ax3 = fig.add_subplot(gs[0, 2])
    seq_labels = [
        "Seq: Idel -> Ent\n(HDAC1/3i)",
        "Seq: Idel -> SAHA\n(PI3Kd first)",
        "Seq: SAHA -> Idel\n(HDACi first)",
        "Seq: Tram -> SAHA\n(MEK first)",
        "Co: Idel + Ent\n(Co-prompt)",
    ]
    seq_map = {r["label"]: r for r in seq_runs}
    seq_keys = [
        "Seq: Idelalisib -> Entinostat",
        "Seq: Idelalisib -> Vorinostat",
        "Seq: Vorinostat -> Idelalisib",
        "Seq: Trametinib -> Vorinostat",
        "Co-Prompt: Idelalisib + Entinostat",
    ]
    mem_vals = [seq_map[k]["delta_memory"] for k in seq_keys]
    exh_vals = [seq_map[k]["delta_exhaustion"] for k in seq_keys]
    cos_vals = [seq_map[k]["clinical_reversal_cosine"] for k in seq_keys]

    y3 = np.arange(len(seq_keys))
    h = 0.34
    ax3.barh(y3 - h / 2, mem_vals, height=h, color="#0d9488", edgecolor="#0f172a", lw=0.8, label="Δ Memory (FOXO1)")
    ax3.barh(y3 + h / 2, exh_vals, height=h, color="#e11d48", alpha=0.8, edgecolor="#0f172a", lw=0.8, label="Δ Exhaustion")
    ax3.axvline(0.0, color="#475569", lw=0.9)

    for i, (mv, cv) in enumerate(zip(mem_vals, cos_vals)):
        x_txt = max(mv, exh_vals[i], 0.0) + 0.003
        ax3.text(x_txt, i, f"cos {cv:+.3f}", va="center", ha="left", fontsize=7.5, fontweight="bold", color="#334155")

    ax3.set_yticks(y3)
    ax3.set_yticklabels(seq_labels, fontsize=7.8, fontweight="bold")
    ax3.invert_yaxis()
    ax3.set_xlim(-0.015, 0.102)
    ax3.set_xlabel("Signature Delta (Stage 2 LFC)", fontsize=8.8, fontweight="bold")
    ax3.set_title("c   In-Distribution Sequential vs Co-Prompt", fontsize=10.0, fontweight="bold", loc="left", pad=8)
    ax3.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#cbd5e1", fontsize=7.4)

    out_path = Path("figures/fig6_biorxiv_validation.png")
    plt.savefig(out_path, bbox_inches="tight", dpi=300)
    plt.savefig(out_path.with_suffix(".svg"), bbox_inches="tight")
    plt.close()
    print(f"[Saved] {out_path}")


if __name__ == "__main__":
    main()
