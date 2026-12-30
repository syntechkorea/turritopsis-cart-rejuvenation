<div align="center">

# Turritopsis-CAR-T Functional Reprogramming

**Multi-scale *in silico* discovery of pharmacological partial-reprogramming regimens for exhausted human CAR-T cells via AlphaFold Kinome (3D phosphorylation signaling) × CellGemma (211 single-cell virtual perturbations across two clinical CD19 CAR-T cohorts)**

**[English](README.md) · [한국어 (Korean)](README_KR.md)**

[![Preprint PDF (EN)](https://img.shields.io/badge/Preprint_PDF_(EN)-Nature_Style_(10p)-8C1D18?style=flat-square)](manuscript/Turritopsis_CART_Rejuvenation_Nature_EN.pdf)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0003--7651--2539-A6CE39?style=flat-square&logo=orcid&logoColor=white)](https://orcid.org/0009-0003-7651-2539)
[![Model](https://img.shields.io/badge/CellGemma-E4B_(MLX)_×_211_Runs-0F766E?style=flat-square)](https://huggingface.co/google/cellgemma-e4b)
[![Kinome](https://img.shields.io/badge/AlphaFold_Kinome-214_Phosphosites-1D4ED8?style=flat-square)](https://alphafold.ebi.ac.uk/)
[![Discovery](https://img.shields.io/badge/Discovery-GSE151511_(8_pts)-4F46E5?style=flat-square)](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE151511)
[![External](https://img.shields.io/badge/External-GSE197268_(30_pts,_CD28z+4--1BBz)-D97706?style=flat-square)](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE197268)

[Preprint PDF](manuscript/Turritopsis_CART_Rejuvenation_Nature_EN.pdf) · [Key Findings](#key-findings-summary) · [Pipeline](#multi-scale-closed-loop-pipeline-211-runs) · [Dose & Trade-Off](#dose-response-and-trade-off-analysis) · [Null & LOPO](#empirical-null-calibration-and-inter-patient-generalizability) · [AlphaFold Kinome](#alphafold-kinome-3d-signaling-and-closed-loop-validation) · [External GSE197268 & Benchmarks](#n5-bh-fdr-external-gse197268-validation-and-ablation-benchmarks) · [Reproducibility](#installation-and-reproducibility)

</div>

<p align="center">
  <img src="figures/graphical_abstract.jpg" alt="Turritopsis-CAR-T Graphical Abstract" width="96%" />
  <br />
  <sub><b>Graphical Overview.</b> Multi-scale closed-loop framework linking conserved RAS/PI3K–AKT, Wnt/GSK3&beta;, HDAC, and FoxO reprogramming circuitry from <i>Turritopsis dohrnii</i> (<i>Cell</i>, 2026) to human CAR-T exhaustion reversal across GSE151511 and GSE197268.</sub>
</p>

---

## Scientific Background

Durable remission following CD19-directed CAR-T therapy is frequently limited by T-cell exhaustion and attrition of stem-like memory subsets (*TCF7*, *CCR7*, *IL7R*, *FOXO1*), whereas permanent genome editing entails chromosomal safety and manufacturing barriers across *ex vivo* and *in vivo* platforms. Inspired by recent comparative biology demonstrating that chemical RAS/PI3K–AKT attenuation and HDAC inhibition (vorinostat/SAHA) activate conserved FoxO-driven life-cycle reversal in the hydrozoan *Turritopsis dohrnii* (*Cell*, 2026), this repository evaluates **reversible, small-molecule partial-reprogramming regimens** that restore FOXO1-regulated memory circuitry while preserving acute effector cytotoxicity (*GZMB*, *PRF1*, *IFNG*).

| Molecular Axis | *Turritopsis dohrnii* Reversal (*Cell*, 2026) | Human CAR-T Exhaustion & Memory (*Nature*, 2024) |
| :--- | :--- | :--- |
| **Upstream Signaling (`RAS / PI3K–AKT`)** | Pharmacological attenuation triggers dedifferentiation | Chronic AKT hyperactivation phosphorylates FOXO1 (T24/S256/S319) for nuclear export |
| **Memory Master Switch (`FoxO` / `FOXO1`)** | Conserved FoxO transcriptional activation | Master regulator of human CAR-T memory maintenance (*TCF7*, *CCR7*, *IL7R*) |
| **Wnt & Epigenetic Locks (`GSK3β`, `HDAC1–3`, `CK2`)** | Genomic expansion of Wnt signaling + SAHA chromatin opening | GSK3β locks FOXO1 S325 export; CK2α activates HDAC1/2/3 & TOX phosphorylation |

> **Companion Repository**: Permanent CRISPR-KO and cytokine-engineering virtual benchmarks are archived at [`syntechkorea/cart-vs-cellgemma`](https://github.com/syntechkorea/cart-vs-cellgemma).

---

## Key Findings Summary

> **Total Validation Scale**: **211 local CellGemma perturbations** across **two independent clinical CD19 CAR-T scRNA-seq cohorts totaling 38 patients and 131,590 quality-controlled cells** — Discovery `GSE151511` (Deng et al., *Nat. Med.* 2020; 8 axi-cel patients, 32,460 cells) + Independent External `GSE197268` (Haradhvala et al., *Nat. Med.* 2022; 30 primary infusion products, 99,130 QC cells across 17 CD28z axi-cel and 13 4-1BBz tisa-cel patients) — integrated with EMBL-EBI **AlphaFold Kinome 3D phosphorylation mapping (12 CAR-T regulators, 214 phosphosites)**.

| Validation Layer | Lead Regimen / Finding | Quantitative Result | Interpretation |
| :--- | :--- | :--- | :--- |
| **11-Regimen `n = 5` BH-FDR (`GSE151511`)** | **`Seq: Idelalisib → CHIR-99021`** (PI3Kδ → GSK3β) | `cos = +0.1264 ± 0.0415` (`MW P = 0.0077`, `q = 0.085`, `d = 1.53`); residual 10k perm `P = 0.0010` | **#1 clinical reversal cosine** across all 11 `n = 5` regimens; all 4 monotherapies failed (`q ≥ 0.765`) |
| **Priming Order Dependence (`n = 5`)** | `Seq: Idelalisib → Vorinostat` vs Reverse `Vori → Idel` | Stage 1 **`+38.8 ± 15.7`** (`P = 0.0024`, strict **`q = 0.026`**) vs reverse `+11.2 ± 15.6` (**`d = 1.76, Welch P = 0.0119`**) | Upstream PI3Kδ priming before HDAC inhibition is quantitatively required |
| **External Cohort `GSE197268` (`n = 5`)** | **`Seq: Idelalisib → CHIR-99021`** vs `Aspirin` (`n = 5`) | **Axi-cel CD28z**: **`+0.1904 ± 0.0594`** vs `+0.0329 ± 0.0318` (**`d = 3.31, Welch P = 0.0009`**, residual `P_perm = 0.0001`) · **Tisa-cel 4-1BBz**: **`+0.1044 ± 0.0809`** (5/5 positive, `d = 0.91`, residual `P_perm = 0.0015`) | Non-overlapping 5/5 separation on external CD28z; consistent positive directional reversal across 4-1BBz |
| **Leak-Free Ablation Benchmark** | Composite (`Cos + S1 + ΔMem`) vs Tahoe Mean-Shift | Regimen-level **`AUROC = 0.810`** (`P = 0.0176`); individual runs **`0.772`** (`P@3 = 1.00, P = 0.0010`); within-candidate **`0.964`** vs baseline `0.500` | Monotonic multi-modal gain; 99.5% of lead cosine comes from true drug-specific residuals |
| **AlphaFold Kinome 3D Hub** | `FOXO1 (T24/S256/S319/S325)` & `CSNK2A1 (CK2α)` | `AKT1/2/3 (0.49–0.65)`, `GSK3B S325 (0.51)`, `CK2α → HDAC1/2/3 (0.68–0.73)` & `TOX S220 (0.49)` | Mechanistically links sequential PI3Kδ → GSK3β and PI3Kδ → CK2 (`P = 0.0301`) synergy |
| **Negative Controls & Safeguards** | `Co-Prompt: Idel + Ent` (`n = 5`) & Mixed `All-30` | `Idel + Ent`: `+0.1287 (n=1) → +0.0329 (n=5, P = 0.815)` · Pooled CD28z+4-1BBz `P = 0.763` | Demonstrates necessity of `n ≥ 5` replication and CAR-construct stratification |

---

## Multi-Scale Closed-Loop Pipeline (211 Runs)

```mermaid
flowchart LR
    A["Discovery Cohort GSE151511<br/>(Axi-cel, 8 pts · 32,460 cells)"] --> B["Initial Screen, 20-Drug Null<br/>& Individual PD LOPO (82 runs)"]
    A --> C["AlphaFold Kinome 3D<br/>12 CAR-T Regulators<br/>214 Ser/Thr Phosphosites"]
    C --> D["Closed-Loop Kinase Screen<br/>CK2 · GSK3β · CK1ε · SGK1<br/>(18 runs, Fig. 7)"]
    B --> E["Multi-Replicate BH-FDR &<br/>External Validation (111 runs)<br/>n=5 · 10k Perm · AUROC"]
    D --> E
    F["External Cohort GSE197268<br/>(30 pts · 99,130 QC cells<br/>17 Axi-cel + 13 Tisa-cel)"] --> E
    E --> G["Top Cross-Cohort Candidate<br/>Seq: Idelalisib → CHIR-99021<br/>+ Phase 2 Wet-Lab Protocol"]
```

---

## Dose-Response and Trade-Off Analysis

> Script: [`src/run_drug_screen.py`](src/run_drug_screen.py) · Data: [`results/turritopsis_drug_screen.json`](results/turritopsis_drug_screen.json)

<p align="center">
  <img src="figures/fig1_dose_response_curves.png" alt="Non-monotonic dose-response curves" width="94%" />
  <br />
  <sub><b>Fig. 1 | Non-monotonic dose-response windows (0.1 / 1.0 / 5.0 µM).</b> Vorinostat peaks at 1.0 µM (ΔMemory = +0.0244) and collapses at 5.0 µM (ΔMemory = −0.0224, ΔExhaustion = +0.0457).</sub>
</p>

<p align="center">
  <img src="figures/fig2_pareto_tradeoff.png" alt="Memory vs Cytotoxicity Pareto map" width="94%" />
  <br />
  <sub><b>Fig. 2 | Memory restoration versus effector cytotoxicity preservation across 18 initial perturbations.</b></sub>
</p>

<p align="center">
  <img src="figures/fig3_dual_drug_synergy.png" alt="Dual-drug synergy" width="94%" />
  <br />
  <sub><b>Fig. 3 | Dual-axis signaling and low-dose HDACi synergy.</b></sub>
</p>

<p align="center">
  <img src="figures/fig4_stage1_and_clinical_alignment.png" alt="Stage 1 vs Stage 2 alignment" width="94%" />
  <br />
  <sub><b>Fig. 4 | Concordance between continuous Stage 2 cosine and decoder-independent Stage 1 net alignment.</b></sub>
</p>

---

## Empirical Null Calibration and Inter-Patient Generalizability

> Scripts: [`src/run_replicates.py`](src/run_replicates.py) · [`src/run_biorxiv_validation.py`](src/run_biorxiv_validation.py)

<p align="center">
  <img src="figures/fig5_replicate_validation.png" alt="Replicate reproducibility" width="94%" />
  <br />
  <sub><b>Fig. 5 | Stochastic replicate reproducibility (n = 5, mean ± SD) on GSE151511.</b></sub>
</p>

<p align="center">
  <img src="figures/fig6_biorxiv_validation.png" alt="20-drug null, LOPO, and sequential inference" width="96%" />
  <br />
  <sub><b>Fig. 6 | 20-drug FDA negative-control null (a), individual PD patient LOPO generalizability across ac03/ac04/ac11/ac22 (b), and in-distribution sequential two-step inference (c).</b></sub>
</p>

---

## AlphaFold Kinome 3D Signaling and Closed-Loop Validation

> Scripts: [`src/analyze_alphafold_kinome.py`](src/analyze_alphafold_kinome.py) · [`src/run_kinome_closed_loop.py`](src/run_kinome_closed_loop.py)

<p align="center">
  <img src="figures/fig7_alphafold_kinome_multiscale.png" alt="AlphaFold Kinome 3D signaling and closed-loop validation" width="96%" />
  <br />
  <sub><b>Fig. 7 | EMBL-EBI AlphaFold Kinome 3D phosphorylation matrix across 11 annotated CAR-T regulators (a), FOXO1 export-site confidence map (b), and closed-loop CellGemma validation (c).</b></sub>
</p>

---

## n=5 BH-FDR, External GSE197268 Validation, and Ablation Benchmarks

> Scripts: [`src/prepare_gse197268.py`](src/prepare_gse197268.py) · [`src/run_scie_validation.py`](src/run_scie_validation.py) · [`src/run_gse197268_replicates.py`](src/run_gse197268_replicates.py) · [`src/run_scie_benchmark.py`](src/run_scie_benchmark.py)

<p align="center">
  <img src="figures/fig8_scie_cross_cohort_and_benchmark.png" alt="n=5 BH-FDR, GSE197268 external validation, and ablation ROC" width="96%" />
  <br />
  <sub><b>Fig. 8 | Unified n = 5 BH-FDR replicate validation (a), product-stratified external GSE197268 validation with n = 5 replicates on axi-cel CD28z and tisa-cel 4-1BBz (b), and leak-free ablation ROC benchmark with residual-only 10,000-permutation testing (c).</b></sub>
</p>

| Regimen (`GSE151511`, `n = 5`) | GSE151511 Cos (`P` / BH `q`) | GSE151511 Stage 1 (`P` / BH `q`) | Residual 10k `P_perm` | External GSE197268 Axi-cel (CD28z) | External GSE197268 Tisa-cel (4-1BBz) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`Seq: Idelalisib → CHIR-99021`** | **`+0.1264`** (`0.008` / `0.085`) | `+23.0` (`0.063` / `0.231`) | **`0.0010`** (`z = +3.27`) | **`+0.1904 ± 0.0594`** (`n = 5`, **`P = 0.0009`**) | **`+0.1044 ± 0.0809`** (`n = 5`, **`P_perm = 0.0015`**) |
| **`Co-Prompt: Idelalisib + Vorinostat`** | **`+0.1048`** (`0.018` / `0.097`) | **`+21.0`** (`0.045` / `0.231`) | **`0.0078`** (`z = +2.60`) | **`+0.1266`** (`P = 0.0030`) | `−0.0484` (`S1 = −13`) |
| **`Seq: Idelalisib → Silmitasertib`** | **`+0.1016`** (`0.030` / `0.110`) | `+12.2` (`0.188` / `0.518`) | **`0.0117`** (`z = +2.40`) | `+0.0856` (`S1 = +27`) | `−0.0232` (`S1 = +53`) |
| **`Seq: Idelalisib → Vorinostat`*** | `+0.0854` (`0.096` / `0.211`) | **`+38.8`** (`0.002` / **`0.026`**) | `0.0269` (`z = +1.98`) | `+0.0803` (All-30) | — |
| `Seq: Vorinostat → Idelalisib` (Rev) | `+0.0895` (`0.074` / `0.204`) | `+11.2` (`0.282` / `0.620`) | `0.0203` (`z = +2.10`) | `+0.0394` (All-30) | — |
| `Seq: Idelalisib → Entinostat` | `+0.0690` (`0.282` / `0.517`) | `+3.8` (`0.683` / `0.835`) | `0.0586` (`z = +1.57`) | **`+0.1740`** (`P = 0.0005`, `S1 = +74`) | `+0.0670` (`S1 = +89`) |
| `Co-Prompt: Idelalisib + Entinostat` | `+0.0329` (`0.815` / `0.988`) | `+1.6` (`0.671` / `0.835`) | — | `+0.0587` (`S1 = +5`) | **`+0.1643`** (`P = 0.0006`) |
| 4 Monotherapies (`Idel`, `Umbr`, `SAHA 5µM`, `Silm`) | `+0.0037 to +0.0610` (`ns`, `q ≥ 0.765`) | `−15.8 to +5.4` (`ns`) | — | `Aspirin (n=5)`: `+0.0329 ± 0.0318` | `Aspirin (n=5)`: `+0.0392 ± 0.0611` |

---

## Repository Structure

```text
├── manuscript/
│   ├── Turritopsis_CART_Rejuvenation_Nature_EN.pdf  # Nature-style Preprint PDF (10p, vector SVGs)
│   └── build_manuscripts.py                         # Reproducible HTML/SVG -> PDF builder
├── src/
│   ├── cellgemma_drug_engine.py       # RDKit SMILES + MLX Stage 1 + Tahoe ExpressionDecoder engine
│   ├── prepare_gse197268.py           # External cohort GSE197268 (30 pts, 99,130 QC cells) preprocessing
│   ├── run_drug_screen.py             # Initial 18-condition dose & combo screen
│   ├── run_replicates.py              # Initial n = 5 replicate validation (3 pivotal conditions)
│   ├── run_biorxiv_validation.py      # 20-drug FDA null, 4-patient LOPO, sequential 2-step screen
│   ├── analyze_alphafold_kinome.py    # EMBL-EBI AlphaFold Kinome 12-substrate 3D phosphosite analysis
│   ├── run_kinome_closed_loop.py      # Closed-loop CellGemma validation of Kinome-nominated inhibitors
│   ├── run_scie_validation.py         # 11-regimen n = 5 BH-FDR & GSE197268 cross-cohort validation
│   ├── run_gse197268_replicates.py    # Dedicated n = 5 external validation on axi-cel & tisa-cel
│   ├── run_scie_benchmark.py          # Leak-free AUROC/AUPRC ablations & 10,000-iteration permutations
│   └── generate_fig*.py               # Publication-grade 300 DPI PNG + vector SVG figure scripts (Fig. 1–8)
├── figures/                           # Graphical Abstract + Figures 1–8 (PNG & Vector SVG)
├── results/                           # All 211 CellGemma, AlphaFold Kinome, and benchmark JSON/NPZ logs
├── data/
│   ├── gse151511_processed.npz        # Discovery cohort (8 pts, 32,460 cells, 18,238 genes)
│   └── gse197268_processed.npz        # External cohort (30 pts, 99,130 QC cells, 18,238 genes)
├── README.md                          # English documentation (this file)
└── README_KR.md                       # Korean documentation (한국어 설명서)
```

---

## Installation and Reproducibility

> Tested on Apple Silicon (M6, 24 GB unified memory, macOS, `uv`).

```bash
git clone https://github.com/syntechkorea/turritopsis-cart-rejuvenation.git
cd turritopsis-cart-rejuvenation
uv sync

# 1) Discovery cohort screen, empirical null, LOPO & AlphaFold Kinome closed-loop (100 runs)
uv run python src/run_drug_screen.py
uv run python src/run_replicates.py
uv run python src/run_biorxiv_validation.py
uv run python src/analyze_alphafold_kinome.py
uv run python src/run_kinome_closed_loop.py

# 2) External GSE197268 cohort preprocessing, n = 5 BH-FDR & external replicates (111 runs) + benchmarks
uv run python src/prepare_gse197268.py
uv run python src/run_scie_validation.py
uv run python src/run_gse197268_replicates.py
uv run python src/run_scie_benchmark.py

# 3) Regenerate all vector figures (Fig. 1–8) and Preprint PDF
uv run python src/generate_figures.py
uv run python src/generate_fig5.py
uv run python src/generate_fig6.py
uv run python src/generate_fig7.py
uv run python src/generate_fig8.py
uv run python manuscript/build_manuscripts.py
```

---

## Key References & Author

- **Life-Cycle Reversal**: Grigorenko, A. P., Gusev, F. E., Rogaev, E. I. et al. *Cell* (2026). doi:`10.1016/j.cell.2026.10.048`
- **CellGemma**: Wang, E., Mahmoudieh, P., June, C. H., Baker, D. J., Azizi, S. et al. *bioRxiv* (2026). doi:`10.64898/2026.12.02.770332`
- **AlphaFold Kinome**: Basu, S., Zielinski, M., Nurse, P., Kohli, P. et al. *bioRxiv* (2026). doi:`10.64898/2026.12.10.772706`
- **CAR-T FOXO1 Memory Axis**: Doan, A. E. et al. *Nature* **629**, 211–218 (2024); Chan, J. D. et al. *Nature* **629**, 201–210 (2024).
- **Discovery Cohort (`GSE151511`)**: Deng, Q. et al. *Nature Medicine* **26**, 1878–1887 (2020). doi:`10.1038/s41591-020-1061-7`
- **External Validation Cohort (`GSE197268`)**: Haradhvala, N. J. et al. *Nature Medicine* **28**, 1848–1859 (2022). doi:`10.1038/s41591-022-01959-0`
- **Author**: **Taewoo Koo** ([@syntechkorea](https://github.com/syntechkorea) · ORCID [`0009-0003-7651-2539`](https://orcid.org/0009-0003-7651-2539)) — Independent Researcher, Busan, Republic of Korea
