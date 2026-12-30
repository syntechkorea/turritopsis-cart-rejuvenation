"""Download and preprocess independent external clinical CAR-T cohort GSE197268.

Haradhvala et al., Nature Medicine 28, 1848-1859 (2022), DOI: 10.1038/s41591-022-01959-0.
30 unique, response-evaluable primary CD19 CAR-T infusion products across BOTH
Axicabtagene ciloleucel (Axi-cel, CD28z; 11 R vs 6 NR) and Tisagenlecleucel
(Tisa-cel, 4-1BBz; 5 R vs 8 NR) in relapsed/refractory LBCL.
Excludes Axi-P-05 (partial responder PR), Axi-N-06 (no infusion sample), and
Patient29-Infusion-retreatment (second infusion).

Exact preprocessing parity with GSE151511 (`data/gse151511_processed.npz`):
  10x raw counts -> cell QC (n_genes >= 200 & pct_mt < 15%) ->
  pseudobulk sum per patient -> align to the exact 18,238-gene CellGemma vocabulary ->
  library-size normalize (target_sum = 1e4) -> log1p.
"""

from __future__ import annotations

import gzip
import io
import json
import tarfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from scipy.io import mmread
from scipy.stats import pearsonr, spearmanr

DATA_DIR = Path("data/gse197268")
RESULTS_DIR = Path("results")

SIGNATURES = {
    "Memory_FOXO1": ["TCF7", "LEF1", "CCR7", "SELL", "FOXO1", "IL7R", "BACH2", "MYB", "MAL"],
    "Exhaustion": ["PDCD1", "HAVCR2", "LAG3", "TIGIT", "TOX", "PRDM1", "NR4A3", "EGR2", "ENTPD1", "CTLA4"],
    "Cytotoxicity": ["GZMB", "PRF1", "IFNG", "TNF", "NKG7", "GNLY", "GZMA", "FASLG"],
    "TRM": ["ITGAE", "CD69", "ZNF683", "CXCR6", "ITGA1", "RGS1", "RUNX3"],
}

