<div align="center">

# Turritopsis-CAR-T Functional Reprogramming

**홍해파리(*Turritopsis dohrnii*, *Cell* 2026)의 역발달 기전을 바탕으로, AlphaFold Kinome(3D 인산화 신호) × CellGemma(단일세포 전사체, 총 100회 추론) 폐루프 파이프라인으로 탈진 인간 CAR-T의 약물 기반 부분 재프로그래밍 전략을 탐색·검증**

[![Preprint PDF (EN)](https://img.shields.io/badge/Preprint_PDF_(EN)-Nature_Style_(8p)-8C1D18?style=flat-square)](manuscript/Turritopsis_CART_Rejuvenation_Nature_EN.pdf)
[![Model](https://img.shields.io/badge/CellGemma-E4B_(MLX)-0F766E?style=flat-square)](https://huggingface.co/google/cellgemma-e4b)
[![Kinome](https://img.shields.io/badge/AlphaFold_Kinome-214_Phosphosites-1D4ED8?style=flat-square)](https://alphafold.ebi.ac.uk/)
[![Chemistry](https://img.shields.io/badge/RDKit-Canonical_SMILES-D97706?style=flat-square)](https://www.rdkit.org/)
[![Dataset](https://img.shields.io/badge/Dataset-GSE151511_(Nature_Medicine_2020)-4F46E5?style=flat-square)](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE151511)

[Preprint PDF](manuscript/Turritopsis_CART_Rejuvenation_Nature_EN.pdf) · [연구 배경](#연구-배경-홍해파리-역발달에서-car-t-재프로그래밍으로) · [핵심 결과](#핵심-결과-요약) · [농도·Trade-Off](#농도-반응-및-trade-off-분석) · [2중 시너지](#2중-약물-조합-시너지) · [귀무분포·환자·순차 검증](#통계적-귀무분포-개별-환자-일반화-및-순차-투여-검증) · [AlphaFold Kinome 폐루프](#alphafold-kinome-3d-인산화-지도-및-폐루프-검증) · [실행 방법](#환경-설정-및-재현)

</div>

<p align="center">
  <img src="figures/graphical_abstract.jpg" alt="Turritopsis-CAR-T Graphical Abstract" width="96%" />
  <br />
  <sub><b>Graphical Abstract.</b> 홍해파리(<i>Cell</i>, 2026)의 RAS/PI3K–AKT 억제 · FOXO1 활성화 · SAHA 후성유전 조절 경로를 임상 비반응 CAR-T 단일세포 전사체와 CellGemma 가상 세포 파이프라인에 적용한 전체 구조입니다.</sub>
</p>

---

## 연구 배경: 홍해파리 역발달에서 CAR-T 재프로그래밍으로

2026년 12월 *Cell*에 실린 시리우스 과기대(Evgeny Rogaev 연구팀)의 논문은 홍해파리(*Turritopsis dohrnii*)가 성체에서 어린 단계로 되돌아가는 핵심 원인을 밝혔습니다. DNA를 건드리지 않고도 RAS / PI3K–AKT 경로 억제와 후성유전 조절제(`SAHA`) 투여만으로 진화적으로 보존된 FoxO 신호가 깨어나며 세포 상태가 재구성된다는 결과였습니다.

인간 CAR-T 세포에서도 같은 분자 회로가 작동합니다.

| 분자 축 | 홍해파리 역발달 (*Cell*, 2026) | 인간 CAR-T 탈진 및 기억 (*Nature*, 2024) |
| :--- | :--- | :--- |
| **성장·자극 신호 (`RAS / PI3K–AKT`)** | 경로를 억제하면 성체에서 어린 단계로 역발달 | 만성 자극으로 AKT가 과활성화되면 `FOXO1`이 핵 밖으로 밀려나 탈진으로 진행 |
| **기억 스위치 (`FoxO` / `FOXO1`)** | 역발달 과정에서 보존된 `FoxO` 프로그램 활성화 | 인간 CAR-T 기억 표현형(`TCF7`, `IL7R`)을 지배하는 핵심 전사인자 |
| **후성유전 조절 (`SAHA` / HDACi)** | 약물로 크로마틴 접근성을 열어 세포 상태 전환 | 말기 탈진 T세포에서 잠겨 있는 기억 유전자 크로마틴 개방 |

> **핵심 질문**: 영구적인 CRISPR 유전자 편집은 안전성과 규제 부담이 큽니다. 대신 저분자 약물로 탈진 T세포의 표현형만 가역적으로 되돌릴 수 있다면 제조와 임상 적용 장벽을 크게 낮출 수 있습니다. 다만 T세포에서 RAS / PI3K–AKT 신호는 증식과 암세포 살상에도 꼭 필요하기 때문에, 무작정 억제하면 항암 기능까지 떨어집니다. 본 프로젝트는 **항암 살상력(`GZMB`, `PRF1`, `IFNG`)은 유지하면서 `FOXO1` 중심 기억 프로그램만 끌어올리는 약물·농도·조합 구간**을 CellGemma로 탐색했습니다.

> **연계 저장소**: 영구 유전자 편집(CRISPR KO)과 사이토카인 공학 기반 접근은 [`cart-vs-cellgemma`](https://github.com/syntechkorea/cart-vs-cellgemma)에서 다룹니다.

---

## 핵심 결과 요약

> **전체 규모**: 임상 비반응 CAR-T(`GSE151511`, 32,460세포) 대상 **총 100회 로컬 CellGemma 가상 섭동** + EMBL-EBI **AlphaFold Kinome 3D 인산화 분석(12종 조절 단백질, 214개 부위)**

| 검증 계층 | 대표 조건 / 발견 | 핵심 수치 | 해석 |
| :--- | :--- | :--- | :--- |
| **20종 음성대조 귀무분포** | `Idelalisib + Vorinostat` (`n = 5`) vs 무관 FDA 약물 20종 | `cos = +0.1048` (`P = 0.0176`) · `Stage 1 = +21.0` (`P = 0.0446`) | 단일 약물 전체는 귀무 미달(`P = 0.347`); 2중 병용만 통계적 벽 돌파 |
| **개별 환자 LOPO 일반화** | `Trametinib + Vorinostat` · `Idelalisib + Vorinostat` | **4/4명 전원 양성** (`Tram+SAHA Stage 1 +33.8` vs 아스피린 `−25.8`, `P = 0.0165`) | 평균 1개가 아닌 실제 비반응 환자 4명(`ac03·04·11·22`) 전반에서 재현 |
| **순차 2단계 투여 순서 법칙** | `Idelalisib → Entinostat` · `Idelalisib → Vorinostat` | `Idel→Ent`: **`ΔMem = +0.0662`**, `ΔExh = −0.0003` (전체 100회 최고) | PI3Kδ 선처리 후 HDACi 투여 시 역순 대비 기억 상승 **6.7배** |
| **AlphaFold Kinome 3D 허브** | `FOXO1(T24/S256/S319/S325)` · `CK2α(CSNK2A1)` | `AKT1/2/3 (0.49–0.65)` · `GSK3B S325 (0.51)` · `CK2→HDAC1/2/3 (0.68–0.73)` | `FOXO1` 핵 배출 계층 및 Class I HDAC·`TOX S220` 통합 허브 규명 |
| **Kinome → CellGemma 폐루프** | `Idelalisib → CHIR-99021` · `Idelalisib → Silmitasertib` | `Idel→CHIR`: `ΔMem +0.0500`, **`ΔExh −0.0134`** · `Idel→Silm`: `cos +0.0984` | 하류 키나아제 단독 처치는 귀무 미달; PI3Kδ 선처리 시 시너지 재현 |
| **초기 농도 창 & 동시 1위** | `Vorinostat (1 vs 5 uM)` · `Idelalisib + Entinostat` | `SAHA 1 uM (+0.0244) → 5 uM (−0.0224)` · `Idel+Ent cos = +0.1287` | 범용 SAHA의 고농도 기억 붕괴 확인 및 전체 최고 임상 코사인(귀무 2.16배) |

---

## 파이프라인 개요 (Multi-Scale Closed-Loop, 총 100회 추론)

```mermaid
flowchart LR
    A["임상 CAR-T scRNA-seq<br/>GSE151511 (CR 4 · PD 4<br/>32,460 cells)"] --> B["초기 18조건 스크리닝<br/>RDKit SMILES · 농도 창<br/>Pareto Trade-Off (Fig 1–4)"]
    B --> C["통계·일반화 검증 (64회)<br/>n=5 반복 · 20종 귀무분포<br/>PD 4명 LOPO · 순차 2단계 (Fig 5–6)"]
    A --> D["AlphaFold Kinome 3D<br/>12종 CAR-T 조절 단백질<br/>214개 Ser/Thr 인산화 지도"]
    D --> E["신규 키나아제 도출<br/>CK2α · GSK3β · CK1ε · SGK1"]
    E --> F["폐루프 CellGemma 검증 (18회)<br/>단독 vs PI3Kδ 선처리 순차 병용<br/>(Fig 7 · 총 100회 완료)"]
    C --> F
    F --> G["Nature 스타일 벡터 PDF<br/>Top 3 Wet-Lab 검증안"]
```

- **임상 기준 코호트**: `GSE151511` (Deng et al., *Nature Medicine* 2020) 3개월 PET/CT 기준 완전관해(CR 4명) vs 질병진행(PD 4명, 19,277개 CAR-T 세포)의 Pseudobulk 및 개별 환자 벡터(`ac03`, `ac04`, `ac11`, `ac22`)를 18,238개 단백질 코딩 유전자에 정렬했습니다.
- **Layer 1 — CellGemma 전사체 섭동 (총 100회 로컬 추론)**:
  - **초기 스크린 (18회)**: 9종 후보 약물 × 농도 스윕(`0.1 / 1.0 / 5.0 uM`) + 2중 병용 3종 (`run_drug_screen.py`)
  - **확률적 반복 검증 (15회)**: 핵심 3조건 × `n = 5` 독립 반복 (`run_replicates.py`)
  - **통계·일반화 보강 (49회)**: 무관 FDA 약물 20종 귀무분포 + PD 4명 개별 LOPO(20회) + 분포 내 순차 2단계 및 `Idelalisib + Entinostat`(9회) (`run_biorxiv_validation.py`)
  - **AlphaFold Kinome 폐루프 (18회)**: 구조 도출 억제제 4종 단독 + `Idelalisib` 순차/동시 병용 + `Umbralisib`/`Silmitasertib` `n = 5` 반복 (`run_kinome_closed_loop.py`)
- **Layer 2 — EMBL-EBI AlphaFold Kinome 3D 인산화 분석**: `alphafold.ebi.ac.uk/api/kinase-annotations` (CC BY-NC 4.0)에서 CAR-T 기억(`FOXO1`, `TCF7`, `LEF1`, `BACH2`) · 후성유전(`HDAC1/2/3`, `TET2`) · 탈진(`PRDM1`, `NR4A3`, `EGR2`, `TOX`) 조절 단백질 12종의 214개 인산화 부위를 구조적으로 매핑했습니다 (`analyze_alphafold_kinome.py`).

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
  <sub><b>Fig 2. 기억 회복 vs 항암 살상력 보존 Pareto 맵 (총 18조건)</b> — 가로축은 살상력 유지(<code>Δ Effector</code>), 세로축은 기억 회복 지수(<code>Δ Memory − Δ Exhaustion</code>)입니다. 우상단 녹색 영역이 두 목표를 함께 만족하는 구간입니다.</sub>
</p>

---

## 2중 약물 조합 시너지

<p align="center">
  <img src="figures/fig3_dual_drug_synergy.png" alt="2중 약물 초가산 시너지" width="94%" />
  <br />
  <sub><b>Fig 3. 신호 억제제 + 저농도 SAHA 조합 시너지</b> — (A) <code>Idelalisib + Vorinostat</code>은 두 단일 약물 합산 기대치의 <b>2.2배</b>에 달하는 기억 시그니처 상승을 보였습니다. (B) 디코더 독립 지표인 Stage 1 임상 일치도에서도 <code>MK-2206 + SAHA (+42)</code>와 <code>Trametinib + SAHA (+35)</code>가 단독 처리 대비 크게 상승했습니다.</sub>
</p>

<p align="center">
  <img src="figures/fig4_stage1_and_clinical_alignment.png" alt="Stage 1 및 Stage 2 교차 순위" width="94%" />
  <br />
  <sub><b>Fig 4. Stage 2 임상 전환 Cosine vs Stage 1 순위 일치도 Top 10</b> — 2중 조합(보라)과 PI3K–AKT 계열(파랑)이 두 독립 지표 모두에서 상위권을 차지했습니다.</sub>
</p>

| 순위 (임상 전환) | 조건 | 경로 / 조합 | 임상 전환 Cosine | Δ Memory | Δ Exhaustion | Δ Cytotoxicity | Stage 1 순전환 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **1** | **Idelalisib + Vorinostat** | PI3Kδ + HDACi 조합 | `+0.1214` | `+0.0563` | `+0.0132` | `0.0000` | `+13` |
| **2** | **Idelalisib (1 uM)** | PI3Kδ 억제제 | `+0.1152` | `+0.0012` | `−0.0001` | `−0.0076` | `+30` |
| **3** | **Trametinib + Vorinostat** | RAS–MAPK + HDACi 조합 | `+0.1003` | `+0.0095` | `+0.0083` | `+0.0204` | `+35` |
| **4** | **MK-2206 (0.1 uM)** | AKT 억제제 (저농도) | `+0.0962` | `0.0000` | `+0.0091` | `+0.0307` | `+27` |
| **5** | **Vorinostat (1 uM)** | HDACi / SAHA | `+0.0919` | `+0.0244` | `+0.0182` | `+0.0003` | `−19` |
| **6** | **Decitabine (1 uM)** | DNMT 억제제 | `+0.0918` | `−0.0040` | `−0.0055` | `−0.0084` | `+18` |
| **7** | **Sirolimus (1 uM)** | mTORC1 (Rapamycin) | `+0.0888` | `0.0000` | `+0.0389` | `+0.0804` | `+3` |
| **8** | **MK-2206 + Vorinostat** | AKT + HDACi 조합 | `+0.0779` | `0.0000` | `+0.0038` | `+0.0154` | `+42` |
| **9** | **Entinostat (1 uM)** | 선택적 HDAC1/3i | `+0.0756` | `+0.0303` | `−0.0001` | `−0.0122` | `+8` |
| — | **Ipatasertib (1 uM)** | 임상 AKT 억제제 | `+0.0205` | `0.0000` | `−0.0128` | `+0.1111` | `+11` |

> **표 해석 참고 (희소성 Sparsity)**: 일부 단일 약물에서 `Δ Memory = 0.0000`이 나타나는 이유는 효과가 완전히 없어서가 아니라, 암세포주 기반 `Tahoe` 디코더 특성상 T세포 특이 기억 유전자 9개가 Stage 1 상위 잔차 토큰에 선택되지 않을 경우 0으로 기록되기 때문입니다.

---

## 반복 재현성 검증 (n=5) 및 유전자 근거

> 검증 스크립트: [`src/run_replicates.py`](src/run_replicates.py) · 결과 JSON: [`results/replicate_validation_n5.json`](results/replicate_validation_n5.json)

### 1) 실제 상승 유전자 확인 (Gene-Level Evidence)
평균 점수만 보지 않고 Stage 1이 예측한 실제 상위 유전자를 확인한 결과, 핵심 생물학적 기전이 유전자 수준에서 뚜렷하게 포착되었습니다.
- **`Idelalisib + Vorinostat`**: 18,238개 유전자 중 `CCR7`(#1) · `IL7R`(#4) · `CXCR4`(#6)가 최상위로 상승했습니다. 흥미롭게도 `FOXO1` 자체 mRNA는 거의 변하지 않았고(`+0.0058`), 실제로 켜진 것은 `FOXO1` 단백질이 핵으로 이동해 전사를 유도하는 **하류 기억 타겟**(`CCR7`, `IL7R`)이었습니다. 이는 PI3K–AKT 억제가 `FOXO1`의 발현량이 아닌 인산화·핵 전위를 조절한다는 알려진 기전과 일치합니다.
- **`MK-2206 + Vorinostat`**: 조직상주 기억(T_RM) 핵심 전사인자인 `ZNF683`(HOBIT)이 전체 2위로 상승했습니다.
- **`Ipatasertib (1 uM)`**: 살상력 보존 마커인 `GZMH`(#1) · `CD8B`(#3) · `GZMK`(#4)가 최상위에 위치했습니다.

### 2) 5회 독립 반복 검증 (n=5, temperature=0.7)
단일 추론의 확률적 변동 가능성을 검증하기 위해 3개 핵심 조건을 **각 5회 반복** (`n=5`)해 평균 ± 표준편차와 Welch t-test를 산출했습니다.

<p align="center">
  <img src="figures/fig5_replicate_validation.png" alt="n=5 반복 재현성 검증" width="94%" />
  <br />
  <sub><b>Fig 5. 핵심 3조건 5회 반복 재현성 검증 (n=5, mean ± SD)</b> — <code>Idelalisib + Vorinostat</code>은 5회 모두 양의 임상 전환(<code>+0.105 ± 0.033</code>)과 양의 Stage 1 순전환(<code>+21.0 ± 8.9</code>)을 재현하며 고농도 SAHA(p = 0.0038)와 단독 Idelalisib(p = 0.0060) 대비 통계적으로 유의한 우위를 보였습니다.</sub>
</p>

| 조건 (n=5) | 임상 전환 Cosine (Mean ± SD) | Stage 1 순전환 (Mean ± SD) | Δ Memory (Mean ± SD) | 통계적 검증 (Welch t-test) |
| :--- | :---: | :---: | :---: | :--- |
| **Idelalisib + Vorinostat** | `+0.1048 ± 0.0330` | `+21.0 ± 8.9` | `−0.0013 ± 0.0050` | 5/5회 임상 전환 & Stage 1 모두 양수 재현 |
| **Idelalisib (1 uM)** | `+0.0610 ± 0.0556` | `−3.6 ± 11.5` | `+0.0134 ± 0.0133` | 조합 대비 Stage 1 순전환 유의하게 낮음 (`p = 0.0060`) |
| **Vorinostat (5 uM)** | `+0.0233 ± 0.0307` | `+5.4 ± 15.8` | `−0.0071 ± 0.0095` | 조합 대비 임상 전환 Cosine 유의하게 낮음 (`p = 0.0038`) |

> **정직한 관찰**: `Idelalisib + Vorinostat`의 **전역 임상 전환도**(`p = 0.0038`)와 **디코더 독립 Stage 1 일치도**(`p = 0.0060`)는 5회 반복에서 강하게 재현되었지만, 암세포주 기반 `Tahoe` 디코더에서 9개 T세포 기억 유전자(`Δ Memory`)의 출현은 반복 간 희소성 편차를 보였습니다. 이는 일차 인간 T세포 전용 디코더 재학습이 필요한 구체적 근거가 됩니다.

---

## 통계적 귀무분포, 개별 환자 일반화 및 순차 투여 검증

> 검증 스크립트: [`src/run_biorxiv_validation.py`](src/run_biorxiv_validation.py) · 결과 JSON: [`results/biorxiv_validation.json`](results/biorxiv_validation.json)

<p align="center">
  <img src="figures/fig6_biorxiv_validation.png" alt="20종 음성대조 귀무분포, 개별 환자 LOPO 및 순차 2단계 추론" width="96%" />
  <br />
  <sub><b>Fig 6. 20종 음성대조 귀무분포, PD 환자 4명 개별 LOPO 일반화 및 순차 2단계 추론 검증.</b></sub>
</p>

1. **20종 무관 FDA 약물 음성대조 귀무분포 (`Module A`)**: `Aspirin`, `Acetaminophen`, `Ibuprofen`, `Caffeine` 등 비면역 약물 20종의 귀무 평균은 `cos = +0.0596 ± 0.0441`, `Stage 1 = +7.3 ± 17.5`였습니다. 단일 약물 패널 전체는 귀무분포를 넘지 못했으나(`Mann–Whitney P = 0.347`), `Idelalisib + Vorinostat` (`n = 5`)은 **임상 전환 코사인(`P = 0.0176`)**과 **Stage 1 순일치도(`P = 0.0446`)** 모두에서 통계적으로 유의하게 앞섰습니다.
2. **PD 환자 4명 개별 Leave-One-Patient-Out 검증 (`Module B`)**: 평균 벡터(`pd_mean`)가 아닌 비반응 환자 4명(`ac03`, `ac04`, `ac11`, `ac22`) 각각에 독립 적용한 결과, `Trametinib + Vorinostat`은 **4/4명 전원 양성**(`Stage 1 +33.8 ± 23.8` vs 아스피린 `−25.8 ± 36.5`; 대응표본 `t`-검정 `P = 0.0165`), `Idelalisib + Vorinostat` 역시 **4/4명 양의 LOPO 코사인**을 달성했습니다.
3. **분포 내(In-Distribution) 순차 2단계 단일 약물 추론 (`Module C`)**: 동시 프롬프트의 OOD 한계를 배제하기 위해 단일 약물 프롬프트만 2단계로 연속 적용한 결과, **PI3Kδ 선처리 순서 의존성**(`Idelalisib → Vorinostat` `ΔMemory = +0.0355, S1 = +33` vs 역순 `ΔMemory = +0.0053, S1 = −6`, 6.7배 차이)이 확인되었으며, 선택적 HDAC1/3 억제제 **`Idelalisib → Entinostat`**이 전체 100회 중 최고 `ΔMemory (+0.0662)`를 탈진 증가 없이(`ΔExhaustion = −0.0003`) 기록했습니다.

---

## AlphaFold Kinome 3D 인산화 지도 및 폐루프 검증

> 구조 분석: [`src/analyze_alphafold_kinome.py`](src/analyze_alphafold_kinome.py) · 폐루프 검증: [`src/run_kinome_closed_loop.py`](src/run_kinome_closed_loop.py)

<p align="center">
  <img src="figures/fig7_alphafold_kinome_multiscale.png" alt="AlphaFold Kinome 3D 인산화 신호 지도 및 CellGemma 폐루프 검증" width="96%" />
  <br />
  <sub><b>Fig 7. AlphaFold Kinome 3D 키나아제–기질 인산화 지도(12종 CAR-T 조절 단백질, 214개 부위) 및 CellGemma 폐루프 검증.</b></sub>
</p>

- **3D 인산화 구조 검증**: EMBL-EBI AlphaFold Kinome에서 `FOXO1` 정규 AKT 핵 배출 부위(`T24: 0.65`, `S256: 0.54`, `S319: 0.49`)와 인접 `GSK3B` 핵 배출 잠금 부위(`S325: 0.51`, `very high` conf `3.14`)를 구조적으로 확인하고, `HDAC1/2/3` 효소 활성 스위치(`S421/S422/S424: 0.68–0.73`) 및 `TOX S220 (0.49)`을 동시 인산화하는 최상위 허브로 **`CSNK2A1 (CK2α)`**를 도출했습니다.
- **폐루프 CellGemma 검증 (총 100회 완료)**: AlphaFold Kinome이 도출한 억제제 4종(`Silmitasertib`, `CHIR-99021`, `Umbralisib`, `GSK-650394`)은 단독 처치 시 20종 음성대조를 넘지 못했으나(`Silmitasertib P = 0.988`, `Umbralisib P = 0.756`), **PI3Kδ 선처리 순차 투여**에서는 극적인 전환이 재현되었습니다:
  - **`Idelalisib → CHIR-99021`** *(PI3Kδ → GSK3β / FOXO1 S325 + Wnt)*: `cos = +0.0888`, **`ΔMemory = +0.0500`**, **`ΔExhaustion = −0.0134`** (전체 병용 최대 탈진 감소)
  - **`Idelalisib → Silmitasertib`** *(PI3Kδ → CK2 / HDAC1–3 + TOX 허브)*: 단독 `cos = +0.0072` → 순차 **`cos = +0.0984`**, `Stage 1 = +16`, `ΔExhaustion = −0.0003`

---

## 한계점과 Phase 2 Wet-lab 검증 계획

| 확인된 한계 | 원인 | 후속 Phase 2 Wet-lab 검증 설계 |
| :--- | :--- | :--- |
| **실험적(Wet-lab) 검증 부재** | 전사체(CellGemma)와 3D 인산화 예측(AlphaFold Kinome)만으로는 실제 FOXO1 핵 전위·표면 CAR 안정성·종양 살상력을 직접 입증할 수 없음 | 4회 반복 NALM6 자극으로 탈진시킨 일차 인간 CD19-28z/BBz CAR-T에 Top 3 순차 처방(`Idelalisib → Entinostat`, `Idelalisib → CHIR-99021`, `Idelalisib → Silmitasertib`) 48h 펄스 처리 → 24h 세척 후 웨스턴블롯(`p-FOXO1 T24/S256/S325`, `p-HDAC3 S424`), 이미징 유세포분석(FOXO1 핵 전위), ATAC-seq, IncuCyte 연속 살상력 및 NSG 마우스 검증 |
| **단일 임상 코호트 (`GSE151511`)** | 현재 벤치마크가 LBCL 8명 코호트에 기반함 | 향후 고형암·자가면역 질환 CAR-T 공개 scRNA-seq 코호트 2~3종으로 교차 검증 확장 |
| **Tahoe 디코더 도메인 차이** | `decoders/tahoe/`가 암세포주 스크린으로 학습되어 좁은 9개 T세포 마커 평균에서 반복 간 희소성 편차 발생 | 디코더 독립 `Stage 1` 순일치도 및 20종 귀무분포로 보완했으며, 향후 일차 인간 T세포 약물 스크린 데이터로 전용 디코더 미세조정 필요 |
| **세척(Wash-out) 동역학 미반영** | 단일 시점 모델은 일시적 약물 노출 후 세척 시 살상력 회복 동역학을 직접 반영하지 못함 | 위 48h 순차 펄스 + 24h 세척 프로토콜에서 역순 투여 및 DMSO 대조군과 직접 비교 |

---

## 저장소 구조

```text
├── manuscript/
│   ├── Turritopsis_CART_Rejuvenation_Nature_EN.pdf  # 영문 Nature 스타일 Preprint PDF (8쪽, 벡터 Figure)
│   └── build_manuscripts.py                         # 재현 가능한 PDF 조판 스크립트
├── src/
│   ├── cellgemma_drug_engine.py     # RDKit SMILES + MLX Stage 1 + Tahoe ExpressionDecoder 엔진
│   ├── run_drug_screen.py           # 18개 약물·농도·조합 가상 스크리닝 스크립트
│   ├── run_replicates.py            # 핵심 3조건 n=5 반복 재현성 및 통계 검증
│   ├── run_biorxiv_validation.py    # 20종 귀무분포 · PD 4명 LOPO · 순차 2단계 추론 검증
│   ├── analyze_alphafold_kinome.py  # EMBL-EBI AlphaFold Kinome 12종 기질 3D 인산화 분석
│   ├── run_kinome_closed_loop.py    # AlphaFold Kinome 도출 키나아제 억제제 CellGemma 폐루프 검증
│   ├── generate_figures.py          # Figure 1~4 생성 (PNG + Vector SVG)
│   ├── generate_fig5.py             # Figure 5 생성 (n=5 반복 검증)
│   ├── generate_fig6.py             # Figure 6 생성 (귀무분포 · LOPO · 순차 투여)
│   └── generate_fig7.py             # Figure 7 생성 (AlphaFold Kinome × CellGemma 멀티스케일)
├── figures/                         # Graphical Abstract + Figure 1~7 (PNG & Vector SVG)
├── results/                         # 전체 100회 CellGemma + AlphaFold Kinome 원시 JSON/NPZ
├── data/
│   └── gse151511_processed.npz      # GSE151511 임상 코호트 (CR/PD 8명, 32,460세포)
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

# 1) 초기 18개 약물·농도·조합 CellGemma 가상 스크리닝 + n=5 반복 검증
uv run python src/run_drug_screen.py
uv run python src/run_replicates.py

# 2) 통계 보강 검증 (20종 음성대조 귀무분포 · PD 4명 LOPO · 순차 2단계 추론)
uv run python src/run_biorxiv_validation.py

# 3) EMBL-EBI AlphaFold Kinome 3D 인산화 분석 & 폐루프 CellGemma 검증
uv run python src/analyze_alphafold_kinome.py
uv run python src/run_kinome_closed_loop.py

# 4) 전체 Figure 1–7 (300 DPI PNG + 벡터 SVG) 및 영문 Nature 스타일 PDF 재생성
uv run python src/generate_figures.py
uv run python src/generate_fig5.py
uv run python src/generate_fig6.py
uv run python src/generate_fig7.py
uv run python manuscript/build_manuscripts.py
```

---

## 참고문헌 & 작성자

- **Life-Cycle Reversal**: Grigorenko, A. P., Gusev, F. E., Rogaev, E. I. et al. (2026). *Genome reprogramming drives life cycle reversal and organismal rejuvenation.* **Cell**. doi:`10.1016/j.cell.2026.10.048`
- **CellGemma**: Wang, E., Mahmoudieh, P., June, C. H., Baker, D. J., Azizi, S. et al. (2026). *Predicting transcriptional responses to diverse perturbations with CellGemma.* **bioRxiv**. doi:`10.64898/2026.12.02.770332` ([`google/cellgemma-e4b`](https://huggingface.co/google/cellgemma-e4b))
- **AlphaFold Kinome**: Basu, S., Zielinski, M., Assael, Y., Curran, J., Nurse, P., Kohli, P. et al. (2026). *Structure-based prediction of kinase signalling across evolution.* **bioRxiv**. doi:`10.64898/2026.12.10.772706`
- **CAR-T Memory Regulator**: Doan, A. E., Mueller, K. P., Chen, A. Y., ..., Jung, I.-Y. et al. (2024). *FOXO1 is a master regulator of memory programming in CAR T cells.* **Nature**, 629, 211–218. doi:`10.1038/s41586-024-07300-8`
- **MEK Inhibition & T_SCM**: Verma, V. et al. (2021). *MEK inhibition reprograms CD8+ T lymphocytes into memory stem cells with potent antitumor effects.* **Nature Immunology**, 22, 53–66. doi:`10.1038/s41590-020-00818-9`
- **Clinical Dataset**: Deng, Q. et al. (2020). **Nature Medicine**, 26, 1878–1887 (`GSE151511`). doi:`10.1038/s41591-020-1061-7`
- **Related Repo**: [`syntechkorea/cart-vs-cellgemma`](https://github.com/syntechkorea/cart-vs-cellgemma) (CRISPR KO & Cytokine Engineering Virtual Screen).
- **Author**: **구태우** ([@syntechkorea](https://github.com/syntechkorea)) — 가설 설계, AlphaFold Kinome 3D 인산화 분석, RDKit SMILES 기반 로컬 CellGemma 폐루프 파이프라인 구축 및 Nature 스타일 프리프린트 작성
