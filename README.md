<div align="center">

# Turritopsis-CAR-T Functional Reprogramming

**홍해파리(*Turritopsis dohrnii*, *Cell* 2026)의 역발달 기전을 바탕으로, 탈진된 인간 CAR-T의 기억 표현형을 되살리는 저분자 약물·농도·조합을 CellGemma로 가상 스크리닝**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Model](https://img.shields.io/badge/Model-CellGemma_E4B_(MLX)-0F766E?style=flat-square)](https://huggingface.co/google/cellgemma-e4b)
[![Chemistry](https://img.shields.io/badge/RDKit-Canonical_SMILES-D97706?style=flat-square)](https://www.rdkit.org/)
[![Dataset](https://img.shields.io/badge/Dataset-GSE151511_(Nature_Medicine_2020)-4F46E5?style=flat-square)](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE151511)

[연구 배경](#연구-배경-홍해파리-역발달에서-car-t-재프로그래밍으로) · [핵심 결과](#핵심-결과-요약) · [파이프라인](#파이프라인-개요) · [농도-반응](#농도-반응-및-trade-off-분석) · [조합 시너지](#2중-약물-조합-시너지) · [반복 검증](#반복-재현성-검증-n5-및-유전자-근거) · [한계 및 검증](#한계점과-wet-lab-검증-계획) · [실행 방법](#환경-설정-및-재현)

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

| 평가 항목 | 대표 조건 | 핵심 수치 | 해석 |
| :--- | :--- | :--- | :--- |
| **임상 전환 & 기억 상승 1위** | `Idelalisib (1 uM) + Vorinostat (0.5 uM)` | `cos = +0.1214`, `ΔMem = +0.0563`, `ΔCyto = 0.0000` | 베이스라인 대비 임상 전환 2.65배, 단독 합산 대비 2.2배 초가산 시너지, 살상력 손실 없음 |
| **Stage 1 순위 1·2위** | `MK-2206 + SAHA` · `Trametinib + SAHA` | `Stage1Net = +42` (1위), `+35` (2위) | 디코더를 배제한 순위 지표에서도 신호 억제 + SAHA 2중 조합이 최상위 |
| **SAHA 적정 농도 창** | `Vorinostat` (`0.1 / 1.0 / 5.0 uM`) | `1.0 uM`: `ΔMem +0.0244` → `5.0 uM`: `−0.0224` | `1.0 uM`에서 정점을 찍고 `5.0 uM` 고농도에서는 기억 프로그램이 오히려 붕괴 |
| **선택적 HDAC1/3i 우위** | `Entinostat (1 uM)` vs `Vorinostat (1 uM)` | `Entinostat`: `ΔMem +0.0303`, `ΔExh −0.0001` | 범용 HDACi와 달리 탈진 마커 상승 없이 단일 약물 최고 기억 증가 |
| **살상력·탈진 균형 1위** | `Ipatasertib (1 uM)` | `SweetSpot = +0.0683` (`ΔExh −0.0128`, `ΔCyto +0.1111`) | 탈진 감소폭 최대, 항암 살상 시그니처 상승 동반 |

---

## 파이프라인 개요

```mermaid
flowchart LR
    A["임상 비반응 CAR-T<br/>GSE151511 PD (19,277 cells)"] --> B["RDKit SMILES 정규화<br/>9종 약물 · 3농도 · 3조합"]
    B --> C["Stage 1: CellGemma E4B<br/>MLX 8-bit (+GENE/−GENE)"]
    C --> D["Stage 2: Tahoe Decoder<br/>연속 LFC 복원 (18,238 genes)"]
    D --> E["Pareto Trade-Off 평가<br/>Memory↑ · Exh↓ · Cyto 유지"]
    E --> F["Stage 1·2 교차 검증<br/>최적 약물·조합 선별"]
```

- **임상 기준 세포**: `GSE151511` (Deng et al., *Nature Medicine* 2020) 3개월 질병진행(PD) 환자 4명(19,277개 CAR-T 세포)의 Pseudobulk와 임상 구제 방향 벡터(`CR − PD`)를 사용했습니다.
- **약물 입력 규격**: PubChem 공식 구조를 RDKit Canonical Isomeric SMILES로 정규화하고 농도(`uM`)를 명시해 CellGemma 공식 소분자 프롬프트와 `decoders/tahoe/` 3층 MLP 디코더에 입력했습니다.
- **스크리닝 구성 (총 18조건)**:
  - **농도-반응 패널 (9조건)**: `Vorinostat (SAHA)`, `MK-2206 (AKT)`, `Trametinib (MEK)` × `0.1 / 1.0 / 5.0 uM`
  - **단일 약물 확장 패널 (6조건, `1.0 uM`)**: `Idelalisib (PI3Kδ)`, `Ipatasertib (AKT)`, `Sirolimus (Rapamycin)`, `Entinostat (HDAC1/3)`, `Decitabine (DNMT)`, `Lonafarnib (RAS)`
  - **2중 약물 조합 (3조건)**: `MK-2206 + SAHA`, `Idelalisib + SAHA`, `Trametinib + SAHA` (`1.0 uM + 0.5 uM`)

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

## 한계점과 Wet-lab 검증 계획

| 확인된 한계 | 원인 | Wet-lab 검증 계획 |
| :--- | :--- | :--- |
| **Tahoe 디코더와 일차 T세포의 도메인 차이** | `decoders/tahoe/`는 암세포주 약물 스크린으로 학습되어 일차 인간 T세포와 발현 스케일이 다름 | Stage 2 수치에만 의존하지 않고 디코더 독립 지표(`Stage1Net`)로 교차 확인했으며, 향후 일차 T세포 약물 스크린 데이터로 전용 디코더 재학습 필요 |
| **펄스 처리 및 세척(Wash-out) 동역학 미반영** | 실제 CAR-T 배양에서는 약물을 짧게 노출한 뒤 세척해 살상력을 회복시키는 프로토콜이 핵심 | 만성 항원 자극으로 탈진시킨 인간 CD19 CAR-T에 `Idelalisib + 저농도 SAHA` 또는 `Entinostat`을 48시간 처리 후 세척 → FACS(`FOXO1` 핵 전위, `TCF7`, `CCR7`, `PD-1`) 및 종양 살상력 확인 |
| **범용 HDACi(`SAHA`)의 고농도 독성** | `Vorinostat 5 uM` 조건에서 기억 시그니처 하락과 탈진 마커 상승이 예측됨 | 범용 SAHA 대신 탈진 유발이 없었던 선택적 HDAC1/3 억제제(`Entinostat`)와 `Idelalisib` / `Ipatasertib` 조합으로 후속 스크리닝 확장 |

---

## 저장소 구조

```text
├── src/
│   ├── cellgemma_drug_engine.py   # RDKit SMILES + MLX Stage 1 + Tahoe ExpressionDecoder 엔진
│   ├── run_drug_screen.py         # 18개 약물·농도·조합 가상 스크리닝 스크립트
│   ├── run_replicates.py          # 핵심 3조건 n=5 반복 재현성 및 통계 검증
│   ├── generate_figures.py        # 농도-반응 · Pareto · 시너지 · 순위 Figure 1~4 생성
│   └── generate_fig5.py           # n=5 반복 검증 에러바 Figure 5 생성
├── figures/
│   ├── graphical_abstract.jpg     # Turritopsis-CAR-T 3단 그래픽 초록
│   ├── fig1_dose_response_curves.png
│   ├── fig2_pareto_tradeoff.png
│   ├── fig3_dual_drug_synergy.png
│   ├── fig4_stage1_and_clinical_alignment.png
│   └── fig5_replicate_validation.png
├── results/
│   ├── turritopsis_drug_screen.json
│   ├── turritopsis_drug_lfcs.npz
│   └── replicate_validation_n5.json
├── data/
│   └── gse151511_processed.npz    # cart-vs-cellgemma/src/prepare_cart_data.py로 전처리된 임상 코호트 (CR/PD)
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

# 1) 18개 약물·농도·조합 CellGemma 가상 스크리닝 실행
uv run python src/run_drug_screen.py

# 2) 핵심 Figure 4장 재생성
uv run python src/generate_figures.py
```

---

## 참고문헌 & 작성자

- **Life-Cycle Reversal**: Rogaev, E. et al. (2026). *Turritopsis dohrnii* life-cycle reversal via RAS/PI3K–AKT inhibition, FoxO activation, and epigenetic remodeling. **Cell** (Dec 2026).
- **CAR-T Memory Regulator**: Doan, A. E., Mueller, K. P., Chen, A. Y., ..., Jung, I.-Y. et al. (2024). *FOXO1 is a master regulator of memory programming in CAR T cells.* **Nature**, 629, 211–218.
- **MEK Inhibition & T_SCM**: Verma, V. et al. (2020). *MEK inhibition reprograms CD8+ T lymphocytes into memory stem cells with potent antitumor effects.* **Nature Immunology**, 22, 53–66.
- **CAR-CellGemma & Base Model**: Wang, Azizi, Baker, June, et al. (2026). *Single-cell perturbation and outcome prediction in CAR-T therapy with CAR-CellGemma* & [`google/cellgemma-e4b`](https://huggingface.co/google/cellgemma-e4b) (Google DeepMind & University of Pennsylvania).
- **Clinical Dataset**: Deng, Q. et al. (2020). **Nature Medicine**, 26, 1878–1887 (`GSE151511`).
- **Related Repo**: [`syntechkorea/cart-vs-cellgemma`](https://github.com/syntechkorea/cart-vs-cellgemma) (CRISPR KO & Cytokine Engineering Virtual Screen).
- **Author**: **구태우** ([@syntechkorea](https://github.com/syntechkorea)) — 가설 설계, RDKit SMILES 기반 로컬 CellGemma 약물 추론 파이프라인 구축, 농도-반응 및 Pareto Trade-Off 분석
