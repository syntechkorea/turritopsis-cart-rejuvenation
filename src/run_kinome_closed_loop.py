"""Closed-Loop AlphaFold Kinome -> CellGemma Validation Screen.

Tests four druggable kinase inhibitors nominated directly by EMBL-EBI AlphaFold Kinome
structural phosphorylation predictions across the 12-substrate CAR-T network:
  1. Silmitasertib (CX-4945, CK2i): #1 hub kinase CSNK2A1/2/3 phosphorylating HDAC1 S421/S423
     (0.73/0.71), HDAC2 S422 (0.73), HDAC3 S424 (0.68), TOX S220 (0.49), LEF1 S42 (0.50), FOXO1.
  2. CHIR-99021 (GSK3Bi): phosphorylates FOXO1 S325 (0.51, very high conf 3.14) nuclear-export
     cluster and activates the conserved Wnt/TCF7 stemness axis.
  3. Umbralisib (dual PI3Kd + CK1e inhibitor): single-agent dual-axis inhibitor hitting both
     PI3Kd-AKT (FOXO1 T24/S256/S319) and CK1 (HDAC3 S424 0.60, TCF7 S37 0.45, FOXO1 S325 0.40).
  4. GSK-650394 (SGK1i): #2 bypass kinase behind AKT across all three FOXO1 export sites
     (T24 0.47, S256 0.36, S319 0.41).

Also tests sequential 2-step & co-prompt combinations with Idelalisib, and runs n=5 replicates
for the top single-agent Kinome candidates (Umbralisib & Silmitasertib) against the empirical
20-drug negative-control null distribution.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu

from cellgemma_drug_engine import CellGemmaDrugEngine, canonicalize_smiles
from run_biorxiv_validation import compute_extended_metrics
from run_drug_screen import DRUG_LIBRARY

RESULTS_DIR = Path("results")
OUT_JSON = RESULTS_DIR / "kinome_closed_loop.json"
OUT_NPZ = RESULTS_DIR / "kinome_closed_loop_lfcs.npz"

KINOME_DRUGS = {
    "Silmitasertib": {
        "smiles": "O=C(O)c1ccc2c(c1)nc(Nc1cccc(Cl)c1)c1ccncc12",
        "target": "CK2 (CSNK2A1/2)",
        "af_rationale": "#1 Kinome hub: HDAC1 S421(0.73)/S423(0.71), HDAC2 S422(0.73), HDAC3 S424(0.68), TOX S220(0.49)",
    },
    "CHIR-99021": {
        "smiles": "Cc1cnc(-c2cnc(NCCNc3ccc(C#N)cn3)nc2-c2ccc(Cl)cc2Cl)[nH]1",
        "target": "GSK3B",
        "af_rationale": "FOXO1 S325(0.51, very high conf 3.14) nuclear export cluster + Wnt/TCF7 axis",
    },
    "Umbralisib": {
        "smiles": "CC(C)Oc1ccc(-c2nn([C@@H](C)c3oc4ccc(F)cc4c(=O)c3-c3cccc(F)c3)c3ncnc(N)c23)cc1F",
        "target": "Dual PI3Kd + CK1e (CSNK1E)",
        "af_rationale": "Single molecule hitting AKT-FOXO1(T24/S256/S319) + CK1-HDAC3(S424:0.60)/TCF7(S37:0.45)",
    },
    "GSK-650394": {
        "smiles": "O=C(O)c1ccc(-c2c[nH]c3ncc(-c4ccccc4)cc23)cc1C1CCCC1",
        "target": "SGK1",
        "af_rationale": "#2 kinase behind AKT on all 3 FOXO1 export sites (T24:0.47, S256:0.36, S319:0.41)",
    },
}


def main() -> None:
    t0 = time.time()
    for name, info in KINOME_DRUGS.items():
        canonicalize_smiles(info["smiles"])

    data = np.load("data/gse151511_processed.npz", allow_pickle=True)
    genes = [str(g) for g in data["genes"]]
    pd_mean = data["pd_mean"].astype(np.float32)
    delta_clinical = data["delta_clinical"].astype(np.float32)
    top_deg_idx = np.argsort(np.abs(delta_clinical))[::-1][:500]
    top_deg_mask = np.zeros(len(genes), dtype=bool)
    top_deg_mask[top_deg_idx] = True

    val = json.loads(Path("results/biorxiv_validation.json").read_text(encoding="utf-8"))
    neg_cos = [r["clinical_reversal_cosine"] for r in val["module_a_negative_controls"]]
    neg_s1 = [r["stage1_net_reversal"] for r in val["module_a_negative_controls"]]

    engine = CellGemmaDrugEngine()
    engine.load_llm()
    engine.load_decoder("tahoe")

    single_results = []
    combo_results = []
    lfc_store: dict[str, np.ndarray] = {}

    print("=" * 70)
    print("PART 1: Single-Agent AlphaFold-Kinome-Nominated Inhibitors (1.0 uM)")
    print("=" * 70)
    for dname, info in KINOME_DRUGS.items():
        p = engine.format_drug(dname, info["smiles"], 1.0)
        res = engine.predict(dname, p, genes, pd_mean, dataset="tahoe", temperature=0.7, max_tokens=1024)
        m = compute_extended_metrics(res.predicted_lfc, res.up_genes, res.down_genes, genes, delta_clinical, top_deg_mask)
        rec = {
            "drug": dname,
            "target": info["target"],
            "af_rationale": info["af_rationale"],
            "concentration_um": 1.0,
            "elapsed_sec": round(res.elapsed_sec, 2),
            "top_up_8": res.up_genes[:8],
            "top_down_8": res.down_genes[:8],
            **m,
        }
        single_results.append(rec)
        lfc_store[f"kinome_single_{dname.replace('-', '_')}"] = res.predicted_lfc
        print(
            f"  {dname:15s} ({info['target']:26s}) | {res.elapsed_sec:4.1f}s | "
            f"cos={m['clinical_reversal_cosine']:+.4f} | S1={m['stage1_net_reversal']:+4d} | "
            f"Mem={m['delta_memory']:+.4f} | Exh={m['delta_exhaustion']:+.4f} | Cyto={m['delta_cytotoxicity']:+.4f}"
        )

    print("\n" + "=" * 70)
    print("PART 2: Closed-Loop Combinations (Sequential & Co-Prompt with Idelalisib)")
    print("=" * 70)
    idel_smi = DRUG_LIBRARY["Idelalisib"]["smiles"]
    for partner in ["Silmitasertib", "CHIR-99021"]:
        p_smi = KINOME_DRUGS[partner]["smiles"]
        # Sequential: Idelalisib (1 uM) -> Partner (1 uM)
        res1 = engine.predict("Idelalisib", engine.format_drug("Idelalisib", idel_smi, 1.0), genes, pd_mean, dataset="tahoe", temperature=0.7, max_tokens=1024)
        res2 = engine.predict(partner, engine.format_drug(partner, p_smi, 1.0), genes, res1.predicted_expr, dataset="tahoe", temperature=0.7, max_tokens=1024)
        cum_lfc = res2.predicted_expr - pd_mean
        up_u = list(dict.fromkeys(res2.up_genes + [g for g in res1.up_genes if g not in set(res2.down_genes)]))
        dn_u = list(dict.fromkeys(res2.down_genes + [g for g in res1.down_genes if g not in set(res2.up_genes)]))
        m_seq = compute_extended_metrics(cum_lfc, up_u, dn_u, genes, delta_clinical, top_deg_mask)
        combo_results.append({
            "label": f"Seq: Idelalisib -> {partner}",
            "mode": "sequential_2step",
            "elapsed_sec": round(res1.elapsed_sec + res2.elapsed_sec, 2),
            "top_up_8": up_u[:8],
            "top_down_8": dn_u[:8],
            **m_seq,
        })
        lfc_store[f"kinome_seq_Idel_{partner.replace('-', '_')}"] = cum_lfc
        print(
            f"  Seq: Idelalisib -> {partner:13s} | cos={m_seq['clinical_reversal_cosine']:+.4f} | "
            f"S1={m_seq['stage1_net_reversal']:+4d} | Mem={m_seq['delta_memory']:+.4f} | Exh={m_seq['delta_exhaustion']:+.4f}"
        )

        # Co-prompt: Idelalisib (1 uM) + Partner (1 uM)
        p_co = engine.format_drug_combo([("Idelalisib", idel_smi, 1.0), (partner, p_smi, 1.0)])
        res_co = engine.predict(f"Idelalisib + {partner}", p_co, genes, pd_mean, dataset="tahoe", temperature=0.7, max_tokens=1024)
        m_co = compute_extended_metrics(res_co.predicted_lfc, res_co.up_genes, res_co.down_genes, genes, delta_clinical, top_deg_mask)
        combo_results.append({
            "label": f"Co-Prompt: Idelalisib + {partner}",
            "mode": "co_prompt",
            "elapsed_sec": round(res_co.elapsed_sec, 2),
            "top_up_8": res_co.up_genes[:8],
            "top_down_8": res_co.down_genes[:8],
            **m_co,
        })
        lfc_store[f"kinome_co_Idel_{partner.replace('-', '_')}"] = res_co.predicted_lfc
        print(
            f"  Co:  Idelalisib +  {partner:13s} | cos={m_co['clinical_reversal_cosine']:+.4f} | "
            f"S1={m_co['stage1_net_reversal']:+4d} | Mem={m_co['delta_memory']:+.4f} | Exh={m_co['delta_exhaustion']:+.4f}"
        )

    print("\n" + "=" * 70)
    print("PART 3: n=5 Replicate Statistical Check vs 20-Drug Null (Umbralisib & Silmitasertib)")
    print("=" * 70)
    rep_summary = {}
    for dname in ["Umbralisib", "Silmitasertib"]:
        first_run = next(r for r in single_results if r["drug"] == dname)
        runs = [first_run]
        p = engine.format_drug(dname, KINOME_DRUGS[dname]["smiles"], 1.0)
        for rep_i in range(2, 6):
            res = engine.predict(f"{dname}_rep{rep_i}", p, genes, pd_mean, dataset="tahoe", temperature=0.7, max_tokens=1024)
            m = compute_extended_metrics(res.predicted_lfc, res.up_genes, res.down_genes, genes, delta_clinical, top_deg_mask)
            runs.append({
                "rep": rep_i,
                "elapsed_sec": round(res.elapsed_sec, 2),
                "top_up_5": res.up_genes[:5],
                "top_down_5": res.down_genes[:5],
                **m,
            })
        cos_vals = [r["clinical_reversal_cosine"] for r in runs]
        s1_vals = [r["stage1_net_reversal"] for r in runs]
        mem_vals = [r["delta_memory"] for r in runs]
        exh_vals = [r["delta_exhaustion"] for r in runs]
        _, p_cos = mannwhitneyu(cos_vals, neg_cos, alternative="greater")
        _, p_s1 = mannwhitneyu(s1_vals, neg_s1, alternative="greater")
        rep_summary[dname] = {
            "n": 5,
            "cos_mean": round(float(np.mean(cos_vals)), 4),
            "cos_sd": round(float(np.std(cos_vals, ddof=1)), 4),
            "s1_mean": round(float(np.mean(s1_vals)), 2),
            "s1_sd": round(float(np.std(s1_vals, ddof=1)), 2),
            "mem_mean": round(float(np.mean(mem_vals)), 4),
            "exh_mean": round(float(np.mean(exh_vals)), 4),
            "mannwhitney_vs_null_cos_p": round(float(p_cos), 5),
            "mannwhitney_vs_null_s1_p": round(float(p_s1), 5),
            "runs": runs,
        }
        print(
            f"  {dname:15s} (n=5) | cos={rep_summary[dname]['cos_mean']:+.4f}+/-{rep_summary[dname]['cos_sd']:.4f} "
            f"(MW p={p_cos:.4f}) | S1={rep_summary[dname]['s1_mean']:+.1f}+/-{rep_summary[dname]['s1_sd']:.1f} (MW p={p_s1:.4f})"
        )

    out = {
        "runtime_min": round((time.time() - t0) / 60.0, 2),
        "single_agents": single_results,
        "combinations": combo_results,
        "replicates_n5": rep_summary,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    np.savez_compressed(OUT_NPZ, genes=np.array(genes), **lfc_store)
    print(f"\n[Saved] {OUT_JSON} in {out['runtime_min']} min")


if __name__ == "__main__":
    main()
