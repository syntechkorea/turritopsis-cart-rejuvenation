<div align="center">

# Turritopsis-CAR-T Partial Rejuvenation

**홍해파리(*Turritopsis dohrnii*, *Cell* 2026) 역발달 기전을 인간 탈진 CAR-T에 번역해, CellGemma 기반 저분자 약물·농도·조합 부분 회춘을 가상 스크리닝**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Model](https://img.shields.io/badge/Model-CellGemma_E4B_(MLX)-0F766E?style=flat-square)](https://huggingface.co/google/cellgemma-e4b)
[![Chemistry](https://img.shields.io/badge/RDKit-Canonical_SMILES-D97706?style=flat-square)](https://www.rdkit.org/)
[![Dataset](https://img.shields.io/badge/Dataset-GSE151511_(Nature_Medicine_2020)-4F46E5?style=flat-square)](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE151511)

[연구 동기](#연구-동기-홍해파리에서-car-t-부분-회춘으로) · [핵심 결과](#핵심-결과-요약) · [파이프라인](#파이프라인-개요) · [농도-반응](#농도-반응-및-trade-off-분석) · [조합 시너지](#2중-약물-부분-회춘-시너지) · [한계 및 검증](#한계점-진단-및-wet-lab-검증-설계) · [실행 방법](#환경-설정-및-재현)

</div>

<p align="center">
  <img src="figures/graphical_abstract.jpg" alt="Turritopsis-CAR-T Graphical Abstract" width="96%" />
  <br />
  <sub><b>Graphical Abstract.</b> 홍해파리(<i>Cell</i>, 2026)의 RAS/PI3K–AKT 억제 · FOXO1 활성화 · SAHA 후성유전 해제 회로를 임상 비반응 CAR-T 단일세포 전사체와 CellGemma 가상 세포 엔진에 연결한 전체 프레임워크입니다.</sub>
</p>

---

## 연구 동기: 홍해파리에서 CAR-T 부분 회춘으로

2026년 12월 *Cell*에 발표된 시리우스 과기대(Evgeny Rogaev 연구팀)의 연구는 불멸의 홍해파리(*Turritopsis dohrnii*)가 **RAS / PI3K–AKT 경로 억제 → 진화적으로 보존된 FoxO 활성화 + 후성유전 조절**(`SAHA`)만으로 성체에서 어린 단계로 되돌아감을 인과적으로 입증했습니다.

흥미롭게도 인간 CAR-T 세포에서도 **정확히 같은 중앙 스위치**가 작동합니다.

| 생물학적 요소 | 홍해파리 역발달 (*Cell*, 2026) | 인간 CAR-T 탈진 & 기억 (*Nature*, 2024) |
| :--- | :--- | :--- |
| **가속 페달 (`RAS / PI3K–AKT`)** | 경로 억제 시 역발달(회춘) 유도 | 만성 자극 시 AKT 과활성화 → `FOXO1` 핵 외 배출 → **탈진 직행** |
| **회춘 스위치 (`FoxO` / `FOXO1`)** | 회춘 과정에서 보존된 `FoxO` 프로그램 활성화 | 인간 CAR-T 기억 프로그램의 마스터 조절자 (`TCF7`, `IL7R` 유지) |
| **후성유전 자물쇠 (`SAHA` / HDACi)** | DNA 편집 없이 약물로 유전자 접근성 해제 | 말기 탈진 T세포의 닫힌 기억 유전자 크로마틴 개방 |

> **핵심 과학적 질문 (Partial Rejuvenation Trade-Off)**:  
> 영구적 CRISPR 유전자 편집은 안전성·규제 허들이 높은 반면, 저분자 약물로 탈진 T세포를 **가역적으로 부분 회춘**시킬 수 있다면 제조·임상 번역 장벽을 크게 낮출 수 있습니다. 단, T세포에서 RAS/PI3K–AKT 신호는 암 살상력과 증식에도 필수적이므로 **“항암 살상력(`GZMB`, `PRF1`, `IFNG`)을 망가뜨리지 않으면서 `FOXO1` 중심 기억 프로그램만 켜는 최적의 약물·농도·조합 Sweet Spot은 무엇인가?”**를 CellGemma로 정량 검증했습니다.

> **관련 시리즈 저장소**: 영구 CRISPR 유전자 편집 및 사이토카인 공학 기반 접근은 [`cart-vs-cellgemma`](https://github.com/syntechkorea/cart-vs-cellgemma)를 참고하세요.

---

## 핵심 결과 요약

| 실험 패널 | 조건 수 | 핵심 발견 | 주요 수치 |
| :--- | :---: | :--- | :--- |
| **전체 임상 전환 1위 & 기억 회춘 1위** | 18조건 중 1위 | **`Idelalisib (1 uM) + Vorinostat (0.5 uM)`** | `cos = +0.1214` (베이스라인 2.65배), **`ΔMem = +0.0563`** (2.2배 초가산 시너지), 살상력 손실 `0.0000` |
| **Stage 1 순위 일치도 1·2위** | 디코더 독립 | **`MK-2206 + SAHA`** · **`Trametinib + SAHA`** | `Stage1Net = +42` (1위) · `+35` (2위, `cos = +0.1003`, 기억↑·살상력↑ 동시 달성) |
| **SAHA 농도-반응 창(Window)** | `0.1 / 1.0 / 5.0 uM` | **`1.0 uM` Sweet Spot vs `5.0 uM` 붕괴** | `1.0 uM`에서 기억 `+0.0244`·임상 전환 `+0.0919` 정점 → `5.0 uM`에서 기억 `−0.0224`로 역전 |
| **선택적 HDAC1/3i vs 범용 HDACi** | 단일 약물 `1.0 uM` | **`Entinostat`** > `Vorinostat` (단독 기준) | `Entinostat`은 탈진 유발 0(`−0.0001`)으로 단일 약물 최고 기억 상승(`+0.0303`) |
| **살상력 보존 Sweet-Spot 1위** | 단일 약물 `1.0 uM` | **`Ipatasertib` (임상 AKT 억제제)** | `SweetSpot = +0.0683` (탈진 `−0.0128` 최저 + 살상력 `+0.1111`) |

---

## 파이프라인 개요

```mermaid
flowchart LR
    A["임상 비반응 CAR-T<br/>GSE151511 PD (19,277 cells)"] --> B["RDKit SMILES 정규화<br/>9종 약물 · 3농도 · 3조합"]
    B --> C["Stage 1: CellGemma E4B<br/>MLX 8-bit (+GENE/−GENE)"]
    C --> D["Stage 2: Tahoe Decoder<br/>연속 LFC 복원 (18,238 genes)"]
    D --> E["Pareto Trade-Off 평가<br/>Memory↑ · Exh↓ · Cyto 보존"]
    E --> F["Stage 1·2 교차 검증<br/>Sweet Spot 후보 선별"]
```

- **임상 베이스라인**: `GSE151511` (Deng et al., *Nature Medicine* 2020) 3개월 질병진행(PD) 환자 4명(19,277개 CAR-T 세포) Pseudobulk 및 임상 구제 방향 벡터(`CR − PD`)
- **약물 모달리티 규격**: PubChem 공식 구조 → **RDKit Canonical Isomeric SMILES** + 명시적 농도(`uM`) → CellGemma 공식 소분자 프롬프트 및 `decoders/tahoe/` 3층 MLP 디코더 적용
- **18개 실험 패널**:
  - **농도-반응(9조건)**: `Vorinostat(SAHA)`, `MK-2206(AKT)`, `Trametinib(MEK)` × `0.1 / 1.0 / 5.0 uM`
  - **확장 단일 약물(6조건, `1.0 uM`)**: `Idelalisib(PI3Kδ)`, `Ipatasertib(AKT)`, `Sirolimus(Rapamycin)`, `Entinostat(HDAC1/3)`, `Decitabine(DNMT)`, `Lonafarnib(RAS)`
  - **2중 약물 조합(3조건)**: `MK-2206 + SAHA`, `Idelalisib + SAHA`, `Trametinib + SAHA` (`1.0 uM + 0.5 uM`)

---

## 농도-반응 및 Trade-Off 분석

> 실행 스크립트: [`src/run_drug_screen.py`](src/run_drug_screen.py) · 결과 JSON: [`results/turritopsis_drug_screen.json`](results/turritopsis_drug_screen.json)

<p align="center">
  <img src="figures/fig1_dose_response_curves.png" alt="농도-반응 곡선" width="94%" />
  <br />
  <sub><b>Fig 1. 농도-반응 곡선 (0.1 / 1.0 / 5.0 uM)</b> — <code>Vorinostat(SAHA)</code>는 1.0 uM에서 임상 전환도와 기억 시그니처가 정점에 달한 뒤 5.0 uM 고농도에서 기억 프로그램이 붕괴하는 비단조(Non-monotonic) 치료 창을 뚜렷하게 보입니다.</sub>
</p>

<p align="center">
  <img src="figures/fig2_pareto_tradeoff.png" alt="부분 회춘 Pareto Trade-Off 맵" width="94%" />
  <br />
  <sub><b>Fig 2. 부분 회춘 Pareto Trade-Off 맵 (총 18조건)</b> — 가로축은 항암 살상력 보존(<code>Δ Effector</code>), 세로축은 기억 회춘 지수(<code>Δ Memory − Δ Exhaustion</code>)입니다. 우상단 녹색 영역이 살상력을 유지하며 기억을 끌어올리는 Sweet Spot입니다.</sub>
</p>

---

## 2중 약물 부분 회춘 시너지

<p align="center">
  <img src="figures/fig3_dual_drug_synergy.png" alt="2중 약물 초가산 시너지" width="94%" />
  <br />
  <sub><b>Fig 3. 신호 억제 + 저농도 SAHA 조합 시너지</b> — (A) <code>Idelalisib + Vorinostat</code>은 두 단일 약물의 합산 기대치 대비 <b>2.2배 초가산 기억 상승</b>을 보였습니다. (B) 디코더 독립적인 Stage 1 임상 일치도에서도 <code>MK-2206+SAHA(+42)</code>와 <code>Trametinib+SAHA(+35)</code>가 단일 처리 대비 폭발적으로 상승했습니다.</sub>
</p>

<p align="center">
  <img src="figures/fig4_stage1_and_clinical_alignment.png" alt="Stage 1 및 Stage 2 교차 순위" width="94%" />
  <br />
  <sub><b>Fig 4. Stage 2 임상 전환 Cosine vs Stage 1 순위 일치도 Top 10</b> — 2중 조합(보라)과 PI3K–AKT 계열(파랑)이 두 독립 지표 모두에서 상위권을 지배했습니다.</sub>
</p>

| 순위 (임상 전환) | 조건 (Condition) | 경로 / 조합 | 임상 전환 Cosine | Δ Memory | Δ Exhaustion | Δ Cytotoxicity | Stage 1 순전환 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **1** | **Idelalisib + Vorinostat** | PI3Kδ + HDACi 조합 | **`+0.1214`** | **`+0.0563`** | `+0.0132` | `0.0000` | `+13` |
| **2** | **Idelalisib (1 uM)** | PI3Kδ 억제제 | **`+0.1152`** | `+0.0012` | `−0.0001` | `−0.0076` | **+30** |
| **3** | **Trametinib + Vorinostat** | RAS–MAPK + HDACi 조합 | **`+0.1003`** | `+0.0095` | `+0.0083` | **`+0.0204`** | **+35** |
| **4** | **MK-2206 (0.1 uM)** | AKT 억제제 (저농도) | `+0.0962` | `0.0000` | `+0.0091` | `+0.0307` | **+27** |
| **5** | **Vorinostat (1 uM)** | HDACi / SAHA | `+0.0919` | `+0.0244` | `+0.0182` | `+0.0003` | `−19` |
| **6** | **Decitabine (1 uM)** | DNMT 억제제 | `+0.0918` | `−0.0040` | `−0.0055` | `−0.0084` | `+18` |
| **7** | **Sirolimus (1 uM)** | mTORC1 (Rapamycin) | `+0.0888` | `0.0000` | `+0.0389` | `+0.0804` | `+3` |
| **8** | **MK-2206 + Vorinostat** | AKT + HDACi 조합 | `+0.0779` | `0.0000` | `+0.0038` | `+0.0154` | **+42** |
| **9** | **Entinostat (1 uM)** | 선택적 HDAC1/3i | `+0.0756` | **`+0.0303`** | `−0.0001` | `−0.0122` | `+8` |
| — | **Ipatasertib (1 uM)** | 임상 AKT 억제제 | `+0.0205` | `0.0000` | **`−0.0128`** | **`+0.1111`** | `+11` |

---

## 한계점 진단 및 Wet-lab 검증 설계

| 관찰된 한계 | 생물학적·모델링 원인 | 제안하는 Wet-lab 검증 실험 |
| :--- | :--- | :--- |
| **Tahoe 암세포주 디코더 도메인 차이** | `decoders/tahoe/`는 암세포주 약물 스크린으로 학습되어 일차 인간 T세포와 발현 스케일이 다름 | Stage 2 수치에 의존하지 않고 **디코더 독립적 Stage 1 순위 일치도**(`Stage1Net`)와 교차 확인했으며, 향후 일차 T세포 소규모 약물 데이터로 전용 디코더 재학습 필요 |
| **일시적 노출 vs 연속 처리 동역학 미반영** | 실제 CAR-T 부분 회춘은 약물을 잠깐 처리 후 **Wash-out** (세척)을 통해 살상력을 회복시키는 프로토콜이 핵심 | 만성 항원 자극으로 탈진시킨 인간 CD19 CAR-T에 `Idelalisib + 저농도 SAHA` 또는 `Entinostat` 48시간 펄스 처리 → 세척 후 FACS(`FOXO1` 핵 전위, `TCF7`, `CCR7`, `PD-1`) 및 종양 살상력 검증 |
| **범용 HDACi(`SAHA`)의 비특이 독성** | `Vorinostat 5 uM`에서 기억 붕괴·탈진 상승이 예측됨 | 범용 SAHA 대신 탈진 유발이 0이었던 **선택적 HDAC1/3 억제제(`Entinostat`) + `Idelalisib` / `Ipatasertib`** 조합으로 확장 검증 |

---

## 저장소 구조

```text
├── src/
│   ├── cellgemma_drug_engine.py   # RDKit SMILES + MLX Stage 1 + Tahoe ExpressionDecoder 엔진
│   ├── run_drug_screen.py         # 18개 약물·농도·조합 부분 회춘 가상 스크리닝
│   └── generate_figures.py        # 농도-반응 · Pareto · 시너지 · 순위 Figure 4장 생성
├── figures/
│   ├── graphical_abstract.jpg     # Turritopsis-CAR-T 3단 그래픽 초록
│   ├── fig1_dose_response_curves.png
│   ├── fig2_pareto_tradeoff.png
│   ├── fig3_dual_drug_synergy.png
│   └── fig4_stage1_and_clinical_alignment.png
├── results/
│   ├── turritopsis_drug_screen.json
│   └── turritopsis_drug_lfcs.npz
├── data/
│   └── gse151511_processed.npz    # 전처리된 임상 CAR-T 코호트 Pseudobulk (CR/PD)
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

- **Rejuvenation Biology**: Rogaev, E. et al. (2026). *Turritopsis dohrnii* life-cycle reversal via RAS/PI3K–AKT inhibition, FoxO activation, and epigenetic remodeling. **Cell** (Dec 2026).
- **CAR-T Memory Master Regulator**: Doan, A. E., Mueller, K. P., Chen, A. Y., ..., Jung, I.-Y. et al. (2024). *FOXO1 is a master regulator of memory programming in CAR T cells.* **Nature**, 629, 211–218.
- **Clinical Dataset**: Deng, Q. et al. (2020). **Nature Medicine**, 26, 1878–1887 (`GSE151511`).
- **Foundation Model**: Google DeepMind — [`google/cellgemma-e4b`](https://huggingface.co/google/cellgemma-e4b).
- **Related Repo**: [`syntechkorea/cart-vs-cellgemma`](https://github.com/syntechkorea/cart-vs-cellgemma) (CRISPR KO & Cytokine Engineering Virtual Screen).
- **Author**: **구태우** ([@syntechkorea](https://github.com/syntechkorea)) — 가설 설계, RDKit SMILES 기반 로컬 CellGemma 약물 추론 파이프라인 구축, 농도-반응 및 Pareto Trade-Off 분석
