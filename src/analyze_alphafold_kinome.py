"""Query EMBL-EBI AlphaFold Kinome API for 12 core CAR-T memory, epigenetic, and exhaustion regulators.

Retrieves structure-based 3D kinase-substrate phosphorylation predictions from
`https://alphafold.ebi.ac.uk/api/kinase-annotations/{uniprot}` (CC BY-NC 4.0)
for:
  - Memory / FoxO axis: FOXO1, TCF7, LEF1, BACH2
  - Epigenetic axis: HDAC1, HDAC2, HDAC3, TET2
  - Exhaustion axis: PRDM1, NR4A3, EGR2, TOX

Analyzes:
  1. Validation of canonical FOXO1 nuclear-export sites (T24, S256, S319) and
     mapping of ERK/MAPK (Trametinib axis) and AKT (Idelalisib/MK-2206/Ipatasertib axis)
     phosphorylation across all 12 CAR-T substrates.
  2. Discovery of high-confidence non-AKT/non-ERK druggable kinases converging on
     FOXO1, HDAC1/3, and exhaustion regulators to nominate novel compounds for
     closed-loop CellGemma validation.
"""

from __future__ import annotations

import json
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

SUBSTRATES = [
    {"gene": "FOXO1", "uniprot": "Q12778", "axis": "Memory_FoxO"},
    {"gene": "TCF7", "uniprot": "P36402", "axis": "Memory_FoxO"},
    {"gene": "LEF1", "uniprot": "Q9UJU2", "axis": "Memory_FoxO"},
    {"gene": "BACH2", "uniprot": "Q9BYV9", "axis": "Memory_FoxO"},
    {"gene": "HDAC1", "uniprot": "Q13547", "axis": "Epigenetic"},
    {"gene": "HDAC2", "uniprot": "Q92769", "axis": "Epigenetic"},
    {"gene": "HDAC3", "uniprot": "O15379", "axis": "Epigenetic"},
    {"gene": "TET2", "uniprot": "Q6N021", "axis": "Epigenetic"},
    {"gene": "PRDM1", "uniprot": "O75626", "axis": "Exhaustion"},
    {"gene": "NR4A3", "uniprot": "Q92570", "axis": "Exhaustion"},
    {"gene": "EGR2", "uniprot": "P11161", "axis": "Exhaustion"},
    {"gene": "TOX", "uniprot": "O94900", "axis": "Exhaustion"},
]

OUT_PATH = Path("results/alphafold_kinome_analysis.json")