# Verified directly from GEO GSE197268 + Nature Medicine 41591_2022_1959_MOESM2_ESM.xlsx (STable1)
PATIENTS = [
    # Axi-cel (CD28z) — 11 Responders (R), 6 Non-Responders (NR)
    {"id": "Axi-R-01", "geo_name": "Patient1-Infusion", "gsm": "GSM5911983", "product": "Axi-cel", "response": "R"},
    {"id": "Axi-R-02", "geo_name": "Patient2-Infusion", "gsm": "GSM5911985", "product": "Axi-cel", "response": "R"},
    {"id": "Axi-R-03", "geo_name": "Patient3-Infusion", "gsm": "GSM5911986", "product": "Axi-cel", "response": "R"},
    {"id": "Axi-R-04", "geo_name": "Patient4-Infusion", "gsm": "GSM5911987", "product": "Axi-cel", "response": "R"},
    {"id": "Axi-N-07", "geo_name": "Patient7-Infusion", "gsm": "GSM5911995", "product": "Axi-cel", "response": "NR"},
    {"id": "Axi-R-08", "geo_name": "Patient8-Infusion", "gsm": "GSM5911998", "product": "Axi-cel", "response": "R"},
    {"id": "Axi-N-09", "geo_name": "Patient9-Infusion", "gsm": "GSM5912002", "product": "Axi-cel", "response": "NR"},
    {"id": "Axi-N-10", "geo_name": "Patient10-Infusion", "gsm": "GSM5912005", "product": "Axi-cel", "response": "NR"},
    {"id": "Axi-R-11", "geo_name": "Patient11-Infusion", "gsm": "GSM5912011", "product": "Axi-cel", "response": "R"},
    {"id": "Axi-R-12", "geo_name": "Patient12-Infusion", "gsm": "GSM5912014", "product": "Axi-cel", "response": "R"},
    {"id": "Axi-R-13", "geo_name": "Patient13-Infusion", "gsm": "GSM5912017", "product": "Axi-cel", "response": "R"},
    {"id": "Axi-N-14", "geo_name": "Patient14-Infusion", "gsm": "GSM5912021", "product": "Axi-cel", "response": "NR"},
    {"id": "Axi-R-15", "geo_name": "Patient15-Infusion", "gsm": "GSM5912026", "product": "Axi-cel", "response": "R"},
    {"id": "Axi-N-16", "geo_name": "Patient16-Infusion", "gsm": "GSM5912028", "product": "Axi-cel", "response": "NR"},
    {"id": "Axi-R-17", "geo_name": "Patient17-Infusion", "gsm": "GSM5912031", "product": "Axi-cel", "response": "R"},
    {"id": "Axi-N-18", "geo_name": "Patient18-Infusion", "gsm": "GSM5912037", "product": "Axi-cel", "response": "NR"},
    {"id": "Axi-R-19", "geo_name": "Patient19-Infusion", "gsm": "GSM5912041", "product": "Axi-cel", "response": "R"},
    # Tisa-cel (4-1BBz) — 5 Responders (R), 8 Non-Responders (NR)
    {"id": "Tisa-N-20", "geo_name": "Patient20-Infusion", "gsm": "GSM5912043", "product": "Tisa-cel", "response": "NR"},
    {"id": "Tisa-R-21", "geo_name": "Patient21-Infusion", "gsm": "GSM5912048", "product": "Tisa-cel", "response": "R"},
    {"id": "Tisa-R-22", "geo_name": "Patient22-Infusion", "gsm": "GSM5912053", "product": "Tisa-cel", "response": "R"},
    {"id": "Tisa-N-23", "geo_name": "Patient23-Infusion", "gsm": "GSM5912056", "product": "Tisa-cel", "response": "NR"},
    {"id": "Tisa-N-24", "geo_name": "Patient24-Infusion", "gsm": "GSM5912060", "product": "Tisa-cel", "response": "NR"},
    {"id": "Tisa-N-25", "geo_name": "Patient25-Infusion", "gsm": "GSM5912062", "product": "Tisa-cel", "response": "NR"},
    {"id": "Tisa-R-26", "geo_name": "Patient26-Infusion", "gsm": "GSM5912067", "product": "Tisa-cel", "response": "R"},
    {"id": "Tisa-N-27", "geo_name": "Patient27-Infusion", "gsm": "GSM5912071", "product": "Tisa-cel", "response": "NR"},
    {"id": "Tisa-N-28", "geo_name": "Patient28-Infusion", "gsm": "GSM5912072", "product": "Tisa-cel", "response": "NR"},
    {"id": "Tisa-N-29", "geo_name": "Patient29-Infusion", "gsm": "GSM5912076", "product": "Tisa-cel", "response": "NR"},
    {"id": "Tisa-R-30", "geo_name": "Patient30-Infusion", "gsm": "GSM5912083", "product": "Tisa-cel", "response": "R"},
    {"id": "Tisa-N-31", "geo_name": "Patient31-Infusion", "gsm": "GSM5912088", "product": "Tisa-cel", "response": "NR"},
    {"id": "Tisa-R-32", "geo_name": "Patient32-Infusion", "gsm": "GSM5912089", "product": "Tisa-cel", "response": "R"},
]


def download_sample(p: dict) -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    fname = f"{p['gsm']}_{p['geo_name']}.tar.gz"
    tar_path = DATA_DIR / fname
    if tar_path.exists() and tar_path.stat().st_size > 10_000:
        return tar_path
    url = f"https://ftp.ncbi.nlm.nih.gov/geo/samples/{p['gsm'][:-3]}nnn/{p['gsm']}/suppl/{fname}"
    tmp_path = tar_path.with_suffix(".tmp")
    urllib.request.urlretrieve(url, tmp_path)
    tmp_path.rename(tar_path)
    return tar_path


