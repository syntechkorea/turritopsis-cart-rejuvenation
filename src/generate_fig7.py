"""Generate Fig 7: Multi-Scale AlphaFold Kinome (3D Phosphorylation) x CellGemma Closed-Loop Discovery.

  Panel a: AlphaFold Kinome 3D kinase-substrate score heatmap across 11 CAR-T regulators
           (Memory/FoxO, Epigenetic HDAC/TET, Exhaustion) showing CSNK2A1 (CK2) as the #1
           HDAC1/2/3 & TOX hub, AKT1/SGK1 on FOXO1, GSK3B on FOXO1 S325, and CK1 on HDAC3/TCF7.
  Panel b: Human FOXO1 (Q12778) structural phosphosite landscape (T24, S249, S256, S319, S322,
           T323, S325) with AlphaFold Kinome site confidence and top predicted kinases.
  Panel c: Closed-loop CellGemma validation comparing AlphaFold-Kinome-nominated single agents
           against sequential PI3Kd-primed regimens (Idelalisib -> X) on Clinical Cosine and
           Net Rejuvenation (Delta Memory - Delta Exhaustion).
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
    "figure.facecolor": "white",
    "axes.facecolor": "#ffffff",
})


def main() -> None:
    af = json.loads(Path("results/alphafold_kinome_analysis.json").read_text(encoding="utf-8"))
    kl = json.loads(Path("results/kinome_closed_loop.json").read_text(encoding="utf-8"))
    val = json.loads(Path("results/biorxiv_validation.json").read_text(encoding="utf-8"))

    sub_map = {s["gene"]: s for s in af["substrates"]}

    fig = plt.figure(figsize=(15.4, 4.9), dpi=280)
    gs = fig.add_gridspec(1, 3, width_ratios=[1.38, 1.05, 1.15], wspace=0.48)

    # ------------------------------------------------------------------
    # Panel a: AlphaFold Kinome 3D Kinase-Substrate Heatmap
    # ------------------------------------------------------------------
    ax1 = fig.add_subplot(gs[0, 0])
    kinases = ["CSNK2A1", "AKT1", "SGK1", "GSK3B", "CSNK1D", "CSNK1E", "MAPK8", "PLK1", "PRKAA1"]
    k_labels = [
        "CSNK2A1 (CK2α)",
        "AKT1",
        "SGK1",
        "GSK3B",
        "CSNK1D (CK1δ)",
        "CSNK1E (CK1ε)",
        "MAPK8 (JNK1)",
        "PLK1",
        "PRKAA1 (AMPK)",
    ]
    subs = ["FOXO1", "TCF7", "LEF1", "BACH2", "HDAC1", "HDAC2", "HDAC3", "TET2", "PRDM1", "NR4A3", "TOX"]

    mat = np.zeros((len(kinases), len(subs)), dtype=float)
    site_txt = [["" for _ in subs] for _ in kinases]

    for j, sg in enumerate(subs):
        s_obj = sub_map[sg]
        # Compute max score and site for each kinase across all sites of sg
        best: dict[str, tuple[float, str]] = {}
        for st in s_obj["sites"]:
            for k in st["top_kinases"]:
                kn = k["kinase"]
                sc = float(k["score"])
                if kn not in best or sc > best[kn][0]:
                    best[kn] = (sc, st["site"])
        for i, kn in enumerate(kinases):
            if kn in best:
                mat[i, j] = best[kn][0]
                if best[kn][0] >= 0.40:
                    site_txt[i][j] = best[kn][1]

    im = ax1.imshow(mat, cmap="YlGnBu", vmin=0.0, vmax=0.75, aspect="auto")
    ax1.set_xticks(np.arange(len(subs)))
    ax1.set_xticklabels(subs, rotation=45, ha="right", fontsize=7.6, fontweight="bold")
    ax1.set_yticks(np.arange(len(kinases)))
    ax1.set_yticklabels(k_labels, fontsize=7.6, fontweight="bold")

    # Group dividers between Memory (0-3), Epigenetic (4-7), Exhaustion (8-10)
    ax1.axvline(3.5, color="#0f172a", lw=1.2, ls="--")
    ax1.axvline(7.5, color="#0f172a", lw=1.2, ls="--")
    ax1.text(1.5, -0.68, "Memory", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#0f766e")
    ax1.text(5.5, -0.68, "Epigenetic", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#7c3aed")
    ax1.text(9.0, -0.68, "Exhaust.", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#be123c")

    for i in range(len(kinases)):
        for j in range(len(subs)):
            v = mat[i, j]
            if v >= 0.35:
                col = "white" if v >= 0.50 else "#0f172a"
                lbl = f"{v:.2f}"
                if site_txt[i][j]:
                    lbl = f"{v:.2f}\n{site_txt[i][j]}"
                ax1.text(j, i, lbl, ha="center", va="center", fontsize=5.6, fontweight="bold", color=col, linespacing=0.95)

    cbar = plt.colorbar(im, ax=ax1, fraction=0.036, pad=0.03)
    cbar.set_label("AlphaFold Kinome Score", fontsize=7.6, fontweight="bold")
    cbar.ax.tick_params(labelsize=7.0)
    ax1.set_title("a   AlphaFold Kinome 3D Signaling Matrix", fontsize=9.8, fontweight="bold", loc="left", pad=22)

    # ------------------------------------------------------------------
    # Panel b: FOXO1 (Q12778) Structural Phosphosite Confidence & Kinases
    # ------------------------------------------------------------------
    ax2 = fig.add_subplot(gs[0, 1])
    foxo_sites = [s for s in sub_map["FOXO1"]["sites"] if s["residue_num"] in (24, 249, 256, 319, 322, 323, 325)]
    foxo_sites.sort(key=lambda x: x["residue_num"])

    y_pos = np.arange(len(foxo_sites))
    confs = [s["confidence"] for s in foxo_sites]
    top_ks = [s["top_kinases"][0]["kinase"] for s in foxo_sites]
    top_scs = [s["top_kinases"][0]["score"] for s in foxo_sites]
    sec_ks = [
        f"{s['top_kinases'][3]['kinase']}({s['top_kinases'][3]['score']:.2f})"
        if s["residue_num"] in (24, 256, 319) and len(s["top_kinases"]) > 3
        else (f"{s['top_kinases'][1]['kinase']}({s['top_kinases'][1]['score']:.2f})" if len(s["top_kinases"]) > 1 else "")
        for s in foxo_sites
    ]

    bar_cols = []
    for k in top_ks:
        if k.startswith("AKT"):
            bar_cols.append("#2563eb")
        elif k == "GSK3B":
            bar_cols.append("#d97706")
        else:
            bar_cols.append("#64748b")

    ax2.barh(y_pos, confs, height=0.58, color=bar_cols, alpha=0.84, edgecolor="#0f172a", lw=0.85)
    for i, (st, tk, ts, sk) in enumerate(zip(foxo_sites, top_ks, top_scs, sec_ks)):
        ax2.text(
            st["confidence"] + 0.08,
            i,
            f"{tk} ({ts:.2f}) · {sk}",
            va="center",
            ha="left",
            fontsize=6.9,
            fontweight="bold",
            color="#1e293b",
        )

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([f"FOXO1 {s['site']}" for s in foxo_sites], fontsize=8.0, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlim(0, 6.8)
    ax2.set_ylim(6.7, -0.6)
    ax2.grid(axis="x", color="#e2e8f0", ls="--", alpha=0.7)
    ax2.set_xlabel("AlphaFold Kinome Site Confidence", fontsize=8.6, fontweight="bold")
    ax2.set_title("b   FOXO1 Export-Site 3D Phospho-Map", fontsize=9.8, fontweight="bold", loc="left", pad=22)

    from matplotlib.patches import Patch
    ax2.legend(
        handles=[
            Patch(facecolor="#2563eb", edgecolor="#0f172a", label="AKT1/2/3 (PI3Kδ)"),
            Patch(facecolor="#d97706", edgecolor="#0f172a", label="GSK3B (S325)"),
            Patch(facecolor="#64748b", edgecolor="#0f172a", label="CDK5 (S249)"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.48, -0.15),
        ncol=3,
        fontsize=6.5,
        frameon=True,
        facecolor="white",
        edgecolor="#cbd5e1",
        handlelength=1.0,
        columnspacing=0.8,
    )

    # ------------------------------------------------------------------
    # Panel c: Closed-Loop CellGemma Validation (Single vs PI3Kd-Primed Seq)
    # ------------------------------------------------------------------
    ax3 = fig.add_subplot(gs[0, 2])
    s_map = {r["drug"]: r for r in kl["single_agents"]}
    c_map = {r["label"]: r for r in kl["combinations"]}
    v_seq = {r["label"]: r for r in val["module_c_sequential_vs_coprompt"]}

    items = [
        ("Silmitasertib\n(CK2i alone)", s_map["Silmitasertib"]["clinical_reversal_cosine"], s_map["Silmitasertib"]["rejuv_score"], "#94a3b8"),
        ("CHIR-99021\n(GSK3Bi alone)", s_map["CHIR-99021"]["clinical_reversal_cosine"], s_map["CHIR-99021"]["rejuv_score"], "#94a3b8"),
        ("Umbralisib\n(PI3Kδ/CK1ε)", kl["replicates_n5"]["Umbralisib"]["cos_mean"], s_map["Umbralisib"]["rejuv_score"], "#94a3b8"),
        ("Seq: Idel ->\nSilmitasertib", c_map["Seq: Idelalisib -> Silmitasertib"]["clinical_reversal_cosine"], c_map["Seq: Idelalisib -> Silmitasertib"]["rejuv_score"], "#0284c7"),
        ("Seq: Idel ->\nCHIR-99021", c_map["Seq: Idelalisib -> CHIR-99021"]["clinical_reversal_cosine"], c_map["Seq: Idelalisib -> CHIR-99021"]["rejuv_score"], "#d97706"),
        ("Seq: Idel ->\nEntinostat", v_seq["Seq: Idelalisib -> Entinostat"]["clinical_reversal_cosine"], v_seq["Seq: Idelalisib -> Entinostat"]["rejuv_score"], "#0d9488"),
    ]

    y3 = np.arange(len(items))
    h3 = 0.36
    cos_v = [x[1] for x in items]
    rej_v = [x[2] for x in items]

    ax3.barh(y3 - h3 / 2, cos_v, height=h3, color="#4f46e5", alpha=0.84, edgecolor="#0f172a", lw=0.8, label="Clinical Reversal Cosine")
    ax3.barh(y3 + h3 / 2, rej_v, height=h3, color="#0d9488", alpha=0.86, edgecolor="#0f172a", lw=0.8, label="Net Rejuv. (ΔMem − ΔExh)")
    ax3.axvline(0.0, color="#334155", lw=0.9)
    ax3.axvline(0.0596, color="#94a3b8", lw=1.1, ls=":", label="20-Drug Null Cos (+0.060)")
    ax3.axhline(2.5, color="#64748b", lw=0.9, ls="--")

    for i, (cv, rv) in enumerate(zip(cos_v, rej_v)):
        x_end = max(cv, rv, 0.0) + 0.004
        if i >= 3:
            ax3.text(x_end, i, f"cos {cv:+.3f}\nrej {rv:+.3f}", va="center", ha="left", fontsize=6.5, fontweight="bold", color="#0f172a", linespacing=1.0)

    ax3.set_yticks(y3)
    ax3.set_yticklabels([x[0] for x in items], fontsize=7.5, fontweight="bold")
    ax3.invert_yaxis()
    ax3.set_xlim(-0.075, 0.165)
    ax3.grid(axis="x", color="#e2e8f0", ls="--", alpha=0.7)
    ax3.set_xlabel("CellGemma Transcriptional Score", fontsize=8.6, fontweight="bold")
    ax3.set_title("c   Closed-Loop CellGemma Validation", fontsize=9.8, fontweight="bold", loc="left", pad=22)
    ax3.legend(
        loc="upper center",
        bbox_to_anchor=(0.50, -0.15),
        ncol=2,
        fontsize=6.4,
        frameon=True,
        facecolor="white",
        edgecolor="#cbd5e1",
        handlelength=1.1,
        columnspacing=0.8,
    )

    out_path = Path("figures/fig7_alphafold_kinome_multiscale.png")
    plt.savefig(out_path, bbox_inches="tight", dpi=300)
    plt.savefig(out_path.with_suffix(".svg"), bbox_inches="tight")
    plt.close()
    print(f"[Saved] {out_path}")


if __name__ == "__main__":
    main()