def fetch_kinome(uniprot: str) -> dict:
    url = f"https://alphafold.ebi.ac.uk/api/kinase-annotations/{uniprot}"
    req = urllib.request.Request(url, headers={"User-Agent": "turritopsis-cart-rejuvenation/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    raw_by_gene: dict[str, dict] = {}
    substrate_summaries = []
    kinase_global_hits: dict[str, list[dict]] = defaultdict(list)

    for item in SUBSTRATES:
        gene, acc, axis = item["gene"], item["uniprot"], item["axis"]
        try:
            payload = fetch_kinome(acc)
            sites = payload.get("results", [])
        except Exception as e:
            print(f"[WARN] {gene} ({acc}): {e}")
            sites = []
        time.sleep(0.15)

        raw_by_gene[gene] = {
            "uniprot": acc,
            "axis": axis,
            "n_sites": len(sites),
            "sites": sites,
        }

        conf_counts = defaultdict(int)
        top_site_entries = []
        kinase_max_for_gene: dict[str, tuple[float, str, str]] = {}

        for s in sites:
            res_num = s["unp_residue_number"]
            res_name = s["unp_residue_name"]
            site_label = f"{res_name}{res_num}"
            conf_cls = s.get("confidence_classification", "unknown")
            conf_val = float(s.get("site_prediction_confidence", 0.0))
            conf_counts[conf_cls] += 1

            kinases = sorted(s.get("kinases", []), key=lambda k: float(k.get("score", 0.0)), reverse=True)
            top3 = [
                {
                    "kinase": k["kinase_name"],
                    "family": k.get("kinase_family", ""),
                    "group": k.get("kinase_group", ""),
                    "score": round(float(k["score"]), 3),
                }
                for k in kinases[:5]
            ]
            top_site_entries.append({
                "site": site_label,
                "residue_num": res_num,
                "confidence": round(conf_val, 3),
                "classification": conf_cls,
                "top_kinases": top3,
            })

            for k in kinases:
                kname = k["kinase_name"]
                sc = float(k["score"])
                if sc >= 0.30:
                    kinase_global_hits[kname].append({
                        "substrate": gene,
                        "axis": axis,
                        "site": site_label,
                        "score": round(sc, 3),
                        "site_conf": conf_cls,
                        "family": k.get("kinase_family", ""),
                        "group": k.get("kinase_group", ""),
                    })
                prev = kinase_max_for_gene.get(kname)
                if prev is None or sc > prev[0]:
                    kinase_max_for_gene[kname] = (sc, site_label, k.get("kinase_family", ""))

        top_kinases_for_gene = sorted(
            [
                {"kinase": k, "max_score": round(v[0], 3), "best_site": v[1], "family": v[2]}
                for k, v in kinase_max_for_gene.items()
            ],
            key=lambda x: x["max_score"],
            reverse=True,
        )[:12]

        substrate_summaries.append({
            "gene": gene,
            "uniprot": acc,
            "axis": axis,
            "n_sites": len(sites),
            "confidence_counts": dict(conf_counts),
            "top_kinases": top_kinases_for_gene,
            "sites": sorted(top_site_entries, key=lambda x: x["residue_num"]),
        })

        top_k_str = ", ".join(f"{x['kinase']}({x['best_site']}:{x['max_score']})" for x in top_kinases_for_gene[:5])
        print(f"  {gene:6s} ({acc}) [{axis:11s}] | sites={len(sites):3d} (high={conf_counts['high']:2d}, med={conf_counts['medium']:2d}) | Top: {top_k_str}")

    # Highlight FOXO1 canonical nuclear-export sites + all high-confidence FOXO1 sites
    print("\n=== FOXO1 (Q12778) Key Phosphosites in AlphaFold Kinome ===")
    foxo1_summary = next(x for x in substrate_summaries if x["gene"] == "FOXO1")
    for st in foxo1_summary["sites"]:
        if st["residue_num"] in (24, 256, 319, 322, 325, 329, 287, 295, 298, 413, 467, 475) or st["classification"] == "high":
            tk = ", ".join(f"{k['kinase']}({k['score']})" for k in st["top_kinases"][:4])
            print(f"  FOXO1 {st['site']:5s} [{st['classification']:6s}, conf={st['confidence']:4.2f}]: {tk}")

    # Highlight HDAC1 / HDAC3 sites
    print("\n=== HDAC1 (Q13547) & HDAC3 (O15379) High/Medium Phosphosites ===")
    for gname in ("HDAC1", "HDAC3"):
        s_obj = next(x for x in substrate_summaries if x["gene"] == gname)
        for st in s_obj["sites"]:
            if st["classification"] in ("high", "medium") and st["top_kinases"] and st["top_kinases"][0]["score"] >= 0.4:
                tk = ", ".join(f"{k['kinase']}({k['score']})" for k in st["top_kinases"][:4])
                print(f"  {gname} {st['site']:5s} [{st['classification']:6s}, conf={st['confidence']:4.2f}]: {tk}")

    # Aggregate top kinases across the 12-substrate CAR-T reprogramming network
    kinase_ranking = []
    for kname, hits in kinase_global_hits.items():
        n_sub = len({h["substrate"] for h in hits})
        n_high = sum(1 for h in hits if h["score"] >= 0.5)
        foxo1_hits = [h for h in hits if h["substrate"] == "FOXO1"]
        hdac_hits = [h for h in hits if h["substrate"] in ("HDAC1", "HDAC2", "HDAC3")]
        exh_hits = [h for h in hits if h["axis"] == "Exhaustion"]
        max_sc = max(h["score"] for h in hits)
        sum_sc = sum(h["score"] for h in hits)
        kinase_ranking.append({
            "kinase": kname,
            "family": hits[0]["family"],
            "group": hits[0]["group"],
            "n_substrates": n_sub,
            "n_sites_ge_03": len(hits),
            "n_sites_ge_05": n_high,
            "max_score": round(max_sc, 3),
            "sum_score": round(sum_sc, 3),
            "foxo1_max": round(max((h["score"] for h in foxo1_hits), default=0.0), 3),
            "hdac_max": round(max((h["score"] for h in hdac_hits), default=0.0), 3),
            "exhaustion_max": round(max((h["score"] for h in exh_hits), default=0.0), 3),
            "substrates": sorted({h["substrate"] for h in hits}),
            "top_hits": sorted(hits, key=lambda h: h["score"], reverse=True)[:8],
        })

    kinase_ranking.sort(key=lambda x: (x["n_sites_ge_05"], x["sum_score"]), reverse=True)
    print("\n=== Top 20 Kinases Across 12 CAR-T Memory/Epigenetic/Exhaustion Substrates ===")
    for i, k in enumerate(kinase_ranking[:20], 1):
        print(
            f"  {i:2d}. {k['kinase']:10s} [{k['family']:8s}] | subs={k['n_substrates']:2d} | "
            f"hits>=0.5={k['n_sites_ge_05']:2d} | sum={k['sum_score']:5.2f} | "
            f"FOXO1={k['foxo1_max']:.2f} HDAC={k['hdac_max']:.2f} Exh={k['exhaustion_max']:.2f} | "
            f"{','.join(k['substrates'][:5])}"
        )

    out = {
        "source": "EMBL-EBI AlphaFold Protein Structure Database — AlphaFold Kinome API (CC BY-NC 4.0)",
        "substrates": substrate_summaries,
        "kinase_network_ranking": kinase_ranking[:60],
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[Saved] {OUT_PATH}")


if __name__ == "__main__":
    main()