def process_tar_pseudobulk(tar_path: Path, target_genes: list[str]) -> tuple[np.ndarray, int, int]:
    """Read 10x tar.gz directly from memory, apply QC (n_genes>=200, pct_mt<15%), pseudobulk + log1p."""
    with tarfile.open(tar_path, "r:gz") as tf:
        members = tf.getmembers()
        feat_m = next(m for m in members if "features.tsv" in m.name or "genes.tsv" in m.name)
        mtx_m = next(m for m in members if "matrix.mtx" in m.name)

        feat_bytes = tf.extractfile(feat_m).read()
        if feat_m.name.endswith(".gz"):
            feat_text = gzip.decompress(feat_bytes).decode("utf-8")
        else:
            feat_text = feat_bytes.decode("utf-8")

        gene_symbols = []
        is_gex = []
        for line in feat_text.splitlines():
            parts = line.split("\t")
            sym = parts[1].strip().upper() if len(parts) > 1 else parts[0].strip().upper()
            ftype = parts[2].strip() if len(parts) > 2 else "Gene Expression"
            gene_symbols.append(sym)
            is_gex.append(ftype == "Gene Expression")

        mtx_bytes = tf.extractfile(mtx_m).read()
        if mtx_m.name.endswith(".gz"):
            mtx_bytes = gzip.decompress(mtx_bytes)
        mat = mmread(io.BytesIO(mtx_bytes)).tocsc()  # genes x cells

    gex_mask = np.array(is_gex, dtype=bool)
    if not np.all(gex_mask):
        mat = mat[gex_mask, :]
        gene_symbols = [g for g, keep in zip(gene_symbols, is_gex) if keep]

    n_raw = mat.shape[1]
    # Per-cell QC: n_genes >= 200 and pct_counts_mt < 15%
    n_genes_per_cell = np.diff(mat.indptr)
    total_counts_per_cell = np.asarray(mat.sum(axis=0)).ravel().astype(np.float64)
    mt_mask = np.array([g.startswith("MT-") for g in gene_symbols], dtype=bool)
    mt_counts_per_cell = np.asarray(mat[mt_mask, :].sum(axis=0)).ravel().astype(np.float64)
    pct_mt = np.divide(
        mt_counts_per_cell * 100.0,
        total_counts_per_cell,
        out=np.zeros_like(mt_counts_per_cell),
        where=total_counts_per_cell > 0,
    )
    keep_cells = (n_genes_per_cell >= 200) & (pct_mt < 15.0)
    n_qc = int(keep_cells.sum())
    mat_qc = mat[:, keep_cells]

    # Sum across QC-passing cells
    counts = np.asarray(mat_qc.sum(axis=1)).ravel().astype(np.float64)

    # First-occurrence mapping (matches scanpy var_names_make_unique())
    gene_map: dict[str, int] = {}
    for i, g in enumerate(gene_symbols):
        if g not in gene_map:
            gene_map[g] = i

    aligned = np.zeros(len(target_genes), dtype=np.float64)
    for j, g in enumerate(target_genes):
        idx = gene_map.get(g)
        if idx is not None:
            aligned[j] = counts[idx]

    total = aligned.sum()
    norm = (aligned / total * 1e4) if total > 0 else aligned
    log_expr = np.log1p(norm).astype(np.float32)
    return log_expr, n_raw, n_qc


