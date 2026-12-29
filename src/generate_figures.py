"""Step 3: Generate 4 publication-grade figures for turritopsis-cart-rejuvenation."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

FIG_DIR = Path("figures")
FIG_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "DejaVu Sans", "Helvetica"],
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


def load_data() -> dict:
    return json.loads(Path("results/turritopsis_drug_screen.json").read_text())


def make_fig1_dose_response(data: dict) -> None:
    rows = [r for r in data["results"] if r["panel"] == "Dose_Response"]
    doses = [0.1, 1.0, 5.0]
    x = np.arange(len(doses))

    drugs = [
        ("Vorinostat", "Vorinostat / SAHA (HDACi)", "#0d9488", "o"),
        ("MK-2206", "MK-2206 (AKT inhibitor)", "#2563eb", "s"),
        ("Trametinib", "Trametinib (MEK1/2 inhibitor)", "#d97706", "^"),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=220)

    for dkey, label, col, mk in drugs:
        sub = {r["concentration_um"]: r for r in rows if r["drug"] == dkey}
        cos_y = [sub[d]["clinical_reversal_cosine"] for d in doses]
        mem_y = [sub[d]["delta_memory"] for d in doses]
        ax1.plot(x, cos_y, marker=mk, linewidth=2.4, markersize=8.5, color=col, label=label)
        ax2.plot(x, mem_y, marker=mk, linewidth=2.4, markersize=8.5, color=col, label=label)

    base_cos = data["mean_shift_baseline"]["clinical_reversal_cosine"]
    ax1.axhline(base_cos, color="#64748b", linestyle="--", linewidth=1.4, label=f"Tahoe Baseline ({base_cos:+.3f})")
    ax1.set_xticks(x)
    ax1.set_xticklabels(["0.1 uM", "1.0 uM", "5.0 uM"], fontsize=10, fontweight="bold")
    ax1.set_xlabel("Drug Concentration", fontsize=10.5, fontweight="bold")
    ax1.set_ylabel("Clinical Reversal Cosine (vs CR − PD)", fontsize=10.5, fontweight="bold")
    ax1.set_title("A. Dose-Dependent Clinical Reversal Alignment", fontsize=11, fontweight="bold", pad=10)
    ax1.legend(frameon=True, facecolor="white", edgecolor="#cbd5e1", fontsize=8.5)

    ax2.axhline(0.0, color="#0f172a", linewidth=1.0)
    ax2.annotate(
        "SAHA Sweet Spot\n(1.0 uM: +0.024)",
        xy=(1, 0.0244), xytext=(0.35, 0.027),
        fontsize=8.5, fontweight="bold", color="#0f766e",
        arrowprops=dict(arrowstyle="->", color="#0f766e", lw=1.3),
    )
    ax2.annotate(
        "High-Dose Collapse\n(5.0 uM: −0.022)",
        xy=(2, -0.0224), xytext=(1.15, -0.025),
        fontsize=8.5, fontweight="bold", color="#b91c1c",
        arrowprops=dict(arrowstyle="->", color="#b91c1c", lw=1.3),
    )
    ax2.set_xticks(x)
    ax2.set_xticklabels(["0.1 uM", "1.0 uM", "5.0 uM"], fontsize=10, fontweight="bold")
    ax2.set_ylim(-0.032, 0.036)
    ax2.set_xlabel("Drug Concentration", fontsize=10.5, fontweight="bold")
    ax2.set_ylabel("Predicted Memory / FOXO1 Signature Δ", fontsize=10.5, fontweight="bold")
    ax2.set_title("B. Non-Monotonic Memory Rejuvenation Window", fontsize=11, fontweight="bold", pad=10)
    ax2.legend(frameon=True, facecolor="white", edgecolor="#cbd5e1", fontsize=8.5, loc="lower left")

    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig1_dose_response_curves.png", bbox_inches="tight", dpi=300)
    plt.savefig(FIG_DIR / "fig1_dose_response_curves.svg", bbox_inches="tight")
    plt.close()


def make_fig2_pareto(data: dict) -> None:
    rows = data["results"]

    def group_of(r: dict) -> str:
        if r["panel"] == "Dual_Combo":
            return "Dual-Drug Synergy (+SAHA)"
        if "PI3K-AKT" in r["pathway"]:
            return "PI3K-AKT / mTOR Axis"
        if "RAS-MAPK" in r["pathway"]:
            return "RAS-MAPK Axis"
        return "Epigenetic (HDACi / DNMTi)"

    style = {
        "Dual-Drug Synergy (+SAHA)": ("#7c3aed", "D", 145),
        "PI3K-AKT / mTOR Axis": ("#2563eb", "o", 115),
        "RAS-MAPK Axis": ("#d97706", "^", 115),
        "Epigenetic (HDACi / DNMTi)": ("#0d9488", "s", 115),
    }

    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=220)
    ax.axvline(0.0, color="#94a3b8", linestyle="--", linewidth=1.2)
    ax.axhline(0.0, color="#94a3b8", linestyle="--", linewidth=1.2)

    # Highlight Top-Right Sweet Spot Quadrant
    ax.axvspan(0.0, 0.25, ymin=0.62, ymax=0.98, color="#ecfdf5", alpha=0.55, zorder=0)
    ax.text(
        0.135, 0.056,
        "Partial Rejuvenation Sweet Spot\n(Memory−Exhaustion ↑ & Cytotoxicity Kept)",
        ha="center", va="top", fontsize=9, fontweight="bold", color="#047857",
    )

    for grp, (col, mk, sz) in style.items():
        sub = [r for r in rows if group_of(r) == grp]
        ax.scatter(
            [r["delta_cytotoxicity"] for r in sub],
            [r["rejuv_score"] for r in sub],
            c=col, marker=mk, s=sz, edgecolor="#0f172a", linewidth=0.9, label=grp, zorder=4,
        )

    offsets = {
        "Idelalisib + Vorinostat": (8, 5),
        "Entinostat (1 uM)": (-98, 6),
        "Ipatasertib (1 uM)": (8, 5),
        "Trametinib + Vorinostat": (8, -12),
        "Vorinostat (1 uM)": (8, 5),
        "Vorinostat (5 uM)": (-75, -14),
        "Vorinostat (0.1 uM)": (8, 4),
        "MK-2206 + Vorinostat": (8, -14),
        "Sirolimus (1 uM)": (8, -4),
        "MK-2206 (0.1 uM)": (8, -14),
        "Idelalisib (1 uM)": (-85, -14),
    }
    for r in rows:
        if r["label"] in offsets:
            dx, dy = offsets[r["label"]]
            ax.annotate(
                r["label"],
                (r["delta_cytotoxicity"], r["rejuv_score"]),
                xytext=(dx, dy), textcoords="offset points",
                fontsize=8.5, fontweight="bold", color="#1e293b",
                arrowprops=dict(arrowstyle="-", color="#94a3b8", lw=0.7) if abs(dx) > 20 else None,
            )

    ax.set_xlabel("Antitumor Cytotoxicity Preservation (Δ Effector: GZMB, PRF1, IFNG, TNF)", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Partial Rejuvenation Index (Δ Memory/FOXO1 − Δ Exhaustion)", fontsize=10.5, fontweight="bold")
    ax.set_title("Partial Rejuvenation Pareto Trade-Off Landscape (18 Drug Conditions on Clinical PD CAR-T)", fontsize=11.5, fontweight="bold", pad=12)
    ax.set_xlim(-0.04, 0.25)
    ax.set_ylim(-0.10, 0.062)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#cbd5e1", fontsize=8.8)

    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig2_pareto_tradeoff.png", bbox_inches="tight", dpi=300)
    plt.savefig(FIG_DIR / "fig2_pareto_tradeoff.svg", bbox_inches="tight")
    plt.close()


def make_fig3_synergy(data: dict) -> None:
    rmap = {r["label"]: r for r in data["results"]}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=220)

    # Panel A: Super-additive Memory Rejuvenation (Idelalisib + Vorinostat)
    bars_a = [
        ("Idelalisib\n(1.0 uM)", rmap["Idelalisib (1 uM)"]["delta_memory"], "#2563eb"),
        ("Vorinostat\n(1.0 uM)", rmap["Vorinostat (1 uM)"]["delta_memory"], "#0d9488"),
        ("Additive\nExpectation", rmap["Idelalisib (1 uM)"]["delta_memory"] + rmap["Vorinostat (1 uM)"]["delta_memory"], "#94a3b8"),
        ("Idelalisib +\nVorinostat", rmap["Idelalisib + Vorinostat"]["delta_memory"], "#7c3aed"),
    ]
    xa = np.arange(len(bars_a))
    va = [b[1] for b in bars_a]
    ax1.bar(xa, va, color=[b[2] for b in bars_a], edgecolor="#0f172a", linewidth=0.9, width=0.56)
    for i, v in enumerate(va):
        ax1.text(i, v + 0.002, f"{v:+.4f}", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#0f172a")
    ax1.annotate(
        "2.2× Super-Additive\nMemory Synergy!",
        xy=(3, 0.0563), xytext=(1.9, 0.052),
        ha="center", fontsize=8.8, fontweight="bold", color="#6d28d9",
        arrowprops=dict(arrowstyle="->", color="#6d28d9", lw=1.4),
    )
    ax1.set_xticks(xa)
    ax1.set_xticklabels([b[0] for b in bars_a], fontsize=9.5, fontweight="bold")
    ax1.set_ylim(0, 0.068)
    ax1.set_ylabel("Predicted Memory / FOXO1 Signature Δ", fontsize=10, fontweight="bold")
    ax1.set_title("A. PI3Kδ + HDACi Super-Additive Memory Synergy", fontsize=10.8, fontweight="bold", pad=10)

    # Panel B: Stage 1 Clinical Concordance Jump (Single vs +Vorinostat Combo)
    groups = ["MK-2206\n(AKT)", "Trametinib\n(MEK)", "Idelalisib\n(PI3Kδ)"]
    single_s1 = [
        rmap["MK-2206 (1 uM)"]["stage1_net_reversal"],
        rmap["Trametinib (1 uM)"]["stage1_net_reversal"],
        rmap["Idelalisib (1 uM)"]["stage1_net_reversal"],
    ]
    combo_s1 = [
        rmap["MK-2206 + Vorinostat"]["stage1_net_reversal"],
        rmap["Trametinib + Vorinostat"]["stage1_net_reversal"],
        rmap["Idelalisib + Vorinostat"]["stage1_net_reversal"],
    ]
    xb = np.arange(len(groups))
    w = 0.34
    ax2.bar(xb - w / 2, single_s1, w, color="#94a3b8", edgecolor="#0f172a", linewidth=0.8, label="Single Drug (1.0 uM)")
    ax2.bar(xb + w / 2, combo_s1, w, color="#7c3aed", edgecolor="#0f172a", linewidth=0.8, label="Dual Combo (+0.5 uM SAHA)")
    ax2.axhline(0.0, color="#0f172a", linewidth=1.0)
    for i, (sv, cv) in enumerate(zip(single_s1, combo_s1)):
        ax2.text(i - w / 2, sv + (1.5 if sv >= 0 else -4.2), f"{sv:+d}", ha="center", fontsize=9, fontweight="bold", color="#334155")
        ax2.text(i + w / 2, cv + 1.5, f"{cv:+d}", ha="center", fontsize=9.2, fontweight="bold", color="#5b21b6")
    ax2.set_xticks(xb)
    ax2.set_xticklabels(groups, fontsize=9.8, fontweight="bold")
    ax2.set_ylim(-18, 52)
    ax2.set_ylabel("Stage 1 Net Clinical Concordance (#Conc − #Disc)", fontsize=9.8, fontweight="bold")
    ax2.set_title("B. Single Drug vs +SAHA Combo (Stage 1 Concordance)", fontsize=10.8, fontweight="bold", pad=10)
    ax2.legend(frameon=True, facecolor="white", edgecolor="#cbd5e1", fontsize=8.8)

    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig3_dual_drug_synergy.png", bbox_inches="tight", dpi=300)
    plt.savefig(FIG_DIR / "fig3_dual_drug_synergy.svg", bbox_inches="tight")
    plt.close()


def make_fig4_rankings(data: dict) -> None:
    rows = data["results"]
    base_cos = data["mean_shift_baseline"]["clinical_reversal_cosine"]

    top_cos = sorted(rows, key=lambda r: r["clinical_reversal_cosine"], reverse=True)[:10]
    top_s1 = sorted(rows, key=lambda r: r["stage1_net_reversal"], reverse=True)[:10]

    def bar_col(r: dict) -> str:
        if r["panel"] == "Dual_Combo":
            return "#7c3aed"
        if "PI3K-AKT" in r["pathway"]:
            return "#2563eb"
        if "RAS-MAPK" in r["pathway"]:
            return "#d97706"
        return "#0d9488"

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.8), dpi=220)

    y1 = np.arange(len(top_cos))
    ax1.barh(y1, [r["clinical_reversal_cosine"] for r in top_cos], color=[bar_col(r) for r in top_cos], edgecolor="#0f172a", linewidth=0.8, height=0.62)
    ax1.axvline(base_cos, color="#64748b", linestyle="--", linewidth=1.6, label=f"Tahoe Baseline ({base_cos:+.3f})")
    for i, r in enumerate(top_cos):
        v = r["clinical_reversal_cosine"]
        ax1.text(v + 0.0025, i, f"{v:+.3f}", va="center", ha="left", fontsize=8.8, fontweight="bold", color="#0f172a")
    ax1.set_yticks(y1)
    ax1.set_yticklabels([r["label"] for r in top_cos], fontsize=9, fontweight="bold")
    ax1.invert_yaxis()
    ax1.set_xlim(0, 0.145)
    ax1.set_xlabel("Clinical Reversal Cosine Similarity (Stage 2 LFC vs CR − PD)", fontsize=9.5, fontweight="bold")
    ax1.set_title("A. Top 10 by Clinical Reversal Cosine", fontsize=10.8, fontweight="bold", pad=10)
    ax1.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#cbd5e1", fontsize=8.5)

    y2 = np.arange(len(top_s1))
    ax2.barh(y2, [r["stage1_net_reversal"] for r in top_s1], color=[bar_col(r) for r in top_s1], edgecolor="#0f172a", linewidth=0.8, height=0.62)
    for i, r in enumerate(top_s1):
        v = r["stage1_net_reversal"]
        ax2.text(v + 0.8, i, f"{v:+d}", va="center", ha="left", fontsize=8.8, fontweight="bold", color="#0f172a")
    ax2.set_yticks(y2)
    ax2.set_yticklabels([r["label"] for r in top_s1], fontsize=9, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlim(0, 50)
    ax2.set_xlabel("Stage 1 Net Clinical Concordance (Decoder-Independent)", fontsize=9.5, fontweight="bold")
    ax2.set_title("B. Top 10 by Stage 1 Rank Concordance", fontsize=10.8, fontweight="bold", pad=10)

    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig4_stage1_and_clinical_alignment.png", bbox_inches="tight", dpi=300)
    plt.savefig(FIG_DIR / "fig4_stage1_and_clinical_alignment.svg", bbox_inches="tight")
    plt.close()


def main() -> None:
    data = load_data()
    make_fig1_dose_response(data)
    make_fig2_pareto(data)
    make_fig3_synergy(data)
    make_fig4_rankings(data)
    print("[Saved] All 4 figures under figures/")


if __name__ == "__main__":
    main()
