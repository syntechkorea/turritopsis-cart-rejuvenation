<div align="center">

# Turritopsis-CAR-T Functional Reprogramming

**[English](README.md) · [한국어 (Korean)](README_KR.md)**

**홍해파리(*Turritopsis dohrnii*, *Cell* 2026)의 역발달 기전을 바탕으로, AlphaFold Kinome(3D 인산화 신호) × CellGemma(단일세포 전사체, 총 211회 추론) 폐루프 파이프라인으로 탈진 인간 CAR-T의 약물 기반 부분 재프로그래밍 전략을 탐색·검증**

[![Preprint PDF (EN)](https://img.shields.io/badge/Preprint_PDF_(EN)-Nature_Style_(10p)-8C1D18?style=flat-square)](manuscript/Turritopsis_CART_Rejuvenation_Nature_EN.pdf)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0003--7651--2539-A6CE39?style=flat-square&logo=orcid&logoColor=white)](https://orcid.org/0009-0003-7651-2539)
[![Model](https://img.shields.io/badge/CellGemma-E4B_(MLX)_×_211_Runs-0F766E?style=flat-square)](https://huggingface.co/google/cellgemma-e4b)
[![Kinome](https://img.shields.io/badge/AlphaFold_Kinome-214_Phosphosites-1D4ED8?style=flat-square)](https://alphafold.ebi.ac.uk/)
[![Cohort 1](https://img.shields.io/badge/Discovery-GSE151511_(8_pts)-4F46E5?style=flat-square)](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE151511)
[![Cohort 2](https://img.shields.io/badge/External-GSE197268_(30_pts,_CD28z+4--1BBz)-D97706?style=flat-square)](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE197268)

[Preprint PDF](manuscript/Turritopsis_CART_Rejuvenation_Nature_EN.pdf) · [연구 배경](#연구-배경-홍해파리-역발달에서-car-t-재프로그래밍으로) · [핵심 결과](#핵심-결과-요약) · [파이프라인](#파이프라인-개요-multi-scale-closed-loop-총-211회-추론) · [초기 스크린](#농도-반응-및-trade-off-분석) · [귀무분포·LOPO](#통계적-귀무분포-개별-환자-일반화-및-순차-투여-검증) · [AlphaFold Kinome](#alphafold-kinome-3d-인산화-지도-및-폐루프-검증) · [외부 코호트·FDR·AUROC](#n5-fdr-검정-외부-코호트-gse197268-교차-검증-및-소거-벤치마크) · [실행 방법](#환경-설정-및-재현)

</div>

<p align="center">
  <img src="figures/graphical_abstract.jpg" alt="Turritopsis-CAR-T Graphical Abstract" width="96%" />
  <br />
  <sub><b>Graphical Abstract.</b> 홍해파리(<i>Cell</i>, 2026)의 RAS/PI3K–AKT 억제 · FOXO1 활성화 · SAHA 후성유전 조절 경로를 임상 비반응 CAR-T 단일세포 전사체(GSE151511 &amp; GSE197268)와 AlphaFold Kinome × CellGemma 폐루프 파이프라인에 적용한 전체 구조입니다.</sub>
</p>

---

## 연구 배경: 홍해파리 역발달에서 CAR-T 재프로그래밍으로

2026년 12월 *Cell*에 실린 시리우스 과기대(Evgeny Rogaev 연구팀)의 논문은 홍해파리(*Turritopsis dohrnii*)가 성체에서 어린 단계로 되돌아가는 핵심 원인을 밝혔습니다. DNA를 건드리지 않고도 RAS / PI3K–AKT 경로 억제와 후성유전 조절제(`SAHA`) 투여만으로 진화적으로 보존된 FoxO 신호가 깨어나며 세포 상태가 재구성된다는 결과였습니다.

인간 CAR-T 세포에서도 같은 분자 회로가 작동합니다.

| 분자 축 | 홍해파리 역발달 (*Cell*, 2026) | 인간 CAR-T 탈진 및 기억 (*Nature*, 2024) |
| :--- | :--- | :--- |
| **성장·자극 신호 (`RAS / PI3K–AKT`)** | 경로를 억제하면 성체에서 어린 단계로 역발달 | 만성 자극으로 AKT가 과활성화되면 `FOXO1`이 핵 밖으로 밀려나 탈진으로 진행 |
| **기억 스위치 (`FoxO` / `FOXO1`)** | 역발달 과정에서 보존된 `FoxO` 프로그램 활성화 | 인간 CAR-T 기억 표현형(`TCF7`, `IL7R`)을 지배하는 핵심 전사인자 |
| **Wnt / 후성유전 축 (`GSK3β` · `HDAC`)** | 유전체 수준에서 Wnt 계열 확장 및 `SAHA`로 크로마틴 개방 | `FOXO1 S325` 인산화 잠금(GSK3β) 및 Class I HDAC에 의한 탈진 크로마틴 고정 |

> **핵심 질문**: 영구적인 CRISPR 유전자 편집은 안전성과 규제 부담이 큽니다. 대신 저분자 약물로 탈진 T세포의 표현형만 가역적으로 되돌릴 수 있다면 *ex vivo* 및 *in vivo* CAR-T의 제조·임상 장벽을 크게 낮출 수 있습니다. 본 프로젝트는 **항암 살상력(`GZMB`, `PRF1`, `IFNG`)은 유지하면서 `FOXO1` 중심 기억 프로그램만 끌어올리는 약물·농도·투여 순서**를 **AlphaFold Kinome 3D 인산화 지도 × CellGemma 211회 추론 × 2개 독립 임상 코호트(38명, 131,590세포)**로 검증했습니다.

> **연계 저장소**: 영구 유전자 편집(CRISPR KO)과 사이토카인 공학 기반 접근은 [`cart-vs-cellgemma`](https://github.com/syntechkorea/cart-vs-cellgemma)에서 다룹니다.

---

## 핵심 결과 요약

> **전체 검증 규모**: **2개 독립 임상 CD19 CAR-T 코호트(총 38명, QC 통과 131,590세포)** — 탐색 코호트 `GSE151511` (Deng et al., *Nat. Med.* 2020, 8명, 32,460세포) + 외부 검증 코호트 `GSE197268` (Haradhvala et al., *Nat. Med.* 2022, 30명, 99,130세포; CD28z Axi-cel 17명 + 4-1BBz Tisa-cel 13명) 대상 **총 211회 로컬 CellGemma 가상 섭동** + EMBL-EBI **AlphaFold Kinome 3D 인산화 분석(12종 조절 단백질, 214개 부위)**

| 검증 계층 | 대표 조건 / 발견 | 핵심 정량 수치 | 해석 |
| :--- | :--- | :--- | :--- |
| **`n = 5` BH-FDR 다중 반복 (11개 처방)** | **`Seq: Idelalisib → CHIR-99021`** (PI3Kδ → GSK3β) | `cos = +0.1264 ± 0.0415` (`P = 0.0077`, `q = 0.085`, `d = 1.53`) · 잔차 10k 순열 `P = 0.0010` | 전체 11개 `n = 5` 처방 중 **임상 전환 코사인 1위**; 4종 단독 약물은 전원 유의성 미달(`q ≥ 0.765`) |
| **투여 순서 의존성 (`n = 5` 직접 검정)** | `Seq: Idelalisib → Vorinostat` vs 역순 `Vori → Idel` | Stage 1 **`+38.8 ± 15.7`** (`P = 0.0024`, 엄격 **`q = 0.026`**) vs 역순 `+11.2 ± 15.6` (`d = 1.76`, `P = 0.0119`) | PI3Kδ 선처리 후 HDACi 투여 시에만 엄격 BH-FDR `q < 0.05` 통과 |
| **외부 코호트 `GSE197268` (`n = 5` 반복 검증)** | **`Seq: Idelalisib → CHIR-99021`** (CD28z + 4-1BBz) | **Axi-cel `+0.1904 ± 0.0594`** vs Aspirin `+0.0329` (**`d = 3.31, P = 0.0009`**) · **Tisa-cel `+0.1044 ± 0.0809`** (5/5 양성, 잔차 `P_perm = 0.0015`) | 외부 Axi-cel에서 5/5 비겹침 완벽 분리; Tisa-cel에서도 일관된 양의 전환(`d = 0.91`) 확인 |
| **비누출 소거 벤치마크 (ROC / AUPRC)** | 복합 점수(`Cos + S1 + ΔMem`) vs Tahoe 평균 이동 기준선 | 처방 수준 **`AUROC = 0.810`** (`P = 0.0176`) · 개별 실행 **`0.772`** (`P@3 = 1.00`, `P = 0.0010`) vs 기준선 `0.500` | 기준선(0.500) 및 단일 지표 대비 일관된 판별력 상승; 잔차 99.5%가 약물 고유 신호 |
| **AlphaFold Kinome 3D 구조 허브** | `FOXO1(T24/S256/S319/S325)` · `CK2α(CSNK2A1)` | `AKT1/2/3 (0.49–0.65)` · `GSK3B S325 (0.51)` · `CK2→HDAC1/2/3 (0.68–0.73)` · `TOX S220 (0.49)` | `Seq: Idel → CHIR-99021`과 `Seq: Idel → Silmitasertib` (`n = 5`, `P = 0.0301`)의 3차원 구조 기전 규명 |
| **단일 실행 이상치 & 혼합 코호트 경고** | `Co-Prompt: Idel + Ent` (`n = 5`) · `GSE197268 All-30` | `Idel+Ent`: `+0.1287 (n=1) → +0.0329 (n=5, P=0.815)` · 혼합 `All-30` 군 비교 `P = 0.763` | `n = 1` OOD 스파이크의 정직한 필터링 및 CD28z/4-1BBz 제품별 층화 평가 필수성 입증 |

---

## 파이프라인 개요 (Multi-Scale Closed-Loop, 총 211회 추론)

```mermaid
flowchart LR
    A["탐색 코호트 GSE151511<br/>(Axi-cel 8명 · 32,460 cells)"] --> B["초기 스크린 & 귀무·LOPO<br/>18조건 · 20종 FDA 대조<br/>PD 4명 LOPO (82회, Fig 1–6)"]
    A --> C["AlphaFold Kinome 3D<br/>12종 CAR-T 조절 단백질<br/>214개 Ser/Thr 인산화 지도"]
    C --> D["폐루프 키나아제 억제제<br/>CK2α · GSK3β · CK1ε · SGK1<br/>(18회, Fig 7)"]
    B --> E["SCIE 통계·외부 검증 (111회)<br/>11개 처방 n=5 BH-FDR<br/>10,000회 잔차 순열 · AUROC"]
    D --> E
    F["외부 코호트 GSE197268<br/>(30명 · 99,130 cells<br/>Axi-cel CD28z + Tisa-cel 4-1BBz)"] --> E
    E --> G["Nature 스타일 벡터 PDF (10p)<br/>전 층위 1위: Idel → CHIR-99021"]
```

- **탐색 코호트 (`GSE151511`, Deng et al. *Nat. Med.* 2020)**: 3개월 PET/CT 기준 완전관해(CR 4명) vs 질병진행(PD 4명, 32,460세포)을 18,238개 단백질 코딩 유전자에 정렬.
- **독립 외부 코호트 (`GSE197268`, Haradhvala et al. *Nat. Med.* 2022)**: 원문 보충표(`STable1`) 기준 반응 평가 가능한 30명 primary 주입 산물 전원(Axi-cel CD28z 17명 + Tisa-cel 4-1BBz 13명, QC 통과 99,130 / 원시 173,011세포)을 동일한 18,238-유전자 공간으로 전처리 (`src/prepare_gse197268.py`). 두 코호트의 임상 내성 벡터는 상위 500 DEGs 기준 `Pearson r = +0.3944` (`P = 4.72 × 10⁻²⁰`, `Spearman ρ = +0.4106`)로 유의하게 보존되었습니다.
- **총 211회 로컬 CellGemma 추론 구성**:
  1. 초기 18조건 스크리닝 (`run_drug_screen.py`, 18회) + 초기 3조건 `n = 5` 반복 (`run_replicates.py`, 15회)
  2. 20종 FDA 음성대조 귀무분포 + PD 4명 개별 LOPO + 순차 2단계 초회 검증 (`run_biorxiv_validation.py`, 49회)
  3. AlphaFold Kinome 3D 인산화 분석 (`analyze_alphafold_kinome.py`) + 구조 도출 키나아제 억제제 폐루프 검증 (`run_kinome_closed_loop.py`, 18회)
  4. **SCIE 보강 검증 (`run_scie_validation.py` + `run_gse197268_replicates.py`, 111회)**: 5개 순차 요법 + `Idel + Ent`의 `n = 5` 반복 완성(44회) + 외부 코호트 `GSE197268` 전체 30명 및 제품별 교차 검증(43회) + 외부 Axi-cel/Tisa-cel `n = 5` 반복 확정(24회)
  5. **정량 소거 벤치마크 (`run_scie_benchmark.py`)**: 비누출 AUROC/AUPRC + 10,000회 유전자 라벨 순열 및 Tahoe 평균 이동 차감 잔차 검증

---

## 농도-반응 및 Trade-Off 분석

> 실행 코드: [`src/run_drug_screen.py`](src/run_drug_screen.py) · 결과 파일: [`results/turritopsis_drug_screen.json`](results/turritopsis_drug_screen.json)

<p align="center">
  <img src="figures/fig1_dose_response_curves.png" alt="농도-반응 곡선" width="94%" />
  <br />
  <sub><b>Fig 1. 농도-반응 곡선 (0.1 / 1.0 / 5.0 uM)</b> — <code>Vorinostat (SAHA)</code>는 1.0 uM에서 임상 전환도와 기억 시그니처가 정점에 도달한 뒤, 5.0 uM 고농도에서 기억 시그니처가 음수로 떨어지는 비단조(Non-monotonic) 구간을 보입니다.</sub>
</p>

<p align="center">
  <img src="figures/fig2_pareto_tradeoff.png" alt="기억 회복 vs 살상력 보존 Pareto 맵" width="94%" />
  <br />
  <sub><b>Fig 2. 기억 회복 vs 항암 살상력 보존 Pareto 맵 (총 18조건)</b> — 가로축은 살상력 유지(<code>Δ Effector</code>), 세로축은 기억 회복 지수(<code>Δ Memory − Δ Exhaustion</code>)입니다.</sub>
</p>

<p align="center">
  <img src="figures/fig3_dual_drug_synergy.png" alt="2중 약물 초가산 시너지" width="94%" />
  <br />
  <sub><b>Fig 3. 신호 억제제 + 저농도 SAHA 조합 시너지</b> — 초기 스크린에서 <code>Idelalisib + Vorinostat</code>은 초가산 기억 상승을 보였고, Stage 1 순일치도에서는 <code>MK-2206 + SAHA (+42)</code>와 <code>Trametinib + SAHA (+35)</code>가 단독 처리 대비 크게 상승했습니다.</sub>
</p>

<p align="center">
  <img src="figures/fig4_stage1_and_clinical_alignment.png" alt="Stage 1 및 Stage 2 교차 순위" width="94%" />
  <br />
  <sub><b>Fig 4. Stage 2 임상 전환 Cosine vs Stage 1 순위 일치도 Top 10.</b></sub>
</p>

---

## 통계적 귀무분포, 개별 환자 일반화 및 순차 투여 검증

> 검증 스크립트: [`src/run_replicates.py`](src/run_replicates.py) · [`src/run_biorxiv_validation.py`](src/run_biorxiv_validation.py)

<p align="center">
  <img src="figures/fig5_replicate_validation.png" alt="n=5 반복 재현성 검증" width="94%" />
  <br />
  <sub><b>Fig 5. 핵심 3조건 5회 반복 재현성 검증 (n = 5, mean ± SD).</b></sub>
</p>

<p align="center">
  <img src="figures/fig6_biorxiv_validation.png" alt="20종 음성대조 귀무분포, 개별 환자 LOPO 및 순차 2단계 추론" width="96%" />
  <br />
  <sub><b>Fig 6. 20종 음성대조 귀무분포, PD 환자 4명 개별 LOPO 일반화 및 순차 2단계 추론 검증.</b></sub>
</p>

- **20종 무관 FDA 약물 음성대조 귀무분포 (`Module A`)**: 비면역 약물 20종(`Aspirin` 등)의 귀무 평균은 `cos = +0.0596 ± 0.0441`, `Stage 1 = +7.3 ± 17.5`였습니다. 단일 약물 패널 전체는 귀무분포를 넘지 못했으나(`P = 0.347`), `Idelalisib + Vorinostat` (`n = 5`)은 코사인(`P = 0.0176`)과 Stage 1(`P = 0.0446`) 모두 유의하게 상회했습니다.
- **PD 환자 4명 개별 Leave-One-Patient-Out 검증 (`Module B`)**: `Trametinib + Vorinostat`은 비반응 환자 4명(`ac03`, `ac04`, `ac11`, `ac22`) **4/4명 전원 양성**(`Stage 1 +33.8 ± 23.8` vs 아스피린 `−25.8 ± 36.5`; 대응표본 `P = 0.0165`), `Idelalisib + Vorinostat` 역시 4/4명 양의 LOPO 코사인을 기록했습니다.

---

## AlphaFold Kinome 3D 인산화 지도 및 폐루프 검증

> 구조 분석: [`src/analyze_alphafold_kinome.py`](src/analyze_alphafold_kinome.py) · 폐루프 검증: [`src/run_kinome_closed_loop.py`](src/run_kinome_closed_loop.py)

<p align="center">
  <img src="figures/fig7_alphafold_kinome_multiscale.png" alt="AlphaFold Kinome 3D 인산화 신호 지도 및 CellGemma 폐루프 검증" width="96%" />
  <br />
  <sub><b>Fig 7. AlphaFold Kinome 3D 키나아제–기질 인산화 지도(12종 CAR-T 조절 단백질, 214개 부위) 및 CellGemma 폐루프 검증.</b></sub>
</p>

- **3D 인산화 구조 검증**: EMBL-EBI AlphaFold Kinome에서 `FOXO1` 정규 AKT 핵 배출 부위(`T24: 0.65`, `S256: 0.54`, `S319: 0.49`)와 인접 `GSK3B` 핵 배출 잠금 부위(`S325: 0.51`, `very high` conf `3.14`)를 구조적으로 확인하고, `HDAC1/2/3` 효소 활성 스위치(`S421/S422/S424: 0.68–0.73`) 및 `TOX S220 (0.49)`을 동시 인산화하는 최상위 허브로 **`CSNK2A1 (CK2α)`**를 도출했습니다.

---

## n=5 FDR 검정, 외부 코호트 GSE197268 교차 검증 및 소거 벤치마크

> 검증 스크립트: [`src/prepare_gse197268.py`](src/prepare_gse197268.py) · [`src/run_scie_validation.py`](src/run_scie_validation.py) · [`src/run_scie_benchmark.py`](src/run_scie_benchmark.py)

<p align="center">
  <img src="figures/fig8_scie_cross_cohort_and_benchmark.png" alt="n=5 FDR, GSE197268 외부 코호트 및 비누출 소거 ROC 벤치마크" width="96%" />
  <br />
  <sub><b>Fig 8. 11개 처방 <i>n</i> = 5 BH-FDR 검정, 외부 임상 코호트 GSE197268(Axi-cel CD28z &amp; Tisa-cel 4-1BBz) 교차 검증 및 비누출 소거 ROC 벤치마크.</b></sub>
</p>

| 처방 (`GSE151511` `n = 5`) | GSE151511 Cosine (`P` / BH `q`) | GSE151511 Stage 1 (`P` / BH `q`) | 잔차 10k 순열 `P_perm` | 외부 GSE197268 Axi-cel (CD28z) | 외부 GSE197268 Tisa-cel (4-1BBz) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`Seq: Idelalisib → CHIR-99021`** | **`+0.1264`** (`0.008` / `0.085`) | `+23.0` (`0.063` / `0.231`) | **`0.0010`** (`z = +3.27`) | **`+0.1904 ± 0.0594`** (`n = 5`, **`P = 0.0009`**) | **`+0.1044 ± 0.0809`** (`n = 5`, **`P_perm = 0.0015`**) |
| **`Co-Prompt: Idelalisib + Vorinostat`** | **`+0.1048`** (`0.018` / `0.097`) | **`+21.0`** (`0.045` / `0.231`) | **`0.0078`** (`z = +2.60`) | **`+0.1266`** (`P = 0.0030`) | `−0.0484` (`S1 = −13`) |
| **`Seq: Idelalisib → Silmitasertib`** | **`+0.1016`** (`0.030` / `0.110`) | `+12.2` (`0.188` / `0.518`) | **`0.0117`** (`z = +2.40`) | `+0.0856` (`S1 = +27`) | `−0.0232` (`S1 = +53`) |
| **`Seq: Idelalisib → Vorinostat`*** | `+0.0854` (`0.096` / `0.211`) | **`+38.8`** (`0.002` / **`0.026`**) | `0.0269` (`z = +1.98`) | `+0.0803` (All-30) | — |
| `Seq: Vorinostat → Idelalisib` (역순) | `+0.0895` (`0.074` / `0.204`) | `+11.2` (`0.282` / `0.620`) | `0.0203` (`z = +2.10`) | `+0.0394` (All-30) | — |
| `Seq: Idelalisib → Entinostat` | `+0.0690` (`0.282` / `0.517`) | `+3.8` (`0.683` / `0.835`) | `0.0586` (`z = +1.57`) | **`+0.1740`** (`P = 0.0005`, `S1 = +74`) | `+0.0670` (`S1 = +89`) |
| `Co-Prompt: Idelalisib + Entinostat` | `+0.0329` (`0.815` / `0.988`) | `+1.6` (`0.671` / `0.835`) | — | `+0.0587` (`S1 = +5`) | **`+0.1643`** (`P = 0.0006`) |
| 단독 약물 4종 (`Idel`, `Umbr`, `SAHA 5uM`, `Silm`) | `+0.0037 ~ +0.0610` (`ns`, `q ≥ 0.765`) | `−15.8 ~ +5.4` (`ns`) | — | 대조 Aspirin (`n = 5`): `+0.0329 ± 0.0318` | 대조 Aspirin (`n = 5`): `+0.0392 ± 0.0611` |

- **순서 의존성 정량 검증** (`*`): `Idelalisib → Vorinostat`(`n = 5`)은 역순 `Vorinostat → Idelalisib` 대비 Stage 1 순일치도에서 **`Cohen's d = 1.76` (Welch `P = 0.0119`, Mann–Whitney `P = 0.0159`)**로 유의하게 높았습니다.
- **비누출 소거 벤치마크**: Tahoe 평균 이동 기준선(`AUROC = 0.500`, 모든 코호트 순열 검정 `P ≥ 0.133`) 대비 3지표 복합 점수(`Cos + S1 + ΔMem`)는 처방 수준 **`AUROC = 0.810`** (`95% CI 0.62–0.96`, `P = 0.0176`), 평균 미적용 개별 실행 수준 **`AUROC = 0.772`** (`AUPRC = 0.782`, `Precision@3 = 1.00`, `P = 0.0010`), 후보군 내부 순차 비교 **`AUROC = 0.964`** (`P = 0.0061`)를 달성했습니다.

---

## 한계점과 Phase 2 Wet-lab 검증 계획

| 확인된 한계 | 원인 | 후속 Phase 2 Wet-lab 검증 설계 |
| :--- | :--- | :--- |
| **실험적(Wet-lab) 검증 부재** | 전사체(CellGemma)와 3D 인산화 예측(AlphaFold Kinome)만으로는 실제 FOXO1 핵 전위·표면 CAR 안정성·종양 살상력을 직접 입증할 수 없음 | 4회 반복 NALM6 자극으로 탈진시킨 일차 인간 CD19-28z/BBz CAR-T에 최우선 순차 처방(`Idelalisib → CHIR-99021`, `Idelalisib → Silmitasertib`, `Idelalisib → Entinostat`, `Idelalisib → Vorinostat`) 48h 펄스 처리 → 24h 세척 후 웨스턴블롯(`p-FOXO1 T24/S256/S325`, `p-HDAC3 S424`), 이미징 유세포분석(FOXO1 핵 전위), ATAC-seq, IncuCyte 연속 살상력 및 NSG 마우스 검증 |
| **혈액암 코호트 중심 (`GSE151511` + `GSE197268`)** | 두 독립 LBCL 코호트(38명, 131,590세포; CD28z + 4-1BBz)로 확장했으나 고형암·자가면역 코호트는 미포함 | 고형암 및 자가면역 질환 CAR-T 공개 scRNA-seq 코호트로 추가 교차 검증 확장 |
| **Tahoe 디코더 도메인 차이 & 혼합 코호트 교란** | 암세포주 기반 디코더는 소수 T세포 마커 평균 희소성을 유발하며, CD28z와 4-1BBz를 단순 합산 시 평가가 교란됨 | 제품별 층화 평가 + 디코더 독립 Stage 1 + 잔차 순열 검정으로 보완했으며, 향후 일차 인간 T세포 전용 디코더 미세조정 필요 |
| **세척(Wash-out) 동역학 미반영** | 단일 시점 모델은 일시적 약물 노출 후 세척 시 살상력 회복 동역학을 직접 반영하지 못함 | 위 48h 순차 펄스 + 24h 세척 프로토콜에서 역순 투여 및 DMSO 대조군과 직접 비교 |

---

## 저장소 구조

```text
├── manuscript/
│   ├── Turritopsis_CART_Rejuvenation_Nature_EN.pdf  # 영문 Nature 스타일 Preprint PDF (10쪽, 벡터 Figure)
│   └── build_manuscripts.py                         # 재현 가능한 PDF 조판 스크립트
├── src/
│   ├── cellgemma_drug_engine.py     # RDKit SMILES + MLX Stage 1 + Tahoe ExpressionDecoder 엔진
│   ├── prepare_gse197268.py         # 외부 임상 코호트 GSE197268 (30명, 99,130세포) 다운로드·전처리
│   ├── run_drug_screen.py           # 초기 18개 약물·농도·조합 가상 스크리닝
│   ├── run_replicates.py            # 핵심 3조건 n=5 반복 재현성 검증
│   ├── run_biorxiv_validation.py    # 20종 귀무분포 · PD 4명 LOPO · 순차 2단계 초회 검증
│   ├── analyze_alphafold_kinome.py  # EMBL-EBI AlphaFold Kinome 12종 기질 3D 인산화 분석
│   ├── run_kinome_closed_loop.py    # AlphaFold Kinome 도출 키나아제 억제제 CellGemma 폐루프 검증
│   ├── run_scie_validation.py       # 11개 처방 n=5 BH-FDR 완성 + GSE197268 외부 교차 검증 (87회)
│   ├── run_gse197268_replicates.py  # 외부 Axi-cel/Tisa-cel n=5 반복 검증 (24회)
│   ├── run_scie_benchmark.py        # 비누출 소거 AUROC/AUPRC + 10,000회 잔차 순열 벤치마크
│   ├── generate_figures.py          # Figure 1~4 생성 (PNG + Vector SVG)
│   ├── generate_fig5.py             # Figure 5 생성 (n=5 반복 검증)
│   ├── generate_fig6.py             # Figure 6 생성 (귀무분포 · LOPO · 순차 투여)
│   ├── generate_fig7.py             # Figure 7 생성 (AlphaFold Kinome × CellGemma 멀티스케일)
│   └── generate_fig8.py             # Figure 8 생성 (n=5 BH-FDR · GSE197268 · 소거 ROC)
├── figures/                         # Graphical Abstract + Figure 1~8 (PNG & Vector SVG)
├── results/                         # 전체 211회 CellGemma + AlphaFold Kinome + 벤치마크 JSON/NPZ
├── data/
│   ├── gse151511_processed.npz      # 탐색 코호트 GSE151511 (8명, 32,460세포)
│   └── gse197268_processed.npz      # 외부 코호트 GSE197268 (30명, 99,130세포; CD28z + 4-1BBz)
├── pyproject.toml
├── uv.lock
└── README.md
```

---

## 환경 설정 및 재현

> Apple Silicon Mac (통합 메모리 16–24 GB 이상, `uv` 설치 환경) 기준입니다.

```bash
git clone https://github.com/syntechkorea/turritopsis-cart-rejuvenation.git
cd turritopsis-cart-rejuvenation
uv sync

# 1) 탐색 코호트 초기 스크린 · n=5 반복 · 20종 귀무분포 · LOPO · AlphaFold Kinome 폐루프 (100회)
uv run python src/run_drug_screen.py
uv run python src/run_replicates.py
uv run python src/run_biorxiv_validation.py
uv run python src/analyze_alphafold_kinome.py
uv run python src/run_kinome_closed_loop.py

# 2) 독립 외부 코호트 GSE197268 전처리 + SCIE 검증 (n=5 BH-FDR & 외부 교차 검증 111회) + 소거 벤치마크
uv run python src/prepare_gse197268.py
uv run python src/run_scie_validation.py
uv run python src/run_gse197268_replicates.py
uv run python src/run_scie_benchmark.py

# 3) 전체 Figure 1–8 (300 DPI PNG + 벡터 SVG) 및 영문 Nature 스타일 PDF 재생성
uv run python src/generate_figures.py
uv run python src/generate_fig5.py
uv run python src/generate_fig6.py
uv run python src/generate_fig7.py
uv run python src/generate_fig8.py
uv run python manuscript/build_manuscripts.py
```

---

## 참고문헌 & 작성자

- **Life-Cycle Reversal**: Grigorenko, A. P., Gusev, F. E., Rogaev, E. I. et al. (2026). *Genome reprogramming drives life cycle reversal and organismal rejuvenation.* **Cell**. doi:`10.1016/j.cell.2026.10.048`
- **CellGemma**: Wang, E., Mahmoudieh, P., June, C. H., Baker, D. J., Azizi, S. et al. (2026). *Predicting transcriptional responses to diverse perturbations with CellGemma.* **bioRxiv**. doi:`10.64898/2026.12.02.770332` ([`google/cellgemma-e4b`](https://huggingface.co/google/cellgemma-e4b))
- **AlphaFold Kinome**: Basu, S., Zielinski, M., Assael, Y., Curran, J., Nurse, P., Kohli, P. et al. (2026). *Structure-based prediction of kinase signalling across evolution.* **bioRxiv**. doi:`10.64898/2026.12.10.772706`
- **CAR-T Memory Regulator**: Doan, A. E., Mueller, K. P., Chen, A. Y., ..., Jung, I.-Y. et al. (2024). *FOXO1 is a master regulator of memory programming in CAR T cells.* **Nature**, 629, 211–218. doi:`10.1038/s41586-024-07300-8`
- **Discovery Cohort**: Deng, Q. et al. (2020). **Nature Medicine**, 26, 1878–1887 (`GSE151511`). doi:`10.1038/s41591-020-1061-7`
- **External Validation Cohort**: Haradhvala, N. J. et al. (2022). *Distinct cellular dynamics associated with response to CAR-T therapy for refractory B cell lymphoma.* **Nature Medicine**, 28, 1848–1859 (`GSE197268`). doi:`10.1038/s41591-022-01959-0`
- **Related Repo**: [`syntechkorea/cart-vs-cellgemma`](https://github.com/syntechkorea/cart-vs-cellgemma) (CRISPR KO & Cytokine Engineering Virtual Screen).
- **Author**: **구태우** (Taewoo Koo · [@syntechkorea](https://github.com/syntechkorea) · ORCID [`0009-0003-7651-2539`](https://orcid.org/0009-0003-7651-2539)) — Independent Researcher, Busan, Republic of Korea