def score_signatures(expr: np.ndarray, gene_to_idx: dict[str, int]) -> dict[str, float]:
    out = {}
    for name, glist in SIGNATURES.items():
        vals = [float(expr[gene_to_idx[g]]) for g in glist if g in gene_to_idx]
        out[name] = round(float(np.mean(vals)), 4) if vals else 0.0
    return out


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ref = np.load("data/gse151511_processed.npz", allow_pickle=True)
    target_genes = [str(g).upper() for g in ref["genes"]]
    delta_151511 = ref["delta_clinical"].astype(np.float32)
    gene_to_idx = {g: i for i, g in enumerate(target_genes)}
    print(f"[Gene Space] Aligned to exact GSE151511/CellGemma vocabulary: {len(target_genes)} genes")

    # Parallel download (6 workers)
    print(f"[Download] Fetching {len(PATIENTS)} GSE197268 primary infusion products...")
    tar_paths: dict[str, Path] = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(download_sample, p): p for p in PATIENTS}
        for done_i, fut in enumerate(as_completed(futs), 1):
            p = futs[fut]
            tp = fut.result()
            tar_paths[p["id"]] = tp
            print(f"  [{done_i:2d}/{len(PATIENTS)}] {p['id']:10s} ({p['product']:8s} {p['response']:2s}) -> {tp.stat().st_size/1e6:5.1f} MB")

    # Process each patient
    patient_profiles: dict[str, np.ndarray] = {}
    summary_rows = []
    buckets: dict[str, list[np.ndarray]] = {
        "all_R": [], "all_NR": [],
        "axicel_R": [], "axicel_NR": [],
        "tisacel_R": [], "tisacel_NR": [],
    }
    total_raw_cells = 0
    total_qc_cells = 0

    print("\n[Preprocess] Running 10x QC + pseudobulk normalization...")
    for p in PATIENTS:
        log_expr, n_raw, n_qc = process_tar_pseudobulk(tar_paths[p["id"]], target_genes)
        total_raw_cells += n_raw
        total_qc_cells += n_qc
        patient_profiles[p["id"]] = log_expr
        buckets[f"all_{p['response']}"].append(log_expr)
        prod_key = "axicel" if p["product"] == "Axi-cel" else "tisacel"
        buckets[f"{prod_key}_{p['response']}"].append(log_expr)

        sigs = score_signatures(log_expr, gene_to_idx)
        row = {**p, "n_cells_raw": n_raw, "n_cells_qc": n_qc, "signatures": sigs}
        summary_rows.append(row)
        print(
            f"  {p['id']:10s} ({p['product']:8s} {p['response']:2s}): {n_qc:6,d}/{n_raw:6,d} cells | "
            f"Mem={sigs['Memory_FOXO1']:.3f}, Exh={sigs['Exhaustion']:.3f}, Cyto={sigs['Cytotoxicity']:.3f}"
        )

    means = {k: np.mean(v, axis=0).astype(np.float32) for k, v in buckets.items()}
    delta_all = (means["all_R"] - means["all_NR"]).astype(np.float32)
    delta_axicel = (means["axicel_R"] - means["axicel_NR"]).astype(np.float32)
    delta_tisacel = (means["tisacel_R"] - means["tisacel_NR"]).astype(np.float32)

    # Cross-cohort signature correlation with GSE151511
    top500_151511 = np.argsort(np.abs(delta_151511))[::-1][:500]
    cross_corr = {}
    for label, dvec in [("all_30", delta_all), ("axicel_17", delta_axicel), ("tisacel_13", delta_tisacel)]:
        r_all, p_all = pearsonr(delta_151511, dvec)
        r_top, p_top = pearsonr(delta_151511[top500_151511], dvec[top500_151511])
        rho_top, prho = spearmanr(delta_151511[top500_151511], dvec[top500_151511])
        cross_corr[label] = {
            "pearson_all_genes": round(float(r_all), 4),
            "pearson_all_p": float(f"{p_all:.3e}"),
            "pearson_top500_gse151511": round(float(r_top), 4),
            "pearson_top500_p": float(f"{p_top:.3e}"),
            "spearman_top500_gse151511": round(float(rho_top), 4),
        }

    cohort_sigs = {k: score_signatures(v, gene_to_idx) for k, v in means.items()}
    print("\n=== GSE197268 Cohort Summary ===")
    print(f"  Total cells: {total_qc_cells:,} QC-passing / {total_raw_cells:,} raw across 30 patients")
    for grp in ["all", "axicel", "tisacel"]:
        r_s = cohort_sigs[f"{grp}_R"]
        nr_s = cohort_sigs[f"{grp}_NR"]
        print(
            f"  [{grp.upper():7s}] Mem: R={r_s['Memory_FOXO1']:.4f} vs NR={nr_s['Memory_FOXO1']:.4f} ({r_s['Memory_FOXO1']-nr_s['Memory_FOXO1']:+.4f}) | "
            f"Exh: R={r_s['Exhaustion']:.4f} vs NR={nr_s['Exhaustion']:.4f} ({r_s['Exhaustion']-nr_s['Exhaustion']:+.4f})"
        )
    print("\n=== Cross-Cohort Delta Alignment vs GSE151511 ===")
    print(json.dumps(cross_corr, indent=2))

    # Save compressed NPZ (small ~1.5 MB, safe for repo or local)
    np.savez_compressed(
        "data/gse197268_processed.npz",
        genes=np.array(target_genes),
        all_r_mean=means["all_R"],
        all_nr_mean=means["all_NR"],
        delta_all=delta_all,
        axicel_r_mean=means["axicel_R"],
        axicel_nr_mean=means["axicel_NR"],
        delta_axicel=delta_axicel,
        tisacel_r_mean=means["tisacel_R"],
        tisacel_nr_mean=means["tisacel_NR"],
        delta_tisacel=delta_tisacel,
        **{f"patient_{pid.replace('-', '_')}": vec for pid, vec in patient_profiles.items()},
    )
    (RESULTS_DIR / "gse197268_cohort_summary.json").write_text(
        json.dumps(
            {
                "dataset": "GSE197268 (Haradhvala et al., Nature Medicine 2022, DOI: 10.1038/s41591-022-01959-0)",
                "n_patients_total": len(PATIENTS),
                "n_axicel": {"R": 11, "NR": 6},
                "n_tisacel": {"R": 5, "NR": 8},
                "n_cells_raw_total": total_raw_cells,
                "n_cells_qc_total": total_qc_cells,
                "n_genes": len(target_genes),
                "cohort_signatures": cohort_sigs,
                "cross_cohort_correlation_vs_gse151511": cross_corr,
                "patients": summary_rows,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print("\n[Saved] data/gse197268_processed.npz & results/gse197268_cohort_summary.json")


if __name__ == "__main__":
    main()
