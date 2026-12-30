"""Build reproducible two-column English and Korean Preprint PDF manuscripts.

Clean editorial two-column typography with embedded crisp SVG vector figures.
and formal Korean biomedical academic journals:
  - Pure white paper aesthetic: NO grey boxes, NO colored callout bars, NO figure borders,
    NO pastel table row shading, NO inline grey markdown code pills.
  - Classic academic Booktabs three-line tables (top/mid/bottom rules only).
  - Authentic journal typography:
      * English: Georgia / Times serif body + Helvetica Neue bold black headings & captions.
      * Korean: Nanum Myeongjo (나눔명조) serif body + Apple SD Gothic Neo bold headings & captions,
        with Korean syllable-level justification (`word-break: normal; line-break: strict`)
        so narrow two-column lines never exhibit stretched "river" word spacing.
  - Strictly clean paragraph breaks before full-width figures/tables (no mid-sentence jumps).
"""

from __future__ import annotations

import base64
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "manuscript"
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def img_data_uri(rel_path: str) -> str:
    p = ROOT / rel_path
    ext = p.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def inline_svg(rel_path: str, prefix: str, css_class: str = "vec-fig") -> str:
    """Load matplotlib SVG, namespace all internal IDs to prevent collisions, and return inline <svg>."""
    raw = (ROOT / rel_path).read_text(encoding="utf-8")
    raw = re.sub(r"<\?xml[^>]*\?>", "", raw)
    raw = re.sub(r"<!DOCTYPE[^>]*>", "", raw).strip()
    # Namespace id="..." and references url(#...) / xlink:href="#..." / href="#..."
    raw = re.sub(r'\bid="([^"]+)"', rf'id="{prefix}_\1"', raw)
    raw = re.sub(r'url\(#([^)]+)\)', rf'url(#{prefix}_\1)', raw)
    raw = re.sub(r'(xlink:href|href)="#([^"]+)"', rf'\1="#{prefix}_\2"', raw)
    # Remove fixed pt width/height on root <svg> so CSS scales crisply to column width via viewBox
    def _clean_svg_tag(m: re.Match) -> str:
        tag = m.group(0)
        tag = re.sub(r'\s+(width|height)="[^"]+"', "", tag)
        return tag.replace("<svg", f'<svg class="{css_class}"', 1)
    raw = re.sub(r"<svg\b[^>]*>", _clean_svg_tag, raw, count=1)
    return raw


SHARED_CSS = """
@page {
  size: A4;
  margin: 16mm 15mm 18mm 15mm;
  @top-left {
    content: "Article";
    font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
    font-size: 7.2pt;
    font-weight: 700;
    color: #111111;
  }
  @top-right {
    content: "Koo, T.  |  Preprint (2026)";
    font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
    font-size: 6.8pt;
    color: #555555;
  }
  @bottom-left {
    content: none;
  }
  @bottom-right {
    content: counter(page);
    font-family: "Helvetica Neue", Arial, sans-serif;
    font-size: 7.4pt;
    font-weight: 600;
    color: #111111;
  }
}
@page :first {
  margin-top: 14mm;
  @top-left { content: none; }
  @top-right { content: none; }
}

* { box-sizing: border-box; }
body {
  margin: 0;
  background: #ffffff;
  color: #111111;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}
body.en {
  font-family: "Georgia", "Times New Roman", "Times", serif;
  font-size: 8.35pt;
  line-height: 1.44;
  hyphens: auto;
}
body.kr {
  font-family: "Nanum Myeongjo", "AppleMyungjo", "Georgia", serif;
  font-size: 8.1pt;
  line-height: 1.49;
  word-break: normal;
  overflow-wrap: break-word;
  line-break: strict;
}

/* Authentic Nature Article Header */
.article-bar {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  border-top: 2.2pt solid #111111;
  border-bottom: 0.5pt solid #999999;
  padding: 4pt 0 4.5pt 0;
  margin-bottom: 11pt;
  font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
}
.article-bar .art-type {
  font-size: 9.5pt;
  font-weight: 700;
  color: #111111;
  letter-spacing: -0.01em;
}
.article-bar .art-meta {
  font-size: 7.2pt;
  color: #555555;
}

h1.title {
  font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
  font-size: 16.2pt;
  line-height: 1.22;
  font-weight: 700;
  color: #000000;
  margin: 0 0 8pt 0;
  letter-spacing: -0.015em;
}
body.kr h1.title {
  font-size: 14.8pt;
  line-height: 1.32;
  letter-spacing: -0.02em;
}

.authors {
  font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
  font-size: 9.2pt;
  font-weight: 600;
  color: #111111;
  margin-bottom: 2.5pt;
}
.authors .orcid {
  font-size: 7.2pt;
  font-weight: 400;
  color: #444444;
  margin-left: 6pt;
  text-decoration: none;
}
.authors .orcid-dot {
  display: inline-block;
  width: 6.5pt;
  height: 6.5pt;
  border-radius: 50%;
  background: #a6ce39;
  color: #ffffff;
  font-size: 4.8pt;
  font-weight: 700;
  line-height: 6.5pt;
  text-align: center;
  vertical-align: 0.6pt;
  margin-right: 2.5pt;
}
.affiliations {
  font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
  font-size: 7.4pt;
  color: #333333;
  margin-bottom: 9pt;
  line-height: 1.4;
}

/* Authentic Nature Abstract: bold/medium lead summary separated by thin black rules, NO colored box */
.abstract {
  border-top: 0.6pt solid #111111;
  border-bottom: 0.6pt solid #111111;
  padding: 7.5pt 0 8pt 0;
  margin-bottom: 10pt;
}
.abstract p {
  margin: 0;
  text-align: justify;
  color: #111111;
}
body.en .abstract p {
  font-family: "Georgia", "Times New Roman", serif;
  font-size: 8.45pt;
  font-weight: 700;
  line-height: 1.45;
}
body.kr .abstract p {
  font-family: "Nanum Myeongjo", "AppleMyungjo", serif;
  font-size: 8.1pt;
  font-weight: 400;
  line-height: 1.52;
}
.abstract .abs-head {
  font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
  font-size: 7.6pt;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: #111111;
  margin-bottom: 3.5pt;
}

/* Two-column journal body */
.two-col {
  column-count: 2;
  column-gap: 6.4mm;
  text-align: justify;
  margin-bottom: 8pt;
  orphans: 3;
  widows: 3;
}
.two-col p {
  margin: 0 0 4.5pt 0;
  text-indent: 0;
}
.two-col p + p {
  text-indent: 10pt;
}
body.kr .two-col p + p {
  text-indent: 9pt;
}

/* Nature-style Black Sans-Serif Headings (no colored accents) */
h2 {
  font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
  font-size: 10.2pt;
  font-weight: 700;
  color: #000000;
  margin: 8pt 0 4pt 0;
  break-after: avoid;
  page-break-after: avoid;
}
h3 {
  font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
  font-size: 8.6pt;
  font-weight: 700;
  color: #111111;
  margin: 6.5pt 0 2.5pt 0;
  break-after: avoid;
  page-break-after: avoid;
}

/* Pure white figures — NO box borders */
figure.full-fig {
  margin: 8pt 0 9pt 0;
  padding: 0;
  background: #ffffff;
  break-inside: avoid;
  page-break-inside: avoid;
}
figure.full-fig img,
figure.full-fig svg.vec-fig {
  display: block;
  width: 100%;
  height: auto;
  max-height: 98mm;
  object-fit: contain;
  margin: 0 auto 4.5pt auto;
}
figure.full-fig.compact img,
figure.full-fig.compact svg.vec-fig {
  max-height: 71mm;
}
figure.full-fig.hero img {
  max-height: 75mm;
}
figcaption {
  font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
  font-size: 7.25pt;
  line-height: 1.42;
  color: #222222;
  text-align: justify;
  border-bottom: 0.4pt solid #cccccc;
  padding-bottom: 5pt;
}
figcaption strong.fig-id {
  color: #000000;
  font-weight: 700;
}

/* Classic Academic Booktabs Three-Line Tables — NO pastel fills */
.table-wrap {
  margin: 8pt 0 9pt 0;
  break-inside: avoid;
  page-break-inside: avoid;
}
.table-caption {
  font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
  font-size: 7.6pt;
  font-weight: 700;
  color: #000000;
  margin-bottom: 3.5pt;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
  font-size: 7.0pt;
  line-height: 1.34;
}
thead th {
  border-top: 1.1pt solid #000000;
  border-bottom: 0.6pt solid #000000;
  padding: 3.5pt 4pt;
  text-align: left;
  font-weight: 700;
  background: #ffffff;
  color: #000000;
}
thead th.num, tbody td.num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}
thead th.ctr, tbody td.ctr {
  text-align: center;
}
tbody td {
  padding: 2.7pt 4pt;
  border-bottom: none;
  color: #111111;
}
tbody tr.group-sep td {
  border-top: 0.4pt solid #bbbbbb;
}
tbody tr.emph td {
  font-weight: 700;
}
tbody tr:last-child td {
  border-bottom: 1.0pt solid #000000;
}
.table-note {
  font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
  font-size: 6.6pt;
  color: #444444;
  margin-top: 3pt;
  line-height: 1.38;
  text-align: justify;
}

/* Methods section separator (authentic Nature style) */
.methods-sep {
  border-top: 1.1pt solid #000000;
  padding-top: 5pt;
  margin-top: 8pt;
}
.methods-sep .two-col {
  font-size: 7.75pt;
  line-height: 1.42;
  overflow-wrap: anywhere;
}
body.kr .methods-sep .two-col {
  font-size: 7.55pt;
  line-height: 1.46;
  overflow-wrap: anywhere;
}

/* References */
.refs-section {
  margin-top: 7pt;
  border-top: 0.8pt solid #000000;
  padding-top: 5pt;
}
.refs-section h2 {
  margin: 0 0 4pt 0;
  font-size: 9.4pt;
}
ol.refs {
  column-count: 2;
  column-gap: 6mm;
  padding-left: 13pt;
  margin: 0;
  font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
  font-size: 6.45pt;
  line-height: 1.34;
  color: #222222;
}
ol.refs li {
  margin-bottom: 2pt;
  break-inside: avoid;
}
.page-break {
  page-break-before: always;
  break-before: page;
}
"""


def build_english_html(imgs: dict[str, str]) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Multi-scale in silico discovery of pharmacological partial-reprogramming regimens for exhausted CAR-T cells</title>
<style>{SHARED_CSS}</style>
</head>
<body class="en">

<div class="article-bar">
  <span class="art-type">Article</span>
  <span class="art-meta">Preprint &nbsp;·&nbsp; Computational Immuno-Oncology &nbsp;·&nbsp; December 2026</span>
</div>

<h1 class="title">Multi-scale in silico discovery of pharmacological partial-reprogramming regimens for exhausted human CAR-T cells</h1>

<div class="authors">Taewoo Koo<sup>1</sup><a class="orcid" href="https://orcid.org/0009-0003-7651-2539"><span class="orcid-dot">iD</span>0009-0003-7651-2539</a></div>
<div class="affiliations">
  <sup>1</sup>Independent Researcher, Busan, Republic of Korea.
</div>

<div class="abstract">
  <p>T-cell exhaustion limits durable clinical responses to chimeric antigen receptor (CAR) T-cell therapy, whereas permanent genome editing imposes safety and manufacturing barriers across <em>ex vivo</em> and <em>in vivo</em> platforms. Recent work in the hydrozoan <em>Turritopsis dohrnii</em> showed that RAS/PI3K–AKT attenuation, Wnt-associated renewal, and histone deacetylase inhibition (vorinostat) converge on conserved FoxO signaling to reverse differentiated cell states. Here we integrate 3D structural kinase–substrate phosphorylation mapping (AlphaFold Kinome; 214 phosphosites across 12 CAR-T regulators) with single-cell-derived virtual perturbation modeling (CellGemma; 211 local perturbations across two independent clinical CD19 CAR-T cohorts totaling 38 patients and 131,590 quality-controlled cells: GSE151511 [axi-cel] and GSE197268 [axi-cel CD28z and tisa-cel 4-1BBz]) to identify reversible partial-reprogramming regimens. Whereas single-agent screens did not surpass an empirical null of 20 unrelated FDA-approved drugs (<em>P</em>&nbsp;=&nbsp;0.347), multi-replicate validation (<em>n</em>&nbsp;=&nbsp;5 across 11 regimens) showed that AlphaFold-Kinome-guided sequential PI3K&delta;&nbsp;&rarr;&nbsp;GSK3&beta; inhibition (idelalisib&nbsp;&rarr;&nbsp;CHIR-99021, targeting FOXO1 T24/S256/S319 AKT sites and the adjacent S325 GSK3&beta; lock; score&nbsp;=&nbsp;0.51) ranked first overall on clinical reversal cosine (+0.1264&nbsp;&plusmn;&nbsp;0.0415 versus null +0.0596&nbsp;&plusmn;&nbsp;0.0441; Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.0077, FDR <em>q</em>&nbsp;=&nbsp;0.085; residual-only 10,000-permutation <em>P</em>&nbsp;=&nbsp;0.0010), followed by idelalisib&nbsp;+&nbsp;vorinostat (+0.1048, <em>P</em>&nbsp;=&nbsp;0.0176) and PI3K&delta;&nbsp;&rarr;&nbsp;CK2 inhibition (idelalisib&nbsp;&rarr;&nbsp;silmitasertib, +0.1016, <em>P</em>&nbsp;=&nbsp;0.0301; CK2&alpha; hub score 0.68–0.73 on HDAC1/2/3). Forward sequential idelalisib&nbsp;&rarr;&nbsp;vorinostat achieved strict FDR significance on decoder-free Stage 1 concordance (+38.8&nbsp;&plusmn;&nbsp;15.7; <em>P</em>&nbsp;=&nbsp;0.0024, <em>q</em>&nbsp;=&nbsp;0.026) and outperformed its reverse order (<em>d</em>&nbsp;=&nbsp;1.76, Welch <em>P</em>&nbsp;=&nbsp;0.0119). In leak-free ablation benchmarks, composite CellGemma scoring achieved AUROC&nbsp;=&nbsp;0.810 (regimen-level, <em>P</em>&nbsp;=&nbsp;0.0176) and 0.772 (individual runs, <em>P</em>&nbsp;=&nbsp;0.0010) versus 0.500 for the tahoe mean-shift baseline. Notably, while pooling heterogeneous CD28z and 4-1BBz products confounded bulk external evaluation, product-stratified multi-replicate (<em>n</em>&nbsp;=&nbsp;5) validation on GSE197268 confirmed that idelalisib&nbsp;&rarr;&nbsp;CHIR-99021 strongly outperformed aspirin in axi-cel CD28z (+0.1904&nbsp;&plusmn;&nbsp;0.0594 versus +0.0329&nbsp;&plusmn;&nbsp;0.0318; <em>d</em>&nbsp;=&nbsp;3.31, Welch <em>P</em>&nbsp;=&nbsp;0.0009, residual <em>P</em><sub>perm</sub>&nbsp;=&nbsp;0.0001) and maintained 5/5 positive reversal in tisa-cel 4-1BBz (+0.1044&nbsp;&plusmn;&nbsp;0.0809, <em>d</em>&nbsp;=&nbsp;0.91, residual <em>P</em><sub>perm</sub>&nbsp;=&nbsp;0.0015), prioritizing PI3K&delta;-primed sequential regimens for experimental validation.</p>
</div>

<figure class="full-fig hero">
  <img src="{imgs['ga']}" alt="Graphical Abstract">
  <figcaption><strong class="fig-id">Graphical overview | Conserved rejuvenation circuitry linking <em>Turritopsis dohrnii</em> life-cycle reversal to human CAR-T reprogramming.</strong> RAS/PI3K–AKT attenuation, Wnt/GSK3&beta; modulation, and epigenetic remodeling converge on FOXO1-regulated memory maintenance across hydrozoan reversal (<em>Cell</em>, 2026) and human CAR-T cells (<em>Nature</em>, 2024). AlphaFold Kinome (3D phosphorylation signaling) and CellGemma (single-cell transcriptional perturbation) were coupled on clinical PD/NR CAR-T profiles (GSE151511 and GSE197268).</figcaption>
</figure>

<div class="two-col">
  <p>Autologous CD19-directed CAR-T cell therapies induce high initial response rates in relapsed or refractory B-cell malignancies, yet long-term remission is frequently restricted by T-cell exhaustion, attrition of stem-like memory subsets, and complex <em>ex vivo</em> manufacturing<sup>1,2</sup>. Single-cell transcriptomic profiling of clinical CAR-T infusion products demonstrated that complete response (CR) is associated with memory-associated genes (<em>TCF7</em>, <em>CCR7</em>, <em>IL7R</em>, <em>FOXO1</em>), whereas progressive disease (PD) is enriched for terminal dysfunction and exhaustion programs<sup>1</sup>. As <em>in vivo</em> CAR-T delivery platforms advance to reduce manufacturing cost and turnaround time, therapeutic strategies must reprogram heterogeneous, pre-exhausted endogenous T cells without <em>ex vivo</em> sorting.</p>
  <p>Genetic ablation of exhaustion-associated regulators—including <em>PRDM1</em>, <em>NR4A3</em>, <em>EGR2</em>, and <em>TET2</em>—or ectopic expression of the memory master regulator <em>FOXO1</em> improves CAR-T persistence in preclinical models<sup>2–5,14</sup>. However, permanent genome editing entails chromosomal translocation risks and additional regulatory oversight. Pharmacological modulation offers a reversible alternative: transient PI3K&delta;/&gamma;, AKT, or MEK inhibition during <em>ex vivo</em> expansion enriches stem-cell memory T cells (T<sub>SCM</sub>)<sup>6–10</sup>, and transient rest promotes epigenetic remodeling of exhausted CAR-T cells<sup>11</sup>. Because the combinatorial space of compounds, doses, and dosing orders exceeds practical wet-lab throughput, computational prioritization is needed before experimental testing.</p>
  <p>Recent comparative biology provides a mechanistic framework for multi-axis reprogramming. Grigorenko, Rogaev and colleagues<sup>12</sup> reported that life-cycle reversal in the hydrozoan <em>Turritopsis dohrnii</em>—which exhibits genomic expansion of Wnt and RAS signaling families—is induced by pharmacological inhibition of RAS/PI3K–AKT signaling together with histone deacetylase inhibition (vorinostat/SAHA), activating an evolutionarily conserved FoxO transcriptional program. In human T cells, persistent antigen receptor signaling hyperactivates PI3K–AKT, driving FOXO1 phosphorylation, nuclear export, and loss of memory maintenance, whereas restrictive chromatin architecture stabilizes terminal exhaustion<sup>2,11</sup>. Unlike whole-organism dedifferentiation in hydrozoans, CAR-T engineering requires partial reprogramming that restores memory circuitry while retaining T-cell identity and cytotoxicity (<em>GZMB</em>, <em>PRF1</em>, <em>IFNG</em>).</p>
  <p>Because transcriptional foundation models cannot directly observe post-translational phosphorylation switches such as FOXO1 nuclear export or HDAC enzymatic activation, we coupled two complementary frameworks: CellGemma (google/cellgemma-e4b)<sup>13</sup> for single-cell-derived transcriptional perturbation prediction (211 local runs across GSE151511<sup>1</sup> and GSE197268<sup>16</sup>) and AlphaFold Kinome<sup>15</sup> for structure-based 3D kinase–substrate phosphorylation mapping (214 phosphosites across 12 CAR-T regulators).</p>
</div>

<div class="two-col">
  <h2>Non-monotonic dose windows and trade-offs</h2>
  <p>We processed clinical anti-CD19 CAR-T infusion-product single-cell RNA-sequencing profiles from GSE151511<sup>1</sup> (32,460 quality-controlled cells from four CR patients [ac05, ac08, ac09, ac12] and four PD patients [ac03, ac04, ac11, ac22]) aligned to 18,238 protein-coding genes. Consistent with the original clinical report, CR infusion products displayed higher baseline Stemness/Memory scores (0.5774 versus 0.4393; &Delta;&nbsp;=&nbsp;+0.1381) and lower Exhaustion scores (0.2971 versus 0.3739; &Delta;&nbsp;=&nbsp;&minus;0.0767) than PD products, defining the clinical reversal vector (&Delta;<sub>clinical</sub>&nbsp;=&nbsp;CR&nbsp;&minus;&nbsp;PD).</p>
  <p>We initially screened 18 conditions spanning nine RDKit-canonicalized small molecules across RAS–MAPK inhibition (trametinib, lonafarnib), PI3K–AKT–mTOR inhibition (idelalisib, MK-2206, ipatasertib, sirolimus), and epigenetic remodeling (vorinostat, entinostat, decitabine), alongside three dual signaling-plus-vorinostat combinations (Table 1). Dose sweeps (0.1, 1.0, and 5.0&nbsp;&mu;M) revealed non-monotonic responses for vorinostat (Fig. 1): clinical reversal cosine peaked at 1.0&nbsp;&mu;M (+0.0919; &Delta;Memory&nbsp;=&nbsp;+0.0244) and collapsed at 5.0&nbsp;&mu;M (+0.0443; &Delta;Memory&nbsp;=&nbsp;&minus;0.0224; &Delta;Exhaustion&nbsp;=&nbsp;+0.0457). MK-2206 likewise achieved its strongest clinical alignment at 0.1&nbsp;&mu;M (cosine&nbsp;=&nbsp;+0.0962; Stage 1 net&nbsp;=&nbsp;+27), whereas higher doses (1.0–5.0&nbsp;&mu;M) induced heat-shock stress transcripts (<em>HSPA1A</em>, <em>HSPA6</em>, <em>DNAJB1</em>).</p>
  <p>Projecting all 18 perturbations onto the memory–cytotoxicity plane (Fig. 2) separated compound classes. Selective class I HDAC1/3 inhibition with entinostat (1.0&nbsp;&mu;M) produced the largest single-agent memory gain (&Delta;Memory&nbsp;=&nbsp;+0.0303) without elevating exhaustion markers (&Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0001), whereas pan-HDAC inhibition with vorinostat increased exhaustion (+0.0182). Ipatasertib (1.0&nbsp;&mu;M) showed the largest exhaustion reduction (&minus;0.0128) paired with effector gene enrichment (&Delta;Cytotoxicity&nbsp;=&nbsp;+0.1111; top genes <em>GZMH</em>, <em>CD8B</em>, and <em>GZMK</em>).</p>
</div>

<figure class="full-fig compact">
  {imgs['fig1']}
  <figcaption><strong class="fig-id">Fig. 1 | Non-monotonic dose-response profiles on clinical PD CAR-T transcriptomes.</strong> Predicted responses across 0.1, 1.0, and 5.0&nbsp;&mu;M for vorinostat (SAHA), MK-2206, and trametinib via CellGemma Stage 1 and the tahoe Stage 2 decoder. Vorinostat exhibits an inverted-U memory response peaking at 1.0&nbsp;&mu;M (&Delta;Memory&nbsp;=&nbsp;+0.0244) and collapsing at 5.0&nbsp;&mu;M (&Delta;Memory&nbsp;=&nbsp;&minus;0.0224).</figcaption>
</figure>

<figure class="full-fig compact">
  {imgs['fig2']}
  <figcaption><strong class="fig-id">Fig. 2 | Memory restoration versus cytotoxicity preservation across the initial 18-condition screen.</strong> Regimens are plotted by predicted effector preservation (&Delta;Cytotoxicity, horizontal axis) against net rejuvenation (&Delta;Memory&nbsp;&minus;&nbsp;&Delta;Exhaustion, vertical axis). Idelalisib&nbsp;+&nbsp;vorinostat, entinostat, and ipatasertib occupy distinct regions of the favorable Pareto frontier.</figcaption>
</figure>

<div class="table-wrap">
  <div class="table-caption">Table 1 | Initial 18-condition CellGemma small-molecule screen on clinical PD CAR-T profiles (GSE151511)</div>
  <table>
    <thead>
      <tr>
        <th class="ctr">Rank</th>
        <th>Regimen (Concentration)</th>
        <th>Target Class</th>
        <th class="num">Clinical Cosine</th>
        <th class="num">&Delta; Memory</th>
        <th class="num">&Delta; Exhaustion</th>
        <th class="num">&Delta; Cytotoxicity</th>
        <th class="num">Stage 1 Net</th>
      </tr>
    </thead>
    <tbody>
      <tr class="emph">
        <td class="ctr">1</td><td>Idelalisib (1 &mu;M) + Vorinostat (0.5 &mu;M)</td><td>PI3K&delta; + HDACi (combo)</td><td class="num">+0.1214</td><td class="num">+0.0563</td><td class="num">+0.0132</td><td class="num">0.0000</td><td class="num">+13</td>
      </tr>
      <tr>
        <td class="ctr">2</td><td>Idelalisib (1.0 &mu;M)</td><td>PI3K&delta; inhibitor</td><td class="num">+0.1152</td><td class="num">+0.0012</td><td class="num">&minus;0.0001</td><td class="num">&minus;0.0076</td><td class="num">+30</td>
      </tr>
      <tr class="emph">
        <td class="ctr">3</td><td>Trametinib (1 &mu;M) + Vorinostat (0.5 &mu;M)</td><td>MEK1/2 + HDACi (combo)</td><td class="num">+0.1003</td><td class="num">+0.0095</td><td class="num">+0.0083</td><td class="num">+0.0204</td><td class="num">+35</td>
      </tr>
      <tr>
        <td class="ctr">4</td><td>MK-2206 (0.1 &mu;M)</td><td>AKT inhibitor (low dose)</td><td class="num">+0.0962</td><td class="num">0.0000</td><td class="num">+0.0091</td><td class="num">+0.0307</td><td class="num">+27</td>
      </tr>
      <tr>
        <td class="ctr">5</td><td>Vorinostat / SAHA (1.0 &mu;M)</td><td>Pan-HDAC inhibitor</td><td class="num">+0.0919</td><td class="num">+0.0244</td><td class="num">+0.0182</td><td class="num">+0.0003</td><td class="num">&minus;19</td>
      </tr>
      <tr>
        <td class="ctr">6</td><td>Decitabine (1.0 &mu;M)</td><td>DNMT inhibitor</td><td class="num">+0.0918</td><td class="num">&minus;0.0040</td><td class="num">&minus;0.0055</td><td class="num">&minus;0.0084</td><td class="num">+18</td>
      </tr>
      <tr>
        <td class="ctr">7</td><td>Sirolimus / Rapamycin (1.0 &mu;M)</td><td>mTORC1 inhibitor</td><td class="num">+0.0888</td><td class="num">0.0000</td><td class="num">+0.0389</td><td class="num">+0.0804</td><td class="num">+3</td>
      </tr>
      <tr class="emph">
        <td class="ctr">8</td><td>MK-2206 (1 &mu;M) + Vorinostat (0.5 &mu;M)</td><td>AKT + HDACi (combo)</td><td class="num">+0.0779</td><td class="num">0.0000</td><td class="num">+0.0038</td><td class="num">+0.0154</td><td class="num">+42</td>
      </tr>
      <tr>
        <td class="ctr">9</td><td>Entinostat (1.0 &mu;M)</td><td>Selective HDAC1/3i</td><td class="num">+0.0756</td><td class="num">+0.0303</td><td class="num">&minus;0.0001</td><td class="num">&minus;0.0122</td><td class="num">+8</td>
      </tr>
      <tr>
        <td class="ctr">10</td><td>Ipatasertib (1.0 &mu;M)</td><td>AKT inhibitor</td><td class="num">+0.0205</td><td class="num">0.0000</td><td class="num">&minus;0.0128</td><td class="num">+0.1111</td><td class="num">+11</td>
      </tr>
      <tr class="group-sep">
        <td class="ctr">&mdash;</td><td><em>Tahoe mean-shift baseline</em></td><td><em>Dataset average shift</em></td><td class="num"><em>+0.0458</em></td><td class="num"><em>0.0000</em></td><td class="num"><em>&minus;0.0001</em></td><td class="num"><em>0.0000</em></td><td class="num"><em>0</em></td>
      </tr>
    </tbody>
  </table>
  <div class="table-note">Ordered by Stage 2 clinical reversal cosine across the top 500 clinical CR&minus;PD differentially expressed genes. Zero values in &Delta;Memory reflect Stage 1 sparsity when none of the nine curated T-cell memory genes appear among emitted residual tokens under the cancer-cell-line tahoe decoder.</div>
</div>

<div class="two-col">
  <h2>Dual-axis synergy and FOXO1-target activation</h2>
  <p>Pairing signaling inhibition (1.0&nbsp;&mu;M) with low-dose vorinostat (0.5&nbsp;&mu;M) elevated global clinical alignment relative to monotherapy (Fig. 3, Fig. 4). In the initial screen, idelalisib&nbsp;+&nbsp;vorinostat ranked first in clinical reversal cosine (+0.1214 versus +0.0458 for the tahoe baseline) and achieved a 2.2-fold super-additive memory increase (&Delta;Memory&nbsp;=&nbsp;+0.0563 versus additive expectation +0.0256) without loss of cytotoxicity (0.0000). On decoder-independent Stage 1 concordance, MK-2206&nbsp;+&nbsp;vorinostat (+42) and trametinib&nbsp;+&nbsp;vorinostat (+35) ranked first and second overall.</p>
  <p>Inspection of individual Stage 1 residual tokens confirmed activation of canonical FOXO1-regulated memory genes. Under idelalisib&nbsp;+&nbsp;vorinostat, <em>CCR7</em> (rank #1 of 18,238 genes), <em>IL7R</em> (#4), and <em>CXCR4</em> (#6) were among the top upregulated transcripts, whereas <em>FOXO1</em> mRNA itself changed minimally (+0.0058). This matches post-translational regulation in which PI3K–AKT blockade stabilizes nuclear FOXO1 protein rather than elevating <em>FOXO1</em> transcription<sup>2,8</sup>. Under MK-2206&nbsp;+&nbsp;vorinostat, the tissue-resident memory transcription factor <em>ZNF683</em> (HOBIT) ranked second overall<sup>5</sup>.</p>
</div>

<figure class="full-fig compact">
  {imgs['fig3']}
  <figcaption><strong class="fig-id">Fig. 3 | Dual-axis signaling and epigenetic synergy.</strong> <strong>a</strong>, Observed dual-drug &Delta;Memory compared with the additive sum of monotherapies in the initial screen for idelalisib&nbsp;+&nbsp;vorinostat. <strong>b</strong>, Decoder-independent Stage 1 clinical concordance for single signaling inhibitors versus dual regimens paired with 0.5&nbsp;&mu;M vorinostat.</figcaption>
</figure>

<figure class="full-fig compact">
  {imgs['fig4']}
  <figcaption><strong class="fig-id">Fig. 4 | Concordance between Stage 2 clinical reversal cosine and Stage 1 discrete rank alignment.</strong> Top-10 regimens ranked by continuous Stage 2 cosine similarity (left) and decoder-independent Stage 1 net concordance (right), colored by pathway class.</figcaption>
</figure>

<div class="two-col">
  <h2>Null calibration, replicates, and patient generalizability</h2>
  <p>Because CellGemma generates residual gene tokens stochastically (temperature&nbsp;=&nbsp;0.7), single runs are sensitive to sampling variance and background drift. We therefore evaluated <em>n</em>&nbsp;=&nbsp;5 independent replicates for three pivotal conditions (idelalisib&nbsp;+&nbsp;vorinostat, single-agent idelalisib 1.0&nbsp;&mu;M, and high-dose vorinostat 5.0&nbsp;&mu;M; Fig. 5) and built an empirical negative-control null from 20 unrelated FDA-approved small molecules at 1.0&nbsp;&mu;M (Methods; Fig. 6a).</p>
  <p>The 20-drug negative-control panel exhibited a non-zero baseline shift (clinical reversal cosine&nbsp;=&nbsp;+0.0596&nbsp;&plusmn;&nbsp;0.0441, median&nbsp;=&nbsp;+0.0574; Stage 1 net&nbsp;=&nbsp;+7.3&nbsp;&plusmn;&nbsp;17.5; median Fisher's exact odds ratio&nbsp;=&nbsp;1.00; Table 2). The uncalibrated 18-condition screen as a group did not significantly exceed this null (Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.347), demonstrating the necessity of null calibration. By contrast, the <em>n</em>&nbsp;=&nbsp;5 replicates of idelalisib&nbsp;+&nbsp;vorinostat yielded positive reversal in 5/5 runs and significantly outperformed the 20-drug null on both clinical cosine (+0.1048&nbsp;&plusmn;&nbsp;0.0330; Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.0176) and Stage 1 concordance (+21.0&nbsp;&plusmn;&nbsp;8.9; <em>P</em>&nbsp;=&nbsp;0.0446). Across replicates, idelalisib&nbsp;+&nbsp;vorinostat also exceeded vorinostat 5.0&nbsp;&mu;M on cosine (Welch <em>P</em>&nbsp;=&nbsp;0.0038) and single-agent idelalisib on Stage 1 concordance (Welch <em>P</em>&nbsp;=&nbsp;0.0060). Conversely, the narrow 9-gene Stage 2 &Delta;Memory average varied across replicates (&minus;0.0013&nbsp;&plusmn;&nbsp;0.0050) due to sparse lymphocyte marker emission under the cancer-cell-line tahoe decoder.</p>
  <p>To assess inter-patient generalizability, we applied five regimens—including patient-matched aspirin (1.0&nbsp;&mu;M) as an internal negative control—independently to each of the four PD patients (ac03, ac04, ac11, ac22) and scored outputs against leave-one-patient-out (LOPO) clinical vectors (Fig. 6b; Table 2). Trametinib&nbsp;+&nbsp;vorinostat achieved positive LOPO reversal in 4/4 patients on both cosine (+0.0596&nbsp;&plusmn;&nbsp;0.0161; individual target cosine +0.1264&nbsp;&plusmn;&nbsp;0.0783) and Stage 1 concordance (+33.8&nbsp;&plusmn;&nbsp;23.8 versus aspirin &minus;25.8&nbsp;&plusmn;&nbsp;36.5; paired <em>t</em>-test <em>P</em>&nbsp;=&nbsp;0.0165), and idelalisib&nbsp;+&nbsp;vorinostat produced positive LOPO cosine in 4/4 patients (+0.0558&nbsp;&plusmn;&nbsp;0.0380). Single-agent idelalisib also exceeded aspirin on LOPO cosine (<em>P</em>&nbsp;=&nbsp;0.0268) and Stage 1 concordance (<em>P</em>&nbsp;=&nbsp;0.0454), whereas single-agent entinostat exhibited large inter-patient variance (2/4 positive; <em>P</em>&nbsp;=&nbsp;0.598).</p>
  <p>Because concatenating two drugs in a single prompt lies outside the single-drug training distribution of tahoe, we performed strictly in-distribution sequential two-step single-drug inference (Drug A alone &rarr; predicted state &rarr; Drug B alone; Fig. 6c; Table 3). Priming with PI3K&delta; inhibition before HDAC inhibition (idelalisib 1.0&nbsp;&mu;M&nbsp;&rarr;&nbsp;vorinostat 0.5&nbsp;&mu;M) achieved cumulative cosine +0.0855, Stage 1 concordance +33, and &Delta;Memory +0.0355, whereas reversing the order (vorinostat&nbsp;&rarr;&nbsp;idelalisib) reduced memory induction 6.7-fold (+0.0053) and inverted Stage 1 concordance (&minus;6). Substituting selective HDAC1/3i entinostat produced the highest &Delta;Memory across all 100 runs under sequential idelalisib&nbsp;&rarr;&nbsp;entinostat (+0.0662, &Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0003) and the highest clinical cosine under co-prompt idelalisib&nbsp;+&nbsp;entinostat (+0.1287, 2.16-fold above null).</p>
</div>

<figure class="full-fig compact">
  {imgs['fig5']}
  <figcaption><strong class="fig-id">Fig. 5 | Replicate reproducibility across five independent stochastic runs (<em>n</em>&nbsp;=&nbsp;5, mean&nbsp;&plusmn;&nbsp;s.d.).</strong> <strong>a</strong>, Clinical reversal cosine for idelalisib&nbsp;+&nbsp;vorinostat (+0.1048&nbsp;&plusmn;&nbsp;0.0330) compared with single-agent idelalisib and vorinostat 5.0&nbsp;&mu;M (+0.0233&nbsp;&plusmn;&nbsp;0.0307; Welch <em>t</em>-test <em>P</em>&nbsp;=&nbsp;0.0038). <strong>b</strong>, Decoder-independent Stage 1 net concordance for idelalisib&nbsp;+&nbsp;vorinostat (+21.0&nbsp;&plusmn;&nbsp;8.9) versus single-agent idelalisib (&minus;3.6&nbsp;&plusmn;&nbsp;11.5; Welch <em>P</em>&nbsp;=&nbsp;0.0060).</figcaption>
</figure>

<div class="table-wrap">
  <div class="table-caption">Table 2 | Empirical 20-drug negative-control null calibration and leave-one-patient-out (LOPO) generalizability</div>
  <table>
    <thead>
      <tr>
        <th>Validation Module / Condition</th>
        <th class="ctr">Sample (<em>n</em>)</th>
        <th class="num">Clinical Cosine (Mean &plusmn; SD)</th>
        <th class="num">Stage 1 Net (Mean &plusmn; SD)</th>
        <th class="ctr">Positive Rate</th>
        <th class="num">Statistical Test</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>Module A: Negative-control null (20 FDA drugs, 1 &mu;M)</td><td class="ctr">20 drugs</td><td class="num">+0.0596 &plusmn; 0.0441</td><td class="num">+7.3 &plusmn; 17.5</td><td class="ctr">12/20 (Stage 1)</td><td class="num">Null reference</td>
      </tr>
      <tr>
        <td>Module A: Initial 18-condition screen panel</td><td class="ctr">18 runs</td><td class="num">+0.0628 &plusmn; 0.0389</td><td class="num">+10.7 &plusmn; 19.8*</td><td class="ctr">&mdash;</td><td class="num">Mann–Whitney <em>P</em> = 0.347</td>
      </tr>
      <tr class="emph">
        <td>Module A: Idelalisib + Vorinostat replicates</td><td class="ctr">5 runs</td><td class="num">+0.1048 &plusmn; 0.0330</td><td class="num">+21.0 &plusmn; 8.9</td><td class="ctr">5/5 both</td><td class="num"><em>P</em> = 0.0176 / 0.0446</td>
      </tr>
      <tr class="group-sep emph">
        <td>Module B (LOPO): Trametinib + Vorinostat</td><td class="ctr">4 PD pts</td><td class="num">+0.0596 &plusmn; 0.0161</td><td class="num">+33.8 &plusmn; 23.8</td><td class="ctr">4/4 both</td><td class="num">Paired <em>P</em> = 0.0165 (Stage 1)</td>
      </tr>
      <tr class="emph">
        <td>Module B (LOPO): Idelalisib + Vorinostat</td><td class="ctr">4 PD pts</td><td class="num">+0.0558 &plusmn; 0.0380</td><td class="num">+10.5 &plusmn; 7.9</td><td class="ctr">4/4 cosine</td><td class="num">Paired <em>P</em> = 0.076 (Stage 1)</td>
      </tr>
      <tr>
        <td>Module B (LOPO): Idelalisib (1.0 &mu;M)</td><td class="ctr">4 PD pts</td><td class="num">+0.0534 &plusmn; 0.0704</td><td class="num">+2.5 &plusmn; 23.0</td><td class="ctr">3/4 both</td><td class="num">Paired <em>P</em> = 0.0268 (cosine)</td>
      </tr>
      <tr>
        <td>Module B (LOPO): Entinostat (1.0 &mu;M)</td><td class="ctr">4 PD pts</td><td class="num">&minus;0.0102 &plusmn; 0.0990</td><td class="num">&minus;17.0 &plusmn; 50.4</td><td class="ctr">2/4 both</td><td class="num">Paired <em>P</em> = 0.598</td>
      </tr>
      <tr>
        <td>Module B (LOPO): Aspirin (1.0 &mu;M, negative control)</td><td class="ctr">4 PD pts</td><td class="num">+0.0065 &plusmn; 0.0539</td><td class="num">&minus;25.8 &plusmn; 36.5</td><td class="ctr">1/4 (Stage 1)</td><td class="num">Matched control</td>
      </tr>
    </tbody>
  </table>
  <div class="table-note">Module A compares candidates against 20 unrelated FDA drugs using one-sided Mann–Whitney U tests (*Stage 1 mean across the 15 non-5&nbsp;&mu;M runs). Module B evaluates each PD patient (ac03, ac04, ac11, ac22) against a leave-one-patient-out clinical vector (CR<sub>mean</sub>&nbsp;&minus;&nbsp;PD<sub>other 3</sub>) and compares each regimen against patient-matched aspirin via one-sided paired <em>t</em>-tests.</div>
</div>

<figure class="full-fig">
  {imgs['fig6']}
  <figcaption><strong class="fig-id">Fig. 6 | Empirical null calibration, inter-patient generalizability, and sequential two-step inference.</strong> <strong>a</strong>, Clinical reversal cosine of 20 unrelated FDA-approved small molecules (grey) versus the single-agent panel (blue), <em>n</em>&nbsp;=&nbsp;5 idelalisib&nbsp;+&nbsp;vorinostat replicates (purple; Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.018 on cosine, <em>P</em>&nbsp;=&nbsp;0.045 on Stage 1), and idelalisib&nbsp;+&nbsp;entinostat (orange star, +0.129). <strong>b</strong>, Individual LOPO Stage 1 net concordance across all four PD patients; trametinib&nbsp;+&nbsp;vorinostat is positive in 4/4 patients and exceeds patient-matched aspirin (paired <em>t</em>-test <em>P</em>&nbsp;=&nbsp;0.017). <strong>c</strong>, Sequential two-step single-drug inference showing priming order dependence and zero-exhaustion memory induction under idelalisib&nbsp;&rarr;&nbsp;entinostat.</figcaption>
</figure>

<div class="two-col">
  <h2>AlphaFold Kinome 3D signaling map and closed-loop validation</h2>
  <p>To bridge the post-translational signaling gap that mRNA-only models cannot observe, we queried EMBL-EBI AlphaFold Kinome<sup>15</sup> across 12 core CAR-T memory (FOXO1, TCF7, LEF1, BACH2), epigenetic (HDAC1, HDAC2, HDAC3, TET2), and exhaustion (PRDM1, NR4A3, EGR2, TOX) regulators, retrieving 214 structurally scored serine/threonine phosphosites (11 substrates annotated; EGR2 returned no sites; Fig. 7a).</p>
  <p>On human FOXO1 (UniProt Q12778; 41 sites), AlphaFold Kinome independently recovered all three canonical PI3K–AKT nuclear-export sites at high or very high structural confidence (Fig. 7b): T24 (confidence&nbsp;=&nbsp;3.57; AKT1/2/3 score&nbsp;=&nbsp;0.65, SGK1&nbsp;=&nbsp;0.47), S256 (2.85; AKT1&nbsp;=&nbsp;0.54, SGK1&nbsp;=&nbsp;0.36), and S319 (2.67; AKT1&nbsp;=&nbsp;0.49, SGK1&nbsp;=&nbsp;0.41). Immediately adjacent to S319/S322, AlphaFold Kinome assigned FOXO1 S325 (very high confidence&nbsp;=&nbsp;3.14)—the secondary phosphorylation lock stabilizing cytoplasmic retention—to GSK3B (0.51) and CK1 (CSNK1A1&nbsp;=&nbsp;0.44, CSNK1D&nbsp;=&nbsp;0.43), while AKT1 additionally targeted HDAC1 S409 (0.45).</p>
  <p>Aggregating kinase scores across the 12-substrate network identified casein kinase 2 (CSNK2A1/CK2&alpha;) as the top signaling hub across all human kinases (8/12 substrates, 8 hits&nbsp;&ge;&nbsp;0.50, cumulative score&nbsp;=&nbsp;8.64), directly targeting the C-terminal enzymatic activation sites of all three class I HDACs—HDAC1 S421/S423 (0.73/0.71), HDAC2 S422 (0.73), and HDAC3 S424 (0.68)—together with TOX S220 (0.49) and LEF1 S42 (0.50). CK1 isoforms (CSNK1D/A1/E) converged on HDAC3 S424 (0.60–0.63), TCF7 S37 (0.45–0.49), and FOXO1 S325 (0.40–0.44), whereas JNK1 (MAPK8) targeted NR4A3 T262 (0.52) and PRDM1 S511 (0.40).</p>
  <p>We closed the loop by testing four clinical inhibitors of these structurally nominated kinases in CellGemma (18 initial closed-loop runs): silmitasertib (CK2), CHIR-99021 (GSK3&beta;), umbralisib (dual PI3K&delta;/CK1&epsilon;), and GSK-650394 (SGK1; Fig. 7c; Table 3). All four inhibitors failed as monotherapies to exceed the 20-drug null (silmitasertib <em>n</em>&nbsp;=&nbsp;5 cosine&nbsp;=&nbsp;+0.0037&nbsp;&plusmn;&nbsp;0.0419, Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.988; umbralisib <em>n</em>&nbsp;=&nbsp;5 cosine&nbsp;=&nbsp;+0.0397&nbsp;&plusmn;&nbsp;0.0351, <em>P</em>&nbsp;=&nbsp;0.756; CHIR-99021 cosine&nbsp;=&nbsp;&minus;0.0303). However, sequential PI3K&delta; priming first reproduced the order-dependent synergy observed with HDAC inhibitors: in single-pass screening, sequential idelalisib&nbsp;&rarr;&nbsp;silmitasertib raised clinical alignment from +0.0072 to +0.0984 (Stage 1&nbsp;=&nbsp;+16, &Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0003), and sequential idelalisib&nbsp;&rarr;&nbsp;CHIR-99021 achieved &Delta;Memory&nbsp;=&nbsp;+0.0500 with the largest exhaustion reduction of any combination (&Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0134; net rejuvenation&nbsp;=&nbsp;+0.0634; cumulative cosine&nbsp;=&nbsp;+0.0888), whereas simultaneous co-prompts failed or elevated exhaustion.</p>
</div>

<figure class="full-fig">
  {imgs['fig7']}
  <figcaption><strong class="fig-id">Fig. 7 | Multi-scale AlphaFold Kinome 3D phosphorylation mapping and closed-loop CellGemma validation.</strong> <strong>a</strong>, AlphaFold Kinome score matrix across top kinases and 11 annotated CAR-T regulators, showing CSNK2A1 (CK2&alpha;) spanning HDAC1/2/3 activation switches (0.68–0.73) and TOX S220 (0.49), AKT1/SGK1 on FOXO1, GSK3B on FOXO1 S325, and CK1 on HDAC3/TCF7. <strong>b</strong>, Structural confidence and top predicted kinases across FOXO1 nuclear-export phosphosites (T24, S249, S256, S319–S325). <strong>c</strong>, Closed-loop CellGemma comparison of Kinome-nominated monotherapies (above dashed line) versus PI3K&delta;-primed sequential regimens (below dashed line).</figcaption>
</figure>

<div class="table-wrap">
  <div class="table-caption">Table 3 | Initial sequential two-step single-drug inference and AlphaFold-Kinome closed-loop CellGemma screen</div>
  <table>
    <thead>
      <tr>
        <th>Regimen</th>
        <th class="ctr">Inference Mode</th>
        <th class="num">Cosine</th>
        <th class="num">Stage 1</th>
        <th class="num">&Delta; Memory</th>
        <th class="num">&Delta; Exhaustion</th>
        <th>Mechanistic / Structural Rationale</th>
      </tr>
    </thead>
    <tbody>
      <tr class="emph">
        <td>Idelalisib &rarr; Entinostat</td><td class="ctr">Sequential (2-step)</td><td class="num">+0.0413</td><td class="num">+5</td><td class="num">+0.0662</td><td class="num">&minus;0.0003</td><td>Highest &Delta;Memory across 100 runs; selective HDAC1/3i</td>
      </tr>
      <tr class="emph">
        <td>Idelalisib &rarr; CHIR-99021</td><td class="ctr">Sequential (Kinome)</td><td class="num">+0.0888</td><td class="num">+9</td><td class="num">+0.0500</td><td class="num">&minus;0.0134</td><td>FOXO1 T24/S319 (AKT) + S325 lock &amp; Wnt (GSK3&beta;)</td>
      </tr>
      <tr class="emph">
        <td>Idelalisib &rarr; Silmitasertib</td><td class="ctr">Sequential (Kinome)</td><td class="num">+0.0984</td><td class="num">+16</td><td class="num">+0.0054</td><td class="num">&minus;0.0003</td><td>PI3K&delta; priming + CK2 (#1 HDAC1/2/3 &amp; TOX hub)</td>
      </tr>
      <tr>
        <td>Idelalisib &rarr; Vorinostat</td><td class="ctr">Sequential (2-step)</td><td class="num">+0.0855</td><td class="num">+33</td><td class="num">+0.0355</td><td class="num">+0.0103</td><td>6.7-fold higher &Delta;Memory than reverse order</td>
      </tr>
      <tr>
        <td>Vorinostat &rarr; Idelalisib</td><td class="ctr">Sequential (reverse)</td><td class="num">+0.0975</td><td class="num">&minus;6</td><td class="num">+0.0053</td><td class="num">&minus;0.0006</td><td>Loss of Stage 1 and memory synergy upon reversal</td>
      </tr>
      <tr class="emph">
        <td>Idelalisib + Entinostat</td><td class="ctr">Co-prompt</td><td class="num">+0.1287</td><td class="num">+14</td><td class="num">+0.0096</td><td class="num">+0.0045</td><td>Highest clinical reversal cosine in study (2.16&times; null)</td>
      </tr>
      <tr class="group-sep">
        <td>Silmitasertib (1 &mu;M, <em>n</em> = 5)</td><td class="ctr">Monotherapy (Kinome)</td><td class="num">+0.0037</td><td class="num">&minus;15.8</td><td class="num">+0.0058</td><td class="num">+0.0048</td><td>Fails 20-drug null (Mann–Whitney <em>P</em> = 0.988)</td>
      </tr>
      <tr>
        <td>Umbralisib (1 &mu;M, <em>n</em> = 5)</td><td class="ctr">Monotherapy (Kinome)</td><td class="num">+0.0397</td><td class="num">+3.2</td><td class="num">+0.0041</td><td class="num">+0.0189</td><td>Dual PI3K&delta;/CK1&epsilon; agent fails null (<em>P</em> = 0.756)</td>
      </tr>
    </tbody>
  </table>
</div>

<div class="two-col">
  <h2>Multi-replicate FDR testing, external cohort cross-validation, and ablation benchmarks</h2>
  <p>To exclude single-run stochastic outliers among sequential regimens and test cross-cohort generalizability, we executed 111 additional local CellGemma perturbations (bringing the study total to 211 runs): (i) full <em>n</em>&nbsp;=&nbsp;5 stochastic replicates for all five sequential two-step regimens plus co-prompt idelalisib&nbsp;+&nbsp;entinostat, enabling Benjamini–Hochberg false discovery rate (BH-FDR) control across all 11 <em>n</em>&nbsp;=&nbsp;5-tested regimens (Fig. 8a; Table 4); (ii) independent external clinical cross-validation on GSE197268<sup>16</sup> (Haradhvala et al., 30 primary infusion products totaling 99,130 QC-passing cells across both CD28z axi-cel [<em>n</em>&nbsp;=&nbsp;17] and 4-1BBz tisa-cel [<em>n</em>&nbsp;=&nbsp;13]; Fig. 8b); and (iii) leak-free ablation ROC/AUPRC benchmarks alongside 10,000-iteration gene-label permutation tests isolating residual-only drug signal from the tahoe mean-shift baseline (Fig. 8c).</p>
  <p>Multi-replicate statistical testing cleanly separated durable AlphaFold-Kinome-guided regimens from single-run stochastic spikes (Fig. 8a; Table 4). Across all 11 <em>n</em>&nbsp;=&nbsp;5 regimens on GSE151511, sequential idelalisib&nbsp;&rarr;&nbsp;CHIR-99021 ranked first overall on clinical reversal cosine (+0.1264&nbsp;&plusmn;&nbsp;0.0415; Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.0077, BH-FDR <em>q</em>&nbsp;=&nbsp;0.0845, Cohen's <em>d</em>&nbsp;=&nbsp;1.53; Stage 1&nbsp;=&nbsp;+23.0&nbsp;&plusmn;&nbsp;21.4; &Delta;Memory&nbsp;=&nbsp;+0.0317), followed by idelalisib&nbsp;+&nbsp;vorinostat (+0.1048&nbsp;&plusmn;&nbsp;0.0330; <em>P</em>&nbsp;=&nbsp;0.0176, <em>q</em>&nbsp;=&nbsp;0.0966) and sequential idelalisib&nbsp;&rarr;&nbsp;silmitasertib (+0.1016&nbsp;&plusmn;&nbsp;0.0342; <em>P</em>&nbsp;=&nbsp;0.0301, <em>q</em>&nbsp;=&nbsp;0.110; &Delta;Memory&nbsp;=&nbsp;+0.0327, <em>P</em>&nbsp;=&nbsp;0.0252). Forward sequential idelalisib&nbsp;&rarr;&nbsp;vorinostat achieved the top decoder-free Stage 1 concordance (+38.8&nbsp;&plusmn;&nbsp;15.7; <em>P</em>&nbsp;=&nbsp;0.0024, passing strict BH-FDR <em>q</em>&nbsp;=&nbsp;0.0264) and directly outperformed its reverse order (vorinostat&nbsp;&rarr;&nbsp;idelalisib, +11.2&nbsp;&plusmn;&nbsp;15.6; Cohen's <em>d</em>&nbsp;=&nbsp;1.76, Welch <em>P</em>&nbsp;=&nbsp;0.0119, Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.0159), whereas cosine alone masked order dependence (+0.0854 versus +0.0895, <em>P</em>&nbsp;=&nbsp;0.579). Conversely, out-of-distribution co-prompt idelalisib&nbsp;+&nbsp;entinostat collapsed from its single-run spike (+0.1287) to +0.0329&nbsp;&plusmn;&nbsp;0.0730 over <em>n</em>&nbsp;=&nbsp;5 (<em>P</em>&nbsp;=&nbsp;0.815), sequential idelalisib&nbsp;&rarr;&nbsp;entinostat showed a modest non-significant trend (+0.0690&nbsp;&plusmn;&nbsp;0.0170, <em>P</em>&nbsp;=&nbsp;0.282; &Delta;Memory&nbsp;=&nbsp;+0.0291), and all four monotherapies failed replication (<em>P</em>&nbsp;&ge;&nbsp;0.487, <em>q</em>&nbsp;&ge;&nbsp;0.765).</p>
  <p>In the independent external cohort GSE197268<sup>16</sup>, the clinical response vector (R&nbsp;&minus;&nbsp;NR) correlated significantly with GSE151511 across top-500 clinical DEGs (all 30 patients: Pearson <em>r</em>&nbsp;=&nbsp;+0.3944, <em>P</em>&nbsp;=&nbsp;4.72&nbsp;&times;&nbsp;10<sup>&minus;20</sup>, Spearman &rho;&nbsp;=&nbsp;+0.4106; axi-cel CD28z: <em>r</em>&nbsp;=&nbsp;+0.3744, <em>P</em>&nbsp;=&nbsp;4.43&nbsp;&times;&nbsp;10<sup>&minus;18</sup>; tisa-cel 4-1BBz: <em>r</em>&nbsp;=&nbsp;+0.1647, <em>P</em>&nbsp;=&nbsp;2.16&nbsp;&times;&nbsp;10<sup>&minus;4</sup>, with tisa-cel responders displaying higher baseline Memory/FOXO1 [+0.0512] and lower Exhaustion [&minus;0.0484]). Notably, pooling heterogeneous CD28z and 4-1BBz products into one mixed bulk baseline elevated the 10-drug external negative-control null (+0.0856&nbsp;&plusmn;&nbsp;0.0948), preventing pooled active regimens from exceeding the mixed null (<em>P</em>&nbsp;=&nbsp;0.763) and suppressing unstratified rank transfer (<em>r</em>&nbsp;=&nbsp;&minus;0.052). When stratified by CAR costimulatory domain (Fig. 8b; Table 4), however, sequential idelalisib&nbsp;&rarr;&nbsp;CHIR-99021 ranked first across every independent stratum and held across <em>n</em>&nbsp;=&nbsp;5 external stochastic replicates against matched aspirin (<em>n</em>&nbsp;=&nbsp;5): in axi-cel CD28z, idelalisib&nbsp;&rarr;&nbsp;CHIR-99021 averaged +0.1904&nbsp;&plusmn;&nbsp;0.0594 (5/5 positive; Stage 1&nbsp;=&nbsp;+33.4&nbsp;&plusmn;&nbsp;27.0) versus aspirin +0.0329&nbsp;&plusmn;&nbsp;0.0318 (non-overlapping 5/5 separation; Cohen's <em>d</em>&nbsp;=&nbsp;3.31, Welch <em>P</em>&nbsp;=&nbsp;0.0009, Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.0040; <em>n</em>&nbsp;=&nbsp;5 residual-only 10,000-permutation cosine&nbsp;=&nbsp;+0.2544, <em>z</em>&nbsp;=&nbsp;+5.67, <em>P</em><sub>perm</sub>&nbsp;=&nbsp;0.0001 versus aspirin <em>P</em><sub>perm</sub>&nbsp;=&nbsp;0.159). In the divergent 4-1BBz tisa-cel cohort, idelalisib&nbsp;&rarr;&nbsp;CHIR-99021 achieved 5/5 positive reversal (+0.1044&nbsp;&plusmn;&nbsp;0.0809; Stage 1&nbsp;=&nbsp;+39.8&nbsp;&plusmn;&nbsp;33.3; &Delta;Memory&nbsp;=&nbsp;+0.0225 versus aspirin +0.0022; <em>n</em>&nbsp;=&nbsp;5 residual consensus cosine&nbsp;=&nbsp;+0.1439, <em>z</em>&nbsp;=&nbsp;+3.26, <em>P</em><sub>perm</sub>&nbsp;=&nbsp;0.0015), showing a large positive effect size over aspirin (+0.0392&nbsp;&plusmn;&nbsp;0.0611; <em>d</em>&nbsp;=&nbsp;0.91, Welch <em>P</em>&nbsp;=&nbsp;0.096). Sequential idelalisib&nbsp;&rarr;&nbsp;entinostat also generalized across both products in single-pass testing (axi-cel cosine&nbsp;=&nbsp;+0.1740, <em>P</em><sub>perm</sub>&nbsp;=&nbsp;0.0005, Stage 1&nbsp;=&nbsp;+74, &Delta;Memory&nbsp;=&nbsp;+0.0867; tisa-cel Stage 1&nbsp;=&nbsp;+89).</p>
  <p>Leak-free ablation benchmarks using unsupervised negative-control standardization (Fig. 8c; Table 4) confirmed monotonic gains when integrating CellGemma outputs: separating forward PI3K&delta;-primed regimens from the 20 FDA controls improved from the tahoe mean-shift baseline (AUROC&nbsp;=&nbsp;0.500, AUPRC&nbsp;=&nbsp;0.200) to &Delta;Memory alone (0.660), Stage 1 concordance alone (0.710), Stage 2 cosine alone (0.770, <em>P</em>&nbsp;=&nbsp;0.035), dual-stage (0.780, <em>P</em>&nbsp;=&nbsp;0.030, Precision@3&nbsp;=&nbsp;0.67), and the three-metric composite (AUROC&nbsp;=&nbsp;0.810, 95% CI 0.62–0.96, <em>P</em>&nbsp;=&nbsp;0.0176; individual-run 25 versus 20 AUROC&nbsp;=&nbsp;0.772, AUPRC&nbsp;=&nbsp;0.782, Precision@3&nbsp;=&nbsp;1.00, <em>P</em>&nbsp;=&nbsp;0.0010; within-candidate 4 forward sequential versus 7 other <em>n</em>&nbsp;=&nbsp;5 regimens AUROC&nbsp;=&nbsp;0.964, <em>P</em>&nbsp;=&nbsp;0.0061). Finally, 10,000-iteration gene-label permutation tests confirmed that the tahoe mean-shift baseline was non-significant in every cohort (GSE151511 <em>P</em>&nbsp;=&nbsp;0.133; axi-cel <em>P</em>&nbsp;=&nbsp;0.363; tisa-cel <em>P</em>&nbsp;=&nbsp;0.275), whereas subtracting 2&times; the mean-shift vector from the <em>n</em>&nbsp;=&nbsp;5 consensus idelalisib&nbsp;&rarr;&nbsp;CHIR-99021 prediction retained 99.5% of its clinical reversal cosine (residual-only cosine&nbsp;=&nbsp;+0.1457, <em>z</em>&nbsp;=&nbsp;+3.27, <em>P</em><sub>perm</sub>&nbsp;=&nbsp;0.0010).</p>
</div>

<figure class="full-fig">
  {imgs['fig8']}
  <figcaption><strong class="fig-id">Fig. 8 | Multi-replicate FDR validation, independent GSE197268 cross-cohort testing, and leak-free ablation benchmarks.</strong> <strong>a</strong>, Clinical reversal cosine across <em>n</em>&nbsp;=&nbsp;5 stochastic replicates (bars, mean&nbsp;&plusmn;&nbsp;s.d.; points, individual runs) versus the 20-drug FDA negative-control null (shaded band, +0.060&nbsp;&plusmn;&nbsp;0.044), showing AlphaFold-Kinome-guided idelalisib&nbsp;&rarr;&nbsp;CHIR-99021 (<em>P</em>&nbsp;=&nbsp;0.008) and idelalisib&nbsp;&rarr;&nbsp;silmitasertib (<em>P</em>&nbsp;=&nbsp;0.030) alongside the Stage 1 order-dependence test (<em>d</em>&nbsp;=&nbsp;1.76, Welch <em>P</em>&nbsp;=&nbsp;0.012). <strong>b</strong>, Independent external cohort validation on GSE197268 (30 patients, 99,130 QC cells) stratified into axi-cel (CD28z, blue) and tisa-cel (4-1BBz, teal), with 10,000-iteration gene-label permutation <em>P</em>-values (dotted lines denote cohort tahoe mean-shift nulls). <strong>c</strong>, Leak-free ROC curves comparing composite CellGemma scoring (AUROC&nbsp;=&nbsp;0.810 regimen-level; 0.772 individual runs) against single-modality ablations and the tahoe mean-shift baseline (0.500).</figcaption>
</figure>

<div class="table-wrap">
  <div class="table-caption">Table 4 | Unified <em>n</em> = 5 BH-FDR validation (GSE151511), external GSE197268 cross-cohort reversal, and 10,000-permutation tests</div>
  <table>
    <thead>
      <tr>
        <th>Regimen (<em>n</em> = 5 on GSE151511)</th>
        <th class="num">GSE151511 Cos (<em>P</em> / <em>q</em>)</th>
        <th class="num">GSE151511 S1 (<em>P</em> / <em>q</em>)</th>
        <th class="num">Residual <em>P</em><sub>perm</sub></th>
        <th class="num">GSE197268 Axi-cel</th>
        <th class="num">GSE197268 Tisa-cel</th>
      </tr>
    </thead>
    <tbody>
      <tr class="emph">
        <td>Seq: Idelalisib &rarr; CHIR-99021</td><td class="num">+0.1264 (0.008 / 0.085)</td><td class="num">+23.0 (0.063 / 0.231)</td><td class="num">0.0010 (<em>z</em>=+3.27)</td><td class="num">+0.1904 (<em>n</em>=5, <em>P</em>=0.0009)</td><td class="num">+0.1044 (<em>n</em>=5, <em>P</em><sub>perm</sub>=0.0015)</td>
      </tr>
      <tr class="emph">
        <td>Co-Prompt: Idelalisib + Vorinostat</td><td class="num">+0.1048 (0.018 / 0.097)</td><td class="num">+21.0 (0.045 / 0.231)</td><td class="num">0.0078 (<em>z</em>=+2.60)</td><td class="num">+0.1266 (<em>P</em>=0.0030)</td><td class="num">&minus;0.0484 (S1=&minus;13)</td>
      </tr>
      <tr class="emph">
        <td>Seq: Idelalisib &rarr; Silmitasertib</td><td class="num">+0.1016 (0.030 / 0.110)</td><td class="num">+12.2 (0.188 / 0.518)</td><td class="num">0.0117 (<em>z</em>=+2.40)</td><td class="num">+0.0856 (S1=+27)</td><td class="num">&minus;0.0232 (S1=+53)</td>
      </tr>
      <tr class="emph">
        <td>Seq: Idelalisib &rarr; Vorinostat*</td><td class="num">+0.0854 (0.096 / 0.211)</td><td class="num">+38.8 (0.002 / 0.026)</td><td class="num">0.0269 (<em>z</em>=+1.98)</td><td class="num">+0.0803 (All-30)</td><td class="num">&mdash;</td>
      </tr>
      <tr>
        <td>Seq: Vorinostat &rarr; Idelalisib (Rev)</td><td class="num">+0.0895 (0.074 / 0.204)</td><td class="num">+11.2 (0.282 / 0.620)</td><td class="num">0.0203 (<em>z</em>=+2.10)</td><td class="num">+0.0394 (All-30)</td><td class="num">&mdash;</td>
      </tr>
      <tr>
        <td>Seq: Idelalisib &rarr; Entinostat</td><td class="num">+0.0690 (0.282 / 0.517)</td><td class="num">+3.8 (0.683 / 0.835)</td><td class="num">0.0586 (<em>z</em>=+1.57)</td><td class="num">+0.1740 (<em>P</em>=0.0005)</td><td class="num">+0.0670 (S1=+89)</td>
      </tr>
      <tr>
        <td>Co-Prompt: Idelalisib + Entinostat</td><td class="num">+0.0329 (0.815 / 0.988)</td><td class="num">+1.6 (0.671 / 0.835)</td><td class="num">&mdash;</td><td class="num">+0.0587 (S1=+5)</td><td class="num">+0.1643 (<em>P</em>=0.0006)</td>
      </tr>
      <tr class="group-sep">
        <td>Single: Idelalisib / Silmitasertib (<em>n</em>=5)</td><td class="num">+0.0610 / +0.0037 (ns)</td><td class="num">&minus;3.6 / &minus;15.8 (ns)</td><td class="num">&mdash;</td><td class="num">Aspirin (<em>n</em>=5): +0.0329</td><td class="num">Aspirin (<em>n</em>=5): +0.0392</td>
      </tr>
    </tbody>
  </table>
  <div class="table-note">GSE151511 <em>P</em>-values are one-sided Mann–Whitney U tests versus the 20-drug null; <em>q</em>-values apply Benjamini–Hochberg FDR across all 11 <em>n</em>&nbsp;=&nbsp;5 regimens (including umbralisib and vorinostat 5&nbsp;&mu;M, both <em>q</em>&nbsp;=&nbsp;0.988). Residual <em>P</em><sub>perm</sub> tests the mean-shift-subtracted consensus vector across 10,000 gene-label permutations. *Forward versus reverse Stage 1 order test (<em>n</em>&nbsp;=&nbsp;5 each): <em>d</em>&nbsp;=&nbsp;1.76, Welch <em>P</em>&nbsp;=&nbsp;0.0119.</div>
</div>

<div class="two-col">
  <h2>Discussion</h2>
  <p>Coupling AlphaFold Kinome structural phosphorylation mapping<sup>15</sup> with CellGemma single-cell perturbation modeling<sup>13</sup> across 211 runs and two independent clinical CAR-T cohorts<sup>1,16</sup> reveals a unified multi-scale hierarchy for pharmacological CAR-T reprogramming. Across four downstream targets—pan-HDAC (vorinostat), selective HDAC1/3 (entinostat), CK2 (silmitasertib), and GSK3&beta; (CHIR-99021)—every monotherapy failed <em>n</em>&nbsp;=&nbsp;5 replication against the 20-drug null (<em>P</em>&nbsp;&ge;&nbsp;0.487), whereas sequential PI3K&delta; priming first consistently unlocked clinical reversal. Structurally, AlphaFold Kinome explains this sequence requirement: AKT1/2/3 initiate the FOXO1 nuclear-export cascade at T24, S256, and S319 before GSK3&beta;/CK1 reinforce cytoplasmic retention at S325, while CK2&alpha; (CSNK2A1) sustains HDAC1/2/3 enzymatic activity and TOX phosphorylation. Releasing upstream AKT-driven FOXO1 export before inhibiting GSK3&beta; (idelalisib&nbsp;&rarr;&nbsp;CHIR-99021)—the sole regimen ranking first across GSE151511, GSE197268 all-30, axi-cel CD28z, and tisa-cel 4-1BBz—aligns post-translational and transcriptional timescales and directly mirrors the Wnt and FoxO axes expanded in <em>T. dohrnii</em><sup>12</sup>.</p>
  <p>Equally important are two methodological safeguards surfaced by our validation suite. First, single-run foundation-model spikes can be deceptive: out-of-distribution co-prompt idelalisib&nbsp;+&nbsp;entinostat dropped from +0.1287 (<em>n</em>&nbsp;=&nbsp;1) to +0.0329 (<em>n</em>&nbsp;=&nbsp;5), demonstrating that multi-replicate sampling, BH-FDR correction, and residual-only permutation controls are mandatory for reliable virtual screening. Second, pooling biologically distinct CAR-T products (CD28z axi-cel and 4-1BBz tisa-cel) into a single bulk reference confounded external evaluation (<em>P</em>&nbsp;=&nbsp;0.763), consistent with Haradhvala et al.'s observation of divergent cellular dynamics across constructs<sup>16</sup>, whereas product-stratified benchmarking cleanly recovered cross-construct efficacy.</p>
  <p>Four limitations define the scope of this computational study. First, all predictions require wet-lab validation; neither CellGemma nor AlphaFold Kinome directly measures live FOXO1 nuclear translocation, CAR surface stability, ATAC-seq chromatin accessibility, or tumor lysis. Second, although we extended clinical benchmarking from one to two independent LBCL cohorts spanning both CD28z and 4-1BBz products (38 patients, 131,590 cells), solid-tumor and autoimmune CAR-T scRNA-seq cohorts remain to be evaluated. Third, the cancer-cell-line tahoe decoder introduces sparsity in narrow T-cell marker averages across replicates, motivating primary T-cell decoder fine-tuning. Fourth, static post-treatment snapshots do not model drug wash-out kinetics required to restore acute cytotoxicity.</p>
  <p>To test these predictions experimentally, we propose a four-step Phase 2 validation workflow: (1) induce dysfunction in primary human CD19-28z and CD19-BBz CAR-T cells through four rounds of NALM6 antigen stimulation; (2) apply 48&nbsp;h pulsed sequential idelalisib (1&nbsp;&mu;M)&nbsp;&rarr;&nbsp;CHIR-99021 (1&nbsp;&mu;M), idelalisib&nbsp;&rarr;&nbsp;silmitasertib (1&nbsp;&mu;M), idelalisib&nbsp;&rarr;&nbsp;entinostat (0.5&nbsp;&mu;M), idelalisib&nbsp;&rarr;&nbsp;vorinostat (0.5&nbsp;&mu;M), reverse-order dosing, and DMSO vehicle followed by 24&nbsp;h wash-out; (3) quantify phospho-FOXO1 (T24, S256, S325) and phospho-HDAC3 (S424) by immunoblotting, FOXO1 nuclear translocation by imaging flow cytometry, TCF7/CCR7/PD-1/TOX panels, <em>TCF7</em>/<em>CCR7</em> ATAC-seq, and serial IncuCyte cytotoxicity; and (4) evaluate expansion, persistence, and tumor control in NSG xenograft models.</p>
</div>

<div class="methods-sep">
  <h2>Methods</h2>
  <div class="two-col">
    <p><strong>Clinical datasets and cross-cohort preprocessing.</strong> Discovery cohort GSE151511<sup>1</sup> comprised raw 10x Genomics scRNA-seq matrices for anti-CD19 axi-cel infusion products from four 3-month PET/CT CR patients (ac05, ac08, ac09, ac12) and four PD patients (ac03, ac04, ac11, ac22; 32,460 QC-passed cells). External validation cohort GSE197268<sup>16</sup> comprised all 30 response-evaluable primary infusion products from Haradhvala et al. (Supplementary Table 1; excluding partial responder Axi-P-05, missing infusion Axi-N-06, and retreatment sample Patient29-retreatment): 17 axi-cel CD28z patients (11 R, 6 NR) and 13 tisa-cel 4-1BBz patients (5 R, 8 NR; 99,130 QC-passed / 173,011 raw cells after identical filtering: &ge;200 genes/cell, &lt;15% mitochondrial reads). Per-patient pseudobulks were aligned to the exact 18,238-gene CellGemma vocabulary, library-size normalized (target sum 10<sup>4</sup>), and log1p-transformed.</p>
    <p><strong>CellGemma inference and negative-control panels.</strong> All 211 perturbations were run locally on Apple Silicon (M6, 24&nbsp;GB unified memory) using 8-bit MLX quantization of google/cellgemma-e4b (galinilin/cellgemma-e4b-MLX-8bit via mlx-lm, temperature&nbsp;=&nbsp;0.7, max 1,024 tokens) paired with the official PyTorch 3-layer MLP ExpressionDecoder and mean_delta_global.json from google/cellgemma-e4b/decoders/tahoe/. PubChem-verified structures were normalized to canonical isomeric SMILES with RDKit (add_special_tokens=False). The 20 GSE151511 negative-control drugs (1.0&nbsp;&mu;M) comprised aspirin, acetaminophen, ibuprofen, caffeine, penicillin G, amoxicillin, ciprofloxacin, fluconazole, acyclovir, omeprazole, loratadine, cetirizine, amlodipine, lisinopril, atorvastatin, furosemide, hydrochlorothiazide, diazepam, ondansetron, and saccharin; 10 of these were additionally profiled on GSE197268 all-30 NR alongside product-matched aspirin on axi-cel and tisa-cel.</p>
    <p><strong>AlphaFold Kinome querying.</strong> Precomputed 3D kinase–substrate phosphorylation predictions were retrieved from the EMBL-EBI AlphaFold Database REST API (alphafold.ebi.ac.uk/api/kinase-annotations; CC BY-NC 4.0)<sup>15</sup> for 12 human UniProt accessions: FOXO1 (Q12778), TCF7 (P36402), LEF1 (Q9UJU2), BACH2 (Q9BYV9), HDAC1 (Q13547), HDAC2 (Q92769), HDAC3 (O15379), TET2 (Q6N021), PRDM1 (O75626), NR4A3 (Q92570), EGR2 (P11161; no sites returned), and TOX (O94900). Hub rankings aggregated pairs with score&nbsp;&ge;&nbsp;0.30 and high-confidence hits (&ge;&nbsp;0.50).</p>
    <p><strong>Metrics, ablation benchmarks, and statistics.</strong> Clinical reversal cosine was computed over the top 500 clinical DEGs; decoder-independent Stage 1 net concordance was defined as (|U<sub>pred</sub>&cap;U<sub>clin</sub>|&nbsp;+&nbsp;|D<sub>pred</sub>&cap;D<sub>clin</sub>|)&nbsp;&minus;&nbsp;(|U<sub>pred</sub>&cap;D<sub>clin</sub>|&nbsp;+&nbsp;|D<sub>pred</sub>&cap;U<sub>clin</sub>|). Significance used one-sided Mann–Whitney U tests with Benjamini–Hochberg FDR adjustment across all 11 <em>n</em>&nbsp;=&nbsp;5 regimens, Welch's <em>t</em>-tests, Cohen's <em>d</em>, one-sided paired <em>t</em>-tests (LOPO), and 10,000-iteration gene-label permutation tests on both full and mean-shift-subtracted residual LFC vectors. Leak-free ROC/AUPRC ablations standardized metrics strictly against the 20-drug negative-control distribution (2,000 stratified bootstrap CIs).</p>
    <p><strong>Data and code availability.</strong> Clinical scRNA-seq datasets are publicly available from NCBI GEO under accessions GSE151511 and GSE197268; AlphaFold Kinome predictions are available from EMBL-EBI (alphafold.ebi.ac.uk). All analysis scripts, processed cohort matrices, and raw perturbation outputs are archived at https://github.com/syntechkorea/turritopsis-cart-rejuvenation (companion CRISPR/cytokine benchmark at https://github.com/syntechkorea/cart-vs-cellgemma).</p>
  </div>
</div>

<div class="refs-section">
  <h2>References</h2>
  <ol class="refs">
    <li>Deng, Q. et al. Characteristics of anti-CD19 CAR T cell infusion products associated with efficacy and toxicity in patients with large B cell lymphomas. <em>Nat. Med.</em> <strong>26</strong>, 1878–1887 (2020). doi:10.1038/s41591-020-1061-7</li>
    <li>Doan, A. E. et al. FOXO1 is a master regulator of memory programming in CAR T cells. <em>Nature</em> <strong>629</strong>, 211–218 (2024). doi:10.1038/s41586-024-07300-8</li>
    <li>Jung, I.-Y. et al. BLIMP1 and NR4A3 transcription factors reciprocally regulate antitumor CAR T cell stemness and exhaustion. <em>Sci. Transl. Med.</em> <strong>14</strong>, eabn7336 (2022). doi:10.1126/scitranslmed.abn7336</li>
    <li>Jung, I.-Y. et al. Type I interferon signaling via the EGR2 transcriptional regulator potentiates CAR T cell–intrinsic dysfunction. <em>Cancer Discov.</em> <strong>13</strong>, 1636–1655 (2023). doi:10.1158/2159-8290.CD-22-1175</li>
    <li>Jung, I.-Y. et al. Tissue-resident memory CAR T cells with stem-like characteristics display enhanced efficacy against solid and liquid tumors. <em>Cell Rep. Med.</em> <strong>4</strong>, 101053 (2023). doi:10.1016/j.xcrm.2023.101053</li>
    <li>Funk, C. R. et al. PI3K&delta;/&gamma; inhibition promotes human CART cell epigenetic and metabolic reprogramming to enhance antitumor cytotoxicity. <em>Blood</em> <strong>139</strong>, 523–537 (2022). doi:10.1182/blood.2021011597</li>
    <li>Petersen, C. T. et al. Improving T-cell expansion and function for adoptive T-cell therapy using ex vivo treatment with PI3K&delta; inhibitors and VIP antagonists. <em>Blood Adv.</em> <strong>2</strong>, 210–223 (2018). doi:10.1182/bloodadvances.2017011254</li>
    <li>Klebanoff, C. A. et al. Inhibition of AKT signaling uncouples T cell differentiation from expansion for receptor-engineered adoptive immunotherapy. <em>JCI Insight</em> <strong>2</strong>, e95103 (2017). doi:10.1172/jci.insight.95103</li>
    <li>Urak, R. et al. Ex vivo Akt inhibition promotes the generation of potent CD19CAR T cells for adoptive immunotherapy. <em>J. Immunother. Cancer</em> <strong>5</strong>, 26 (2017). doi:10.1186/s40425-017-0227-4</li>
    <li>Verma, V. et al. MEK inhibition reprograms CD8<sup>+</sup> T lymphocytes into memory stem cells with potent antitumor effects. <em>Nat. Immunol.</em> <strong>22</strong>, 53–66 (2021). doi:10.1038/s41590-020-00818-9</li>
    <li>Weber, E. W. et al. Transient rest restores functionality in exhausted CAR-T cells through epigenetic remodeling. <em>Science</em> <strong>372</strong>, eaba1786 (2021). doi:10.1126/science.aba1786</li>
    <li>Grigorenko, A. P., Gusev, F. E., Rogaev, E. I. et al. Genome reprogramming drives life cycle reversal and organismal rejuvenation. <em>Cell</em> (2026). doi:10.1016/j.cell.2026.10.048</li>
    <li>Wang, E., Mahmoudieh, P., June, C. H., Baker, D. J., Azizi, S. et al. Predicting transcriptional responses to diverse perturbations with CellGemma. <em>bioRxiv</em> (2026). doi:10.64898/2026.12.02.770332</li>
    <li>Fraietta, J. A., Jung, I.-Y. et al. TET2 regulates early and late transitions in exhausted CD8<sup>+</sup> T cell differentiation and limits CAR T cell function. <em>Sci. Adv.</em> <strong>10</strong>, eadp9371 (2024). doi:10.1126/sciadv.adp9371</li>
    <li>Basu, S., Zielinski, M., Assael, Y., Curran, J., Nurse, P., Kohli, P. et al. Structure-based prediction of kinase signalling across evolution. <em>bioRxiv</em> (2026). doi:10.64898/2026.12.10.772706</li>
    <li>Haradhvala, N. J. et al. Distinct cellular dynamics associated with response to CAR-T therapy for refractory B cell lymphoma. <em>Nat. Med.</em> <strong>28</strong>, 1848–1859 (2022). doi:10.1038/s41591-022-01959-0</li>
  </ol>
</div>

</body>
</html>
"""


def build_korean_html(imgs: dict[str, str]) -> str:
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>AlphaFold Kinome과 CellGemma의 다중 스케일 결합을 통한 탈진 인간 CAR-T 세포의 약물 기반 부분 재프로그래밍 전략 탐색</title>
<style>{SHARED_CSS}</style>
</head>
<body class="kr">

<div class="article-bar">
  <span class="art-type">연구논문 (Preprint)</span>
  <span class="art-meta">전산면역종양학 &nbsp;·&nbsp; 2026년 12월</span>
</div>

<h1 class="title">AlphaFold Kinome과 CellGemma의 다중 스케일 결합을 통한 탈진 인간 CAR-T 세포의 약물 기반 부분 재프로그래밍 전략 탐색</h1>

<div class="authors">구태우<sup>1</sup> (Taewoo Koo)<a class="orcid" href="https://orcid.org/0009-0003-7651-2539"><span class="orcid-dot">iD</span>0009-0003-7651-2539</a></div>
<div class="affiliations">
  <sup>1</sup>독립 연구자, 부산, 대한민국 (Independent Researcher, Busan, Republic of Korea).
</div>

<div class="abstract">
  <div class="abs-head">초록 (Abstract)</div>
  <p>키메라 항원 수용체(CAR) T세포 치료제의 장기 관해는 T세포 탈진과 기억 T세포 집단의 소실로 인해 제한되며, 영구적 유전자 편집은 체외(<em>ex vivo</em>) 및 체내(<em>in vivo</em>) 제조 공정에서 안전성과 규제 장벽을 수반한다. 최근 홍해파리(<em>Turritopsis dohrnii</em>) 연구에서는 RAS/PI3K–AKT 경로 억제와 히스톤 탈아세틸화효소 억제제(vorinostat) 투여가 보존된 FoxO 경로를 활성화하여 분화 세포 상태를 역전시킴이 보고되었다. 본 연구에서는 3차원 구조 기반 인산화 예측(AlphaFold Kinome; CAR-T 조절 단백질 12종, 214개 인산화 부위)과 단일세포 기반 가상 섭동 모델(CellGemma; 두 독립 임상 CD19 CAR-T 코호트 총 38명·131,590개 품질관리 세포[GSE151511 axi-cel 및 GSE197268 axi-cel CD28z·tisa-cel 4-1BBz] 대상 총 211회 로컬 추론)을 결합하여 가역적 부분 재프로그래밍 전략을 검증하였다. 단일 약물 패널은 무관한 FDA 승인 약물 20종의 음성대조 분포를 유의하게 넘지 못하였으나(<em>P</em>&nbsp;=&nbsp;0.347), 11개 처방에 대한 <em>n</em>&nbsp;=&nbsp;5 반복 검증에서 AlphaFold Kinome이 도출한 순차 PI3K&delta;&nbsp;&rarr;&nbsp;GSK3&beta; 억제(idelalisib&nbsp;&rarr;&nbsp;CHIR-99021; FOXO1 T24/S256/S319 AKT 부위 및 인접 S325 GSK3&beta; 잠금 표적, 점수 0.51)가 전체 최고 임상 전환 유사도(+0.1264&nbsp;&plusmn;&nbsp;0.0415 대 대조 +0.0596&nbsp;&plusmn;&nbsp;0.0441; Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.0077, BH-FDR <em>q</em>&nbsp;=&nbsp;0.085; 평균 이동 차감 잔차 10,000회 순열 <em>P</em>&nbsp;=&nbsp;0.0010)를 기록하였고, idelalisib&nbsp;+&nbsp;vorinostat(+0.1048, <em>P</em>&nbsp;=&nbsp;0.0176) 및 PI3K&delta;&nbsp;&rarr;&nbsp;CK2 억제(idelalisib&nbsp;&rarr;&nbsp;silmitasertib, +0.1016, <em>P</em>&nbsp;=&nbsp;0.0301; CK2&alpha;의 HDAC1/2/3 허브 점수 0.68–0.73)가 뒤를 이었다. 정방향 순차 idelalisib&nbsp;&rarr;&nbsp;vorinostat은 디코더 독립 1단계 순일치도(+38.8&nbsp;&plusmn;&nbsp;15.7; <em>P</em>&nbsp;=&nbsp;0.0024, 엄격 BH-FDR <em>q</em>&nbsp;=&nbsp;0.026)에서 역순 투여를 유의하게 상회하였다(<em>d</em>&nbsp;=&nbsp;1.76, Welch <em>P</em>&nbsp;=&nbsp;0.0119). 비누출 소거 벤치마크에서 복합 CellGemma 점수는 처방 수준 AUROC&nbsp;=&nbsp;0.810(<em>P</em>&nbsp;=&nbsp;0.0176), 개별 실행 수준 0.772(<em>P</em>&nbsp;=&nbsp;0.0010)로 기준선(0.500)을 크게 상회하였다. 특히 이질적 CD28z와 4-1BBz 산물을 단순 합산하면 외부 코호트 평가가 교란된 반면, CAR 공자극 도메인별로 층화한 GSE197268 <em>n</em>&nbsp;=&nbsp;5 반복 검증에서 순차 idelalisib&nbsp;&rarr;&nbsp;CHIR-99021은 axi-cel(CD28z, +0.1904&nbsp;&plusmn;&nbsp;0.0594 대 아스피린 +0.0329&nbsp;&plusmn;&nbsp;0.0318; <em>d</em>&nbsp;=&nbsp;3.31, Welch <em>P</em>&nbsp;=&nbsp;0.0009, 잔차 <em>P</em><sub>perm</sub>&nbsp;=&nbsp;0.0001)에서 완벽한 5/5 분리를 보였고 tisa-cel(4-1BBz, +0.1044&nbsp;&plusmn;&nbsp;0.0809, <em>d</em>&nbsp;=&nbsp;0.91, 잔차 <em>P</em><sub>perm</sub>&nbsp;=&nbsp;0.0015)에서도 5/5 양의 전환을 유지하며 최우선 후보로 확립되었다.</p>
</div>

<figure class="full-fig hero">
  <img src="{imgs['ga']}" alt="Graphical Abstract">
  <figcaption><strong class="fig-id">연구 개요 | 홍해파리(<em>Turritopsis dohrnii</em>) 역발달 회로와 인간 CAR-T 약물 재프로그래밍의 다중 스케일 연결 구조.</strong> 홍해파리 역발달(<em>Cell</em>, 2026)과 인간 CAR-T 기억 유지(<em>Nature</em>, 2024)에 공통으로 관여하는 RAS/PI3K–AKT, Wnt/GSK3&beta; 및 후성유전 개방 축을 AlphaFold Kinome(3차원 인산화 신호)과 CellGemma(단일세포 전사체 섭동) 폐루프 파이프라인으로 평가하였다.</figcaption>
</figure>

<div class="two-col">
  <p>자가 유래 CD19 표적 CAR-T 세포 치료제는 재발성·불응성 B세포 혈액암에서 높은 초기 반응률을 보였으나, 장기 관해는 T세포 탈진과 줄기세포 유사 기억 T세포의 고갈, 그리고 복잡한 체외 제조 공정에 의해 제한된다<sup>1,2</sup>. 임상 CAR-T 주입 산물의 단일세포 전사체 분석에 따르면, 완전관해(CR) 환자의 주입 산물은 <em>TCF7</em>, <em>CCR7</em>, <em>IL7R</em>, <em>FOXO1</em> 등 기억 관련 유전자가 풍부한 반면 질병진행(PD) 환자는 말기 기능 저하와 탈진 프로그램이 우세하였다<sup>1</sup>. 향후 제조 비용과 대기 기간을 줄이기 위한 체내(<em>in vivo</em>) CAR-T 전달 플랫폼이 도입될 경우, 체외 선별 없이 환자 체내의 이질적이고 이미 탈진된 내인성 T세포를 직접 조절할 수 있는 전략이 필요하다.</p>
  <p><em>PRDM1</em>, <em>NR4A3</em>, <em>EGR2</em>, <em>TET2</em> 등 탈진 조절 인자를 유전적으로 제거하거나 기억 조절 인자 <em>FOXO1</em>을 과발현하면 전임상 모델에서 CAR-T 세포의 지속성이 향상된다<sup>2–5,14</sup>. 그러나 영구적 유전자 편집은 염색체 전좌 위험과 추가적인 규제 심사 부담을 동반한다. 이에 대한 가역적 대안으로 체외 배양 중 PI3K&delta;/&gamma;, AKT 또는 MEK 억제제를 일시 처리하여 줄기세포 유사 기억 T세포(T<sub>SCM</sub>) 비율을 높이거나<sup>6–10</sup> 일시적 휴식을 통해 탈진 CAR-T 세포의 후성유전적 재구성을 유도하는 방법이 보고되었다<sup>11</sup>. 다만 항암 살상력(<em>GZMB</em>, <em>PRF1</em>, <em>IFNG</em>)을 보존하면서 탈진 상태를 되돌리는 약물, 농도 및 투여 순서 조합은 탐색 공간이 방대하여 실험 이전 단계의 전산적 우선순위화가 필수적이다.</p>
  <p>최근 비교생물학 연구는 다중 축 약물 재프로그래밍의 기전적 근거를 제시하였다. Grigorenko와 Rogaev 연구팀은 Wnt 및 RAS 계열 유전자가 확장된 홍해파리(<em>Turritopsis dohrnii</em>)에서 RAS/PI3K–AKT 경로 억제와 히스톤 탈아세틸화효소 억제제(vorinostat/SAHA) 처리가 진화적으로 보존된 FoxO 전사 경로를 활성화하여 역발달을 유도함을 보고하였다<sup>12</sup>. 인간 T세포에서도 만성 항원 자극에 의한 PI3K–AKT 과활성화는 FOXO1의 인산화와 핵 외 배출을 유발하여 기억 유지를 차단하며, 닫힌 크로마틴 구조는 말기 탈진 상태를 고착화한다<sup>2,11</sup>.</p>
  <p>전사체 모델만으로는 FOXO1 핵 배출이나 HDAC 효소 활성화 같은 번역 후 인산화 스위치를 직접 관찰할 수 없으므로, 본 연구에서는 단일세포 전사체 섭동 모델 CellGemma(google/cellgemma-e4b; GSE151511<sup>1</sup> 및 GSE197268<sup>16</sup> 대상 총 211회 추론)<sup>13</sup>와 3차원 구조 기반 키나아제–기질 인산화 예측 모델 AlphaFold Kinome(12종 CAR-T 조절 단백질, 214개 인산화 부위)<sup>15</sup>을 폐루프 형태로 결합하였다.</p>
</div>

<div class="two-col">
  <h2>비단조 농도 반응과 기억–살상력 균형</h2>
  <p>GSE151511 임상 코호트<sup>1</sup>의 항-CD19 CAR-T 주입 산물 단일세포 전사체(완전관해 4명 ac05, ac08, ac09, ac12 및 질병진행 4명 ac03, ac04, ac11, ac22; 품질관리 통과 총 32,460세포)를 18,238개 단백질 코딩 유전자 공간에 정렬하였다. 원논문의 보고와 일치하게 완전관해군은 질병진행군보다 기저 줄기성·기억 점수가 높았으며(0.5774 대 0.4393; &Delta;&nbsp;=&nbsp;+0.1381), 탈진 점수는 낮았다(0.2971 대 0.3739; &Delta;&nbsp;=&nbsp;&minus;0.0767). 이를 바탕으로 임상 전환 기준 벡터(&Delta;<sub>clinical</sub>&nbsp;=&nbsp;CR&nbsp;&minus;&nbsp;PD)를 정의하였다.</p>
  <p>먼저 RDKit으로 정규화한 9종 저분자 약물(RAS–MAPK 억제제 trametinib, lonafarnib; PI3K–AKT–mTOR 억제제 idelalisib, MK-2206, ipatasertib, sirolimus; 후성유전 조절제 vorinostat, entinostat, decitabine)과 신호 억제제 및 저농도 vorinostat 병용 3종을 포함한 총 18개 조건을 스크리닝하였다(Table 1). 3단계 농도 분석(0.1, 1.0, 5.0&nbsp;&mu;M)에서 vorinostat은 1.0&nbsp;&mu;M에서 임상 전환 코사인 유사도(+0.0919)와 기억 시그니처 증가(&Delta;Memory&nbsp;=&nbsp;+0.0244)가 최대치에 도달한 뒤, 5.0&nbsp;&mu;M 고농도에서 기억 시그니처가 음수(&minus;0.0224)로 감소하고 탈진 표지자가 상승(+0.0457)하는 비단조 반응을 보였다(Fig. 1). MK-2206 역시 0.1&nbsp;&mu;M 저농도에서 가장 높은 임상 전환 유사도(+0.0962, 1단계 순일치도&nbsp;=&nbsp;+27)를 보인 반면, 1.0–5.0&nbsp;&mu;M에서는 열충격 스트레스 유전자(<em>HSPA1A</em>, <em>HSPA6</em>, <em>DNAJB1</em>)가 주로 상승하였다.</p>
  <p>18개 조건을 기억 회복과 살상력 보존 평면에 배치한 결과 계열별 전사체 특성이 구분되었다(Fig. 2). 단일 후성유전 약물 중 선택적 HDAC1/3 억제제 entinostat(1.0&nbsp;&mu;M)은 탈진 표지자 상승 없이(&Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0001) 단일 약물 중 가장 큰 기억 증가(&Delta;Memory&nbsp;=&nbsp;+0.0303)를 나타냈다. 반면 ipatasertib(1.0&nbsp;&mu;M)은 가장 큰 탈진 감소(&minus;0.0128)와 함께 살상력 시그니처 상승(+0.1111; 최상위 상승 유전자 <em>GZMH</em>, <em>CD8B</em>, <em>GZMK</em>)을 동반하였다.</p>
</div>

<figure class="full-fig compact">
  {imgs['fig1']}
  <figcaption><strong class="fig-id">Fig. 1 | 임상 비반응(PD) CAR-T 전사체에서의 후보 약물 농도-반응 곡선.</strong> Vorinostat(SAHA), MK-2206 및 trametinib의 0.1, 1.0, 5.0&nbsp;&mu;M 조건을 CellGemma 1단계 모델과 tahoe 2단계 디코더로 평가하였다. Vorinostat은 1.0&nbsp;&mu;M에서 기억 시그니처가 최대치(&Delta;Memory&nbsp;=&nbsp;+0.0244)를 보인 후 5.0&nbsp;&mu;M에서 감소(&minus;0.0224)하는 역U자형 반응을 나타냈다.</figcaption>
</figure>

<figure class="full-fig compact">
  {imgs['fig2']}
  <figcaption><strong class="fig-id">Fig. 2 | 초기 18개 조건의 기억 회복과 항암 살상력 보존 간 균형 분포.</strong> 가로축은 살상력 보존(&Delta;Cytotoxicity), 세로축은 순회춘 지수(&Delta;Memory&nbsp;&minus;&nbsp;&Delta;Exhaustion)를 나타낸다. Idelalisib&nbsp;+&nbsp;vorinostat, 선택적 HDAC1/3 억제제 entinostat 및 AKT 억제제 ipatasertib이 유리한 파레토 경계에 위치하였다.</figcaption>
</figure>

<div class="table-wrap">
  <div class="table-caption">Table 1 | 임상 비반응(PD) CAR-T 전사체 대상 초기 18개 저분자 약물 및 병용 조건의 CellGemma 가상 스크리닝 결과</div>
  <table>
    <thead>
      <tr>
        <th class="ctr">순위</th>
        <th>처치 조건 (농도)</th>
        <th>표적 계열</th>
        <th class="num">임상 전환 유사도</th>
        <th class="num">&Delta; Memory</th>
        <th class="num">&Delta; Exhaustion</th>
        <th class="num">&Delta; Cytotoxicity</th>
        <th class="num">1단계 순일치도</th>
      </tr>
    </thead>
    <tbody>
      <tr class="emph">
        <td class="ctr">1</td><td>Idelalisib (1 &mu;M) + Vorinostat (0.5 &mu;M)</td><td>PI3K&delta; + HDAC 억제 병용</td><td class="num">+0.1214</td><td class="num">+0.0563</td><td class="num">+0.0132</td><td class="num">0.0000</td><td class="num">+13</td>
      </tr>
      <tr>
        <td class="ctr">2</td><td>Idelalisib (1.0 &mu;M)</td><td>PI3K&delta; 억제제</td><td class="num">+0.1152</td><td class="num">+0.0012</td><td class="num">&minus;0.0001</td><td class="num">&minus;0.0076</td><td class="num">+30</td>
      </tr>
      <tr class="emph">
        <td class="ctr">3</td><td>Trametinib (1 &mu;M) + Vorinostat (0.5 &mu;M)</td><td>MEK1/2 + HDAC 억제 병용</td><td class="num">+0.1003</td><td class="num">+0.0095</td><td class="num">+0.0083</td><td class="num">+0.0204</td><td class="num">+35</td>
      </tr>
      <tr>
        <td class="ctr">4</td><td>MK-2206 (0.1 &mu;M)</td><td>AKT 억제제 (저농도)</td><td class="num">+0.0962</td><td class="num">0.0000</td><td class="num">+0.0091</td><td class="num">+0.0307</td><td class="num">+27</td>
      </tr>
      <tr>
        <td class="ctr">5</td><td>Vorinostat / SAHA (1.0 &mu;M)</td><td>범용 HDAC 억제제</td><td class="num">+0.0919</td><td class="num">+0.0244</td><td class="num">+0.0182</td><td class="num">+0.0003</td><td class="num">&minus;19</td>
      </tr>
      <tr>
        <td class="ctr">6</td><td>Decitabine (1.0 &mu;M)</td><td>DNMT 억제제</td><td class="num">+0.0918</td><td class="num">&minus;0.0040</td><td class="num">&minus;0.0055</td><td class="num">&minus;0.0084</td><td class="num">+18</td>
      </tr>
      <tr>
        <td class="ctr">7</td><td>Sirolimus / Rapamycin (1.0 &mu;M)</td><td>mTORC1 억제제</td><td class="num">+0.0888</td><td class="num">0.0000</td><td class="num">+0.0389</td><td class="num">+0.0804</td><td class="num">+3</td>
      </tr>
      <tr class="emph">
        <td class="ctr">8</td><td>MK-2206 (1 &mu;M) + Vorinostat (0.5 &mu;M)</td><td>AKT + HDAC 억제 병용</td><td class="num">+0.0779</td><td class="num">0.0000</td><td class="num">+0.0038</td><td class="num">+0.0154</td><td class="num">+42</td>
      </tr>
      <tr>
        <td class="ctr">9</td><td>Entinostat (1.0 &mu;M)</td><td>선택적 HDAC1/3 억제제</td><td class="num">+0.0756</td><td class="num">+0.0303</td><td class="num">&minus;0.0001</td><td class="num">&minus;0.0122</td><td class="num">+8</td>
      </tr>
      <tr>
        <td class="ctr">10</td><td>Ipatasertib (1.0 &mu;M)</td><td>AKT 억제제</td><td class="num">+0.0205</td><td class="num">0.0000</td><td class="num">&minus;0.0128</td><td class="num">+0.1111</td><td class="num">+11</td>
      </tr>
      <tr class="group-sep">
        <td class="ctr">&mdash;</td><td><em>Tahoe 평균 변화 기준선</em></td><td><em>데이터셋 평균 이동</em></td><td class="num"><em>+0.0458</em></td><td class="num"><em>0.0000</em></td><td class="num"><em>&minus;0.0001</em></td><td class="num"><em>0.0000</em></td><td class="num"><em>0</em></td>
      </tr>
    </tbody>
  </table>
  <div class="table-note">상위 500개 임상 차등 발현 유전자(CR&minus;PD)에 대한 2단계 코사인 유사도 순으로 정렬하였다. 일부 조건의 &Delta;Memory&nbsp;=&nbsp;0.0000은 암세포주 기반 tahoe 디코더에서 9개 T세포 기억 유전자가 1단계 잔차 토큰으로 선택되지 않은 희소성을 반영한다.</div>
</div>

<div class="two-col">
  <h2>이중 축 병용 효과 및 FOXO1 하류 표적 활성화</h2>
  <p>신호 억제제(1.0&nbsp;&mu;M)와 저농도 vorinostat(0.5&nbsp;&mu;M)을 병용하였을 때 단독 처치 대비 전역 임상 전환 지표가 일관되게 상승하였다(Fig. 3, Fig. 4). 초기 스크린에서 idelalisib&nbsp;+&nbsp;vorinostat은 가장 높은 임상 전환 코사인 유사도(+0.1214; 기준선 +0.0458 대비 2.65배)와 살상력 감소 없는 2.2배 초가산 기억 증가(&Delta;Memory&nbsp;=&nbsp;+0.0563)를 보였다. 디코더 독립 지표인 1단계 순일치도(Stage 1 net concordance)에서는 MK-2206&nbsp;+&nbsp;vorinostat(+42)과 trametinib&nbsp;+&nbsp;vorinostat(+35)이 각각 1위와 2위를 차지하였다.</p>
  <p>개별 잔차 유전자 수준에서 idelalisib&nbsp;+&nbsp;vorinostat은 전체 18,238개 유전자 중 대표적인 FOXO1 하류 기억 표적인 <em>CCR7</em>(1위), <em>IL7R</em>(4위) 및 <em>CXCR4</em>(6위)를 최상위로 상승시켰으나, <em>FOXO1</em> 자체의 mRNA 발현은 거의 변하지 않았다(+0.0058). 이는 PI3K–AKT 억제가 <em>FOXO1</em> 전사량이 아닌 FOXO1 단백질의 탈인산화 및 핵 내 안정화를 조절한다는 기전과 일치한다<sup>2,8</sup>. MK-2206&nbsp;+&nbsp;vorinostat 조건에서는 조직상주 기억(T<sub>RM</sub>) 전사인자 <em>ZNF683</em>(HOBIT)이 전체 2위로 상승하였다<sup>5</sup>.</p>
</div>

<figure class="full-fig compact">
  {imgs['fig3']}
  <figcaption><strong class="fig-id">Fig. 3 | 신호 억제제와 저농도 vorinostat 병용의 시너지 분석.</strong> <strong>a</strong>, 초기 스크린에서 idelalisib&nbsp;+&nbsp;vorinostat의 예측 &Delta;Memory와 각 단독 처치 합산 기대치 비교. <strong>b</strong>, 단일 신호 억제제 대비 저농도 vorinostat 병용 시 디코더 독립 1단계 순일치도 변화.</figcaption>
</figure>

<figure class="full-fig compact">
  {imgs['fig4']}
  <figcaption><strong class="fig-id">Fig. 4 | 2단계 임상 전환 유사도와 1단계 디코더 독립 순위의 비교.</strong> 연속 발현량 기반 코사인 유사도 상위 10개 조건(좌)과 이산 토큰 기반 1단계 순일치도 상위 10개 조건(우)을 표적 계열별로 구분하였다.</figcaption>
</figure>

<div class="two-col">
  <h2>음성대조 보정, 반복 재현성 및 환자별 일반화</h2>
  <p>CellGemma의 확률적 샘플링(temperature&nbsp;=&nbsp;0.7) 분산을 평가하기 위해 핵심 3개 조건을 각 5회 독립 반복하고(Fig. 5), T세포 재프로그래밍과 무관한 FDA 승인 약물 20종(1.0&nbsp;&mu;M, 연구 방법 참조)으로 경험적 음성대조 분포를 구축하였다(Fig. 6a; Table 2). 음성대조 20종은 양의 평균 코사인 유사도(+0.0596&nbsp;&plusmn;&nbsp;0.0441; 1단계 순일치도&nbsp;=&nbsp;+7.3&nbsp;&plusmn;&nbsp;17.5; Fisher 오즈비 중앙값 1.00)를 보였으며, 초기 18개 패널 전체는 이를 유의하게 상회하지 못하였다(Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.347). 반면 idelalisib&nbsp;+&nbsp;vorinostat 5회 반복군은 5회 모두 양의 전환을 재현하며 음성대조 20종 대비 임상 전환 유사도(+0.1048&nbsp;&plusmn;&nbsp;0.0330; <em>P</em>&nbsp;=&nbsp;0.0176)와 1단계 순일치도(+21.0&nbsp;&plusmn;&nbsp;8.9; <em>P</em>&nbsp;=&nbsp;0.0446) 모두에서 유의하게 높았다. 또한 고농도 vorinostat 5.0&nbsp;&mu;M(Welch <em>P</em>&nbsp;=&nbsp;0.0038) 및 단독 idelalisib(1단계 순일치도 Welch <em>P</em>&nbsp;=&nbsp;0.0060) 대비 유의한 우위를 보였다. 다만 9개 유전자 2단계 &Delta;Memory 평균은 tahoe 디코더 희소성으로 인해 반복 간 편차를 보였다(&minus;0.0013&nbsp;&plusmn;&nbsp;0.0050).</p>
  <p>개별 환자 수준에서의 일반화를 확인하기 위해 비반응 환자 4명(ac03, ac04, ac11, ac22) 각각에 5개 조건(내부 음성대조 아스피린 1.0&nbsp;&mu;M 포함)을 독립 적용하고, 해당 환자를 제외한 Leave-One-Patient-Out(LOPO) 임상 벡터로 평가하였다(Fig. 6b; Table 2). Trametinib&nbsp;+&nbsp;vorinostat은 4명 전원에게서 양의 LOPO 임상 전환 유사도(+0.0596&nbsp;&plusmn;&nbsp;0.0161; 개별 환자 표적 기준 +0.1264&nbsp;&plusmn;&nbsp;0.0783)와 양의 1단계 순일치도(+33.8&nbsp;&plusmn;&nbsp;23.8 대 아스피린 &minus;25.8&nbsp;&plusmn;&nbsp;36.5; 대응표본 <em>t</em>-검정 <em>P</em>&nbsp;=&nbsp;0.0165)를 나타냈다. Idelalisib&nbsp;+&nbsp;vorinostat 역시 4명 전원 양의 LOPO 유사도(+0.0558&nbsp;&plusmn;&nbsp;0.0380)를 기록하였고, 단독 idelalisib도 아스피린 대비 유의하였으나(유사도 <em>P</em>&nbsp;=&nbsp;0.0268, 1단계 순일치도 <em>P</em>&nbsp;=&nbsp;0.0454), 단독 entinostat은 환자별 변동성이 컸다(4명 중 2명 양성; <em>P</em>&nbsp;=&nbsp;0.598).</p>
  <p>동시 병합 입력(co-prompt)이 단일 약물로 학습된 tahoe 디코더의 분포 외 조건에 해당한다는 한계를 검증하기 위해, 단일 약물 프롬프트만 2단계로 연속 적용하는 순차 추론을 수행하였다(Fig. 6c; Table 3). PI3K&delta; 억제를 선행한 idelalisib&nbsp;&rarr;&nbsp;vorinostat 조건은 누적 유사도 +0.0855, 1단계 순일치도 +33, &Delta;Memory +0.0355를 기록하였으나, 투여 순서를 뒤집은 vorinostat&nbsp;&rarr;&nbsp;idelalisib 조건은 기억 상승이 6.7배 감소(+0.0053)하고 1단계 순일치도도 음수(&minus;6)로 전환되었다. 선택적 HDAC1/3 억제제 entinostat으로 대체한 순차 idelalisib&nbsp;&rarr;&nbsp;entinostat은 전체 100회 추론 중 가장 높은 &Delta;Memory(+0.0662)를 탈진 표지자 증가 없이(&minus;0.0003) 달성하였고, 동시 병합 입력 idelalisib&nbsp;+&nbsp;entinostat은 전체 연구 최고 임상 전환 유사도(+0.1287, 음성대조 평균의 2.16배)를 나타냈다.</p>
</div>

<figure class="full-fig compact">
  {imgs['fig5']}
  <figcaption><strong class="fig-id">Fig. 5 | 핵심 3개 조건의 5회 독립 반복 재현성 평가 (<em>n</em>&nbsp;=&nbsp;5, 평균&nbsp;&plusmn;&nbsp;표준편차).</strong> <strong>a</strong>, Idelalisib&nbsp;+&nbsp;vorinostat(+0.1048&nbsp;&plusmn;&nbsp;0.0330)과 고농도 vorinostat 5.0&nbsp;&mu;M(+0.0233&nbsp;&plusmn;&nbsp;0.0307) 간 임상 전환 유사도 비교(Welch <em>P</em>&nbsp;=&nbsp;0.0038). <strong>b</strong>, Idelalisib&nbsp;+&nbsp;vorinostat(+21.0&nbsp;&plusmn;&nbsp;8.9)과 단독 idelalisib(&minus;3.6&nbsp;&plusmn;&nbsp;11.5) 간 1단계 순일치도 비교(Welch <em>P</em>&nbsp;=&nbsp;0.0060).</figcaption>
</figure>

<div class="table-wrap">
  <div class="table-caption">Table 2 | 20종 음성대조 분포 비교(Module A) 및 비반응 환자 4명 개별 Leave-One-Patient-Out 검증(Module B)</div>
  <table>
    <thead>
      <tr>
        <th>검증 모듈 및 처치 조건</th>
        <th class="ctr">표본 규모</th>
        <th class="num">임상 전환 유사도 (평균 &plusmn; SD)</th>
        <th class="num">1단계 순일치도 (평균 &plusmn; SD)</th>
        <th class="ctr">양성 비율</th>
        <th class="num">통계 검정</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>Module A: 음성대조 20종 (무관 FDA 약물, 1 &mu;M)</td><td class="ctr">20종</td><td class="num">+0.0596 &plusmn; 0.0441</td><td class="num">+7.3 &plusmn; 17.5</td><td class="ctr">12/20 (1단계)</td><td class="num">음성대조 기준</td>
      </tr>
      <tr>
        <td>Module A: 초기 18개 스크리닝 패널 전체</td><td class="ctr">18회</td><td class="num">+0.0628 &plusmn; 0.0389</td><td class="num">+10.7 &plusmn; 19.8*</td><td class="ctr">&mdash;</td><td class="num">Mann–Whitney <em>P</em> = 0.347</td>
      </tr>
      <tr class="emph">
        <td>Module A: Idelalisib + Vorinostat 반복군</td><td class="ctr">5회</td><td class="num">+0.1048 &plusmn; 0.0330</td><td class="num">+21.0 &plusmn; 8.9</td><td class="ctr">5/5 전원</td><td class="num"><em>P</em> = 0.0176 / 0.0446</td>
      </tr>
      <tr class="group-sep emph">
        <td>Module B (LOPO): Trametinib + Vorinostat</td><td class="ctr">환자 4명</td><td class="num">+0.0596 &plusmn; 0.0161</td><td class="num">+33.8 &plusmn; 23.8</td><td class="ctr">4/4 전원</td><td class="num">대응표본 <em>P</em> = 0.0165 (1단계)</td>
      </tr>
      <tr class="emph">
        <td>Module B (LOPO): Idelalisib + Vorinostat</td><td class="ctr">환자 4명</td><td class="num">+0.0558 &plusmn; 0.0380</td><td class="num">+10.5 &plusmn; 7.9</td><td class="ctr">4/4 유사도</td><td class="num">대응표본 <em>P</em> = 0.076 (1단계)</td>
      </tr>
      <tr>
        <td>Module B (LOPO): Idelalisib (1.0 &mu;M)</td><td class="ctr">환자 4명</td><td class="num">+0.0534 &plusmn; 0.0704</td><td class="num">+2.5 &plusmn; 23.0</td><td class="ctr">3/4 모두</td><td class="num">대응표본 <em>P</em> = 0.0268 (유사도)</td>
      </tr>
      <tr>
        <td>Module B (LOPO): Entinostat (1.0 &mu;M)</td><td class="ctr">환자 4명</td><td class="num">&minus;0.0102 &plusmn; 0.0990</td><td class="num">&minus;17.0 &plusmn; 50.4</td><td class="ctr">2/4 모두</td><td class="num">대응표본 <em>P</em> = 0.598</td>
      </tr>
      <tr>
        <td>Module B (LOPO): Aspirin (1.0 &mu;M, 음성대조)</td><td class="ctr">환자 4명</td><td class="num">+0.0065 &plusmn; 0.0539</td><td class="num">&minus;25.8 &plusmn; 36.5</td><td class="ctr">1/4 (1단계)</td><td class="num">동일 환자 대조</td>
      </tr>
    </tbody>
  </table>
  <div class="table-note">Module A는 20종 음성대조 대비 단측 Mann–Whitney U 검정(*비-5&nbsp;&mu;M 15개 조건의 평균값)을 적용하였다. Module B는 각 비반응 환자(ac03, ac04, ac11, ac22)를 제외한 LOPO 임상 벡터 기준으로 동일 환자 아스피린 대비 단측 대응표본 <em>t</em>-검정을 수행하였다.</div>
</div>

<figure class="full-fig">
  {imgs['fig6']}
  <figcaption><strong class="fig-id">Fig. 6 | 20종 음성대조 분포 보정, 개별 환자 일반화 및 순차 2단계 추론 검증.</strong> <strong>a</strong>, 무관 FDA 약물 20종 음성대조 분포(회색) 대비 단일 약물 패널(파랑), <em>n</em>&nbsp;=&nbsp;5 idelalisib&nbsp;+&nbsp;vorinostat 반복군(보라; 코사인 <em>P</em>&nbsp;=&nbsp;0.018, 1단계 <em>P</em>&nbsp;=&nbsp;0.045) 및 idelalisib&nbsp;+&nbsp;entinostat(주황 별, +0.129). <strong>b</strong>, 비반응 환자 4명 개별 LOPO 1단계 순일치도(trametinib&nbsp;+&nbsp;vorinostat 4명 전원 양성, 아스피린 대비 대응표본 <em>t</em>-검정 <em>P</em>&nbsp;=&nbsp;0.017). <strong>c</strong>, 순차 2단계 추론에서의 투여 순서 의존성과 idelalisib&nbsp;&rarr;&nbsp;entinostat의 기억 시그니처 상승.</figcaption>
</figure>

<div class="two-col">
  <h2>AlphaFold Kinome 3차원 인산화 지도 및 폐루프 검증</h2>
  <p>전사체 모델이 직접 관찰하지 못하는 번역 후 인산화 조절 기전을 규명하기 위해 EMBL-EBI AlphaFold Kinome<sup>15</sup>에서 CAR-T 기억(FOXO1, TCF7, LEF1, BACH2), 후성유전(HDAC1, HDAC2, HDAC3, TET2) 및 탈진(PRDM1, NR4A3, EGR2, TOX) 조절 단백질 12종의 3차원 키나아제–기질 인산화 예측(11종 단백질, 총 214개 인산화 부위; EGR2는 등록 부위 없음)을 추출하였다(Fig. 7a).</p>
  <p>인간 FOXO1(Q12778; 41개 부위)에서 AlphaFold Kinome은 세 곳의 정규 PI3K–AKT 핵 배출 인산화 부위를 높은 구조 신뢰도로 재현하였다(Fig. 7b): T24(신뢰도 3.57; AKT1/2/3 점수 0.65, SGK1 0.47), S256(2.85; AKT1 0.54, SGK1 0.36) 및 S319(2.67; AKT1 0.49, SGK1 0.41). 또한 바로 인접한 S325 부위(매우 높은 신뢰도 3.14)의 상위 키나아제로 GSK3B(0.51)와 CK1(CSNK1A1 0.44, CSNK1D 0.43)을 지목하였으며, AKT1은 HDAC1 S409(0.45) 또한 직접 인산화하는 것으로 예측되었다.</p>
  <p>12개 기질 전체 네트워크에서 인간 키나아제 점수를 합산한 결과, CK2&alpha;(CSNK2A1)가 8개 기질(고신뢰 부위 8곳, 합산 점수 8.64)을 아우르는 최상위 허브로 도출되었다. CSNK2A1은 Class I HDAC 효소 활성에 필수적인 C-말단 스위치인 HDAC1 S421/S423(0.73/0.71), HDAC2 S422(0.73) 및 HDAC3 S424(0.68) 전체와 말기 탈진 전사인자 TOX S220(0.49), LEF1 S42(0.50)를 동시에 인산화하는 것으로 나타났다. 아울러 CK1 계열(CSNK1D/A1/E)은 HDAC3 S424(0.60–0.63), TCF7 S37(0.45–0.49) 및 FOXO1 S325(0.40–0.44)에 수렴하였고, JNK1(MAPK8)은 NR4A3 T262(0.52) 및 PRDM1 S511(0.40)을 표적하였다.</p>
  <p>AlphaFold Kinome이 도출한 키나아제를 표적하는 임상 억제제 4종(silmitasertib[CK2], CHIR-99021[GSK3&beta;], umbralisib[이중 PI3K&delta;+CK1&epsilon;], GSK-650394[SGK1])을 PubChem 정규 SMILES로 검증하여 초기 폐루프 CellGemma 스크리닝(18회)을 수행하였다(Fig. 7c; Table 3). 4종 억제제는 모두 단독 처치 시 20종 음성대조 분포를 넘지 못하였다(silmitasertib <em>n</em>&nbsp;=&nbsp;5 유사도 +0.0037&nbsp;&plusmn;&nbsp;0.0419, <em>P</em>&nbsp;=&nbsp;0.988; umbralisib <em>n</em>&nbsp;=&nbsp;5 유사도 +0.0397&nbsp;&plusmn;&nbsp;0.0351, <em>P</em>&nbsp;=&nbsp;0.756; CHIR-99021 &minus;0.0303). 그러나 PI3K&delta; 억제를 선행하는 순차 2단계 처치에서는 HDAC 억제제와 동일한 선처리 법칙이 재현되었다. 초기 단일 순차 실행에서 idelalisib&nbsp;&rarr;&nbsp;silmitasertib은 임상 전환 유사도가 +0.0072에서 +0.0984로 상승하였고(1단계 순일치도&nbsp;=&nbsp;+16, &Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0003), 순차 idelalisib&nbsp;&rarr;&nbsp;CHIR-99021은 &Delta;Memory +0.0500과 함께 전체 병용 조건 중 가장 큰 탈진 감소(&Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0134; 순회춘 지수 +0.0634; 누적 유사도 +0.0888)를 달성하였다. 반면 동시 병합 입력에서는 효과가 소실되거나 탈진 표지자가 상승하였다.</p>
</div>

<figure class="full-fig">
  {imgs['fig7']}
  <figcaption><strong class="fig-id">Fig. 7 | AlphaFold Kinome 3차원 인산화 신호 지도 및 CellGemma 폐루프 검증.</strong> <strong>a</strong>, 11개 CAR-T 조절 단백질과 상위 키나아제 간 AlphaFold Kinome 점수 행렬(CSNK2A1의 HDAC1/2/3·TOX 집중, AKT1/SGK1의 FOXO1 표적, GSK3B의 FOXO1 S325 표적 및 CK1의 HDAC3/TCF7 표적). <strong>b</strong>, 인간 FOXO1 핵 배출 인산화 부위(T24, S249, S256, S319–S325)의 구조 신뢰도와 상위 키나아제. <strong>c</strong>, AlphaFold Kinome 도출 억제제의 단독 처치(점선 위) 대 PI3K&delta; 선처리 순차 병용(점선 아래) CellGemma 결과.</figcaption>
</figure>

<div class="table-wrap">
  <div class="table-caption">Table 3 | 초기 순차 2단계 단일 약물 추론 및 AlphaFold Kinome 도출 키나아제 억제제의 폐루프 스크리닝</div>
  <table>
    <thead>
      <tr>
        <th>처치 조건</th>
        <th class="ctr">추론 방식</th>
        <th class="num">임상 유사도</th>
        <th class="num">1단계 순일치도</th>
        <th class="num">&Delta; Memory</th>
        <th class="num">&Delta; Exhaustion</th>
        <th>기전 및 구조적 근거</th>
      </tr>
    </thead>
    <tbody>
      <tr class="emph">
        <td>Idelalisib &rarr; Entinostat</td><td class="ctr">순차 2단계</td><td class="num">+0.0413</td><td class="num">+5</td><td class="num">+0.0662</td><td class="num">&minus;0.0003</td><td>전체 100회 최고 &Delta;Memory; 선택적 HDAC1/3 억제</td>
      </tr>
      <tr class="emph">
        <td>Idelalisib &rarr; CHIR-99021</td><td class="ctr">순차 (Kinome)</td><td class="num">+0.0888</td><td class="num">+9</td><td class="num">+0.0500</td><td class="num">&minus;0.0134</td><td>FOXO1 T24/S319(AKT) + S325·Wnt(GSK3&beta;)</td>
      </tr>
      <tr class="emph">
        <td>Idelalisib &rarr; Silmitasertib</td><td class="ctr">순차 (Kinome)</td><td class="num">+0.0984</td><td class="num">+16</td><td class="num">+0.0054</td><td class="num">&minus;0.0003</td><td>PI3K&delta; 선처리 + CK2(HDAC1/2/3·TOX 허브)</td>
      </tr>
      <tr>
        <td>Idelalisib &rarr; Vorinostat</td><td class="ctr">순차 2단계</td><td class="num">+0.0855</td><td class="num">+33</td><td class="num">+0.0355</td><td class="num">+0.0103</td><td>역순 투여 대비 기억 시그니처 상승 6.7배</td>
      </tr>
      <tr>
        <td>Vorinostat &rarr; Idelalisib</td><td class="ctr">순차 (역순)</td><td class="num">+0.0975</td><td class="num">&minus;6</td><td class="num">+0.0053</td><td class="num">&minus;0.0006</td><td>순서 역전 시 1단계 순일치도 및 기억 상승 소실</td>
      </tr>
      <tr class="emph">
        <td>Idelalisib + Entinostat</td><td class="ctr">동시 병합</td><td class="num">+0.1287</td><td class="num">+14</td><td class="num">+0.0096</td><td class="num">+0.0045</td><td>전체 최고 임상 전환 유사도 (음성대조의 2.16배)</td>
      </tr>
      <tr class="group-sep">
        <td>Silmitasertib (1 &mu;M, <em>n</em> = 5)</td><td class="ctr">단독 (Kinome)</td><td class="num">+0.0037</td><td class="num">&minus;15.8</td><td class="num">+0.0058</td><td class="num">+0.0048</td><td>단독 처치 시 음성대조 미달 (Mann–Whitney <em>P</em> = 0.988)</td>
      </tr>
      <tr>
        <td>Umbralisib (1 &mu;M, <em>n</em> = 5)</td><td class="ctr">단독 (Kinome)</td><td class="num">+0.0397</td><td class="num">+3.2</td><td class="num">+0.0041</td><td class="num">+0.0189</td><td>단일 PI3K&delta;/CK1&epsilon; 억제제 음성대조 미달 (<em>P</em> = 0.756)</td>
      </tr>
    </tbody>
  </table>
</div>

<div class="two-col">
  <h2>다중 반복 FDR 검정, 외부 코호트 교차 검증 및 소거 벤치마크</h2>
  <p>순차 처방에서의 단일 실행 확률적 이상치를 배제하고 독립 코호트 일반화를 확인하기 위해 111회의 추가 CellGemma 추론(총 211회)을 수행하였다. 첫째, 5개 순차 2단계 처방과 동시 병합 idelalisib&nbsp;+&nbsp;entinostat의 <em>n</em>&nbsp;=&nbsp;5 독립 반복을 완료하여 전체 11개 <em>n</em>&nbsp;=&nbsp;5 처방에 대한 Benjamini–Hochberg 위발견율(BH-FDR) 보정을 적용하였다(Fig. 8a; Table 4). 둘째, Haradhvala 등<sup>16</sup>의 독립 외부 임상 코호트 GSE197268(총 30명의 primary 주입 산물, 품질관리 통과 99,130세포; CD28z axi-cel 17명 및 4-1BBz tisa-cel 13명)에서 교차 검증을 수행하였다(Fig. 8b). 셋째, 정보 누출이 없는 소거 ROC/AUPRC 벤치마크와 tahoe 평균 이동 기준선을 차감한 10,000회 유전자 라벨 순열 검정을 수행하였다(Fig. 8c).</p>
  <p><em>n</em>&nbsp;=&nbsp;5 다중 반복 검정 결과 AlphaFold Kinome 유도 순차 처방의 통계적 견고성과 단일 실행 이상치가 명확히 분리되었다(Fig. 8a; Table 4). GSE151511의 11개 <em>n</em>&nbsp;=&nbsp;5 처방 중 순차 idelalisib&nbsp;&rarr;&nbsp;CHIR-99021이 전체 1위 임상 전환 유사도(+0.1264&nbsp;&plusmn;&nbsp;0.0415; Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.0077, BH-FDR <em>q</em>&nbsp;=&nbsp;0.0845, Cohen's <em>d</em>&nbsp;=&nbsp;1.53; 1단계 +23.0&nbsp;&plusmn;&nbsp;21.4; &Delta;Memory +0.0317)를 기록하였고, idelalisib&nbsp;+&nbsp;vorinostat(+0.1048&nbsp;&plusmn;&nbsp;0.0330; <em>P</em>&nbsp;=&nbsp;0.0176, <em>q</em>&nbsp;=&nbsp;0.0966)과 순차 idelalisib&nbsp;&rarr;&nbsp;silmitasertib(+0.1016&nbsp;&plusmn;&nbsp;0.0342; <em>P</em>&nbsp;=&nbsp;0.0301, <em>q</em>&nbsp;=&nbsp;0.110; &Delta;Memory +0.0327, <em>P</em>&nbsp;=&nbsp;0.0252)이 뒤를 이었다. 정방향 순차 idelalisib&nbsp;&rarr;&nbsp;vorinostat은 디코더 독립 1단계 순일치도 1위(+38.8&nbsp;&plusmn;&nbsp;15.7; <em>P</em>&nbsp;=&nbsp;0.0024, 엄격 BH-FDR <em>q</em>&nbsp;=&nbsp;0.0264)를 기록하며 역순 vorinostat&nbsp;&rarr;&nbsp;idelalisib(+11.2&nbsp;&plusmn;&nbsp;15.6)을 직접 검정에서 유의하게 상회하였다(Cohen's <em>d</em>&nbsp;=&nbsp;1.76, Welch <em>P</em>&nbsp;=&nbsp;0.0119, Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.0159). 반면 단일 실행에서 높았던 분포 외 동시 입력 idelalisib&nbsp;+&nbsp;entinostat은 5회 반복에서 +0.0329&nbsp;&plusmn;&nbsp;0.0730(<em>P</em>&nbsp;=&nbsp;0.815)으로 하락하여 우연적 스파이크로 판별되었고, 순차 idelalisib&nbsp;&rarr;&nbsp;entinostat은 완만한 비유의 경향(+0.0690&nbsp;&plusmn;&nbsp;0.0170, <em>P</em>&nbsp;=&nbsp;0.282; &Delta;Memory +0.0291)을 보였으며, 단일 약물 4종은 모두 유의성을 통과하지 못하였다(<em>P</em>&nbsp;&ge;&nbsp;0.487, <em>q</em>&nbsp;&ge;&nbsp;0.765).</p>
  <p>독립 외부 코호트 GSE197268<sup>16</sup>의 임상 반응 벡터(R&nbsp;&minus;&nbsp;NR)는 상위 500개 임상 차등 유전자 기준 GSE151511과 강하게 일치하였다(전체 30명 Pearson <em>r</em>&nbsp;=&nbsp;+0.3944, <em>P</em>&nbsp;=&nbsp;4.72&nbsp;&times;&nbsp;10<sup>&minus;20</sup>, Spearman &rho;&nbsp;=&nbsp;+0.4106; axi-cel CD28z <em>r</em>&nbsp;=&nbsp;+0.3744, <em>P</em>&nbsp;=&nbsp;4.43&nbsp;&times;&nbsp;10<sup>&minus;18</sup>; tisa-cel 4-1BBz <em>r</em>&nbsp;=&nbsp;+0.1647, <em>P</em>&nbsp;=&nbsp;2.16&nbsp;&times;&nbsp;10<sup>&minus;4</sup>, tisa-cel 반응군은 높은 기저 Memory/FOXO1[+0.0512]과 낮은 Exhaustion[&minus;0.0484]을 나타냄). 다만 생물학적으로 상이한 CD28z와 4-1BBz 산물을 하나의 혼합 기준선(All-30)으로 단순 합산하였을 때 10종 외부 음성대조 평균이 상승(+0.0856&nbsp;&plusmn;&nbsp;0.0948)하여 혼합군 전체 비교(<em>P</em>&nbsp;=&nbsp;0.763)와 비층화 순위 상관(<em>r</em>&nbsp;=&nbsp;&minus;0.052)이 교란되었다. 반면 CAR 공자극 도메인별로 층화한 평가(Fig. 8b; Table 4)에서는 순차 idelalisib&nbsp;&rarr;&nbsp;CHIR-99021이 네 개 독립 층위 전부에서 1위를 차지하였으며, 양 플랫폼의 <em>n</em>&nbsp;=&nbsp;5 외부 반복 검증에서도 아스피린(<em>n</em>&nbsp;=&nbsp;5) 대비 일관된 우위가 확인되었다. Axi-cel CD28z에서는 +0.1904&nbsp;&plusmn;&nbsp;0.0594(5/5 양성, 1단계 +33.4&nbsp;&plusmn;&nbsp;27.0)로 아스피린(+0.0329&nbsp;&plusmn;&nbsp;0.0318)과 겹침 없이 완벽 분리되었고(Cohen's <em>d</em>&nbsp;=&nbsp;3.31, Welch <em>P</em>&nbsp;=&nbsp;0.0009, Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.0040; <em>n</em>&nbsp;=&nbsp;5 잔차 순열 +0.2544, <em>z</em>&nbsp;=&nbsp;+5.67, <em>P</em><sub>perm</sub>&nbsp;=&nbsp;0.0001 대 아스피린 <em>P</em><sub>perm</sub>&nbsp;=&nbsp;0.159), 이질적 4-1BBz tisa-cel에서도 5/5 양의 전환(+0.1044&nbsp;&plusmn;&nbsp;0.0809, 1단계 +39.8&nbsp;&plusmn;&nbsp;33.3, &Delta;Memory +0.0225 대 아스피린 +0.0022; 잔차 순열 +0.1439, <em>z</em>&nbsp;=&nbsp;+3.26, <em>P</em><sub>perm</sub>&nbsp;=&nbsp;0.0015; 아스피린 대비 <em>d</em>&nbsp;=&nbsp;0.91, Welch <em>P</em>&nbsp;=&nbsp;0.096)을 유지하였다. 순차 idelalisib&nbsp;&rarr;&nbsp;entinostat 역시 초회 검증에서 양 제품 모두 높은 1단계 일치도를 보였다(axi-cel 유사도 +0.1740, 1단계 +74; tisa-cel 1단계 +89).</p>
  <p>음성대조 분포만으로 표준화한 비누출 소거 벤치마크(Fig. 8c)에서 정방향 PI3K&delta; 선처리 처방과 20종 FDA 대조군을 구분하는 AUROC는 tahoe 평균 이동 기준선(0.500, AUPRC 0.200)에서 &Delta;Memory 단독(0.660), 1단계 순일치도 단독(0.710), 2단계 코사인 단독(0.770, <em>P</em>&nbsp;=&nbsp;0.035), 이중 단계(0.780, <em>P</em>&nbsp;=&nbsp;0.030, Precision@3&nbsp;=&nbsp;0.67), 3지표 복합 점수(AUROC&nbsp;=&nbsp;0.810, 95% CI 0.62–0.96, <em>P</em>&nbsp;=&nbsp;0.0176) 순으로 단조 증가하였다. 평균을 취하지 않은 개별 실행 수준(25회 대 20회)에서도 복합 점수는 AUROC&nbsp;=&nbsp;0.772(AUPRC&nbsp;=&nbsp;0.782, Precision@3&nbsp;=&nbsp;1.00, <em>P</em>&nbsp;=&nbsp;0.0010)를, 후보군 내부 비교(순차 4종 대 기타 7종)에서는 AUROC&nbsp;=&nbsp;0.964(<em>P</em>&nbsp;=&nbsp;0.0061)를 달성하였다. 또한 10,000회 유전자 라벨 순열 검정에서 tahoe 평균 이동 기준선은 모든 코호트에서 비유의하였으나(GSE151511 <em>P</em>&nbsp;=&nbsp;0.133; axi-cel <em>P</em>&nbsp;=&nbsp;0.363; tisa-cel <em>P</em>&nbsp;=&nbsp;0.275), idelalisib&nbsp;&rarr;&nbsp;CHIR-99021(<em>n</em>&nbsp;=&nbsp;5 합의 벡터)은 평균 이동 2배를 차감한 순수 잔차에서도 신호의 99.5%를 유지하였다(잔차 코사인 +0.1457, <em>z</em>&nbsp;=&nbsp;+3.27, <em>P</em><sub>perm</sub>&nbsp;=&nbsp;0.0010).</p>
</div>

<figure class="full-fig">
  {imgs['fig8']}
  <figcaption><strong class="fig-id">Fig. 8 | <em>n</em>&nbsp;=&nbsp;5 반복 BH-FDR 검정, 외부 코호트 GSE197268 층화 교차 검증 및 비누출 소거 ROC 벤치마크.</strong> <strong>a</strong>, 20종 FDA 음성대조 분포(음영, +0.060&nbsp;&plusmn;&nbsp;0.044) 대비 핵심 처방의 <em>n</em>&nbsp;=&nbsp;5 반복 임상 전환 유사도(막대 평균&nbsp;&plusmn;&nbsp;표준편차, 점 개별 실행) 및 1단계 순서 의존성 검정(<em>d</em>&nbsp;=&nbsp;1.76, Welch <em>P</em>&nbsp;=&nbsp;0.012). <strong>b</strong>, 독립 외부 코호트 GSE197268(30명, 99,130세포)을 axi-cel(CD28z, 파랑)과 tisa-cel(4-1BBz, 청록)로 층화한 검증 결과 및 10,000회 순열 <em>P</em>-값(점선은 각 코호트의 평균 이동 기준선). <strong>c</strong>, 단일 지표 및 기준선(0.500) 대비 복합 CellGemma 점수의 비누출 소거 ROC 곡선(처방 수준 AUROC&nbsp;=&nbsp;0.810, 개별 실행 0.772).</figcaption>
</figure>

<div class="table-wrap">
  <div class="table-caption">Table 4 | 통합 <em>n</em> = 5 BH-FDR 검정(GSE151511), 외부 코호트 GSE197268 제품별 검증 및 10,000회 순열 검정 요약</div>
  <table>
    <thead>
      <tr>
        <th>처방 (GSE151511 <em>n</em> = 5)</th>
        <th class="num">GSE151511 유사도 (<em>P</em> / <em>q</em>)</th>
        <th class="num">GSE151511 1단계 (<em>P</em> / <em>q</em>)</th>
        <th class="num">순수 잔차 <em>P</em><sub>perm</sub></th>
        <th class="num">GSE197268 Axi-cel</th>
        <th class="num">GSE197268 Tisa-cel</th>
      </tr>
    </thead>
    <tbody>
      <tr class="emph">
        <td>순차: Idelalisib &rarr; CHIR-99021</td><td class="num">+0.1264 (0.008 / 0.085)</td><td class="num">+23.0 (0.063 / 0.231)</td><td class="num">0.0010 (<em>z</em>=+3.27)</td><td class="num">+0.1904 (<em>n</em>=5, <em>P</em>=0.0009)</td><td class="num">+0.1044 (<em>n</em>=5, <em>P</em><sub>perm</sub>=0.0015)</td>
      </tr>
      <tr class="emph">
        <td>병합: Idelalisib + Vorinostat</td><td class="num">+0.1048 (0.018 / 0.097)</td><td class="num">+21.0 (0.045 / 0.231)</td><td class="num">0.0078 (<em>z</em>=+2.60)</td><td class="num">+0.1266 (<em>P</em>=0.0030)</td><td class="num">&minus;0.0484 (1단계 &minus;13)</td>
      </tr>
      <tr class="emph">
        <td>순차: Idelalisib &rarr; Silmitasertib</td><td class="num">+0.1016 (0.030 / 0.110)</td><td class="num">+12.2 (0.188 / 0.518)</td><td class="num">0.0117 (<em>z</em>=+2.40)</td><td class="num">+0.0856 (1단계 +27)</td><td class="num">&minus;0.0232 (1단계 +53)</td>
      </tr>
      <tr class="emph">
        <td>순차: Idelalisib &rarr; Vorinostat*</td><td class="num">+0.0854 (0.096 / 0.211)</td><td class="num">+38.8 (0.002 / 0.026)</td><td class="num">0.0269 (<em>z</em>=+1.98)</td><td class="num">+0.0803 (전체 30명)</td><td class="num">&mdash;</td>
      </tr>
      <tr>
        <td>순차: Vorinostat &rarr; Idelalisib (역순)</td><td class="num">+0.0895 (0.074 / 0.204)</td><td class="num">+11.2 (0.282 / 0.620)</td><td class="num">0.0203 (<em>z</em>=+2.10)</td><td class="num">+0.0394 (전체 30명)</td><td class="num">&mdash;</td>
      </tr>
      <tr>
        <td>순차: Idelalisib &rarr; Entinostat</td><td class="num">+0.0690 (0.282 / 0.517)</td><td class="num">+3.8 (0.683 / 0.835)</td><td class="num">0.0586 (<em>z</em>=+1.57)</td><td class="num">+0.1740 (<em>P</em>=0.0005)</td><td class="num">+0.0670 (1단계 +89)</td>
      </tr>
      <tr>
        <td>병합: Idelalisib + Entinostat</td><td class="num">+0.0329 (0.815 / 0.988)</td><td class="num">+1.6 (0.671 / 0.835)</td><td class="num">&mdash;</td><td class="num">+0.0587 (1단계 +5)</td><td class="num">+0.1643 (<em>P</em>=0.0006)</td>
      </tr>
      <tr class="group-sep">
        <td>단독: Idelalisib / Silmitasertib (<em>n</em>=5)</td><td class="num">+0.0610 / +0.0037 (ns)</td><td class="num">&minus;3.6 / &minus;15.8 (ns)</td><td class="num">&mdash;</td><td class="num">아스피린(<em>n</em>=5) +0.0329</td><td class="num">아스피린(<em>n</em>=5) +0.0392</td>
      </tr>
    </tbody>
  </table>
  <div class="table-note">GSE151511 <em>P</em>-값은 20종 음성대조 대비 단측 Mann–Whitney U 검정이며, <em>q</em>-값은 전체 11개 <em>n</em>&nbsp;=&nbsp;5 처방(umbralisib 및 vorinostat 5&nbsp;&mu;M 포함, 모두 <em>q</em>&nbsp;=&nbsp;0.988)에 Benjamini–Hochberg FDR을 적용하였다. 순수 잔차 <em>P</em><sub>perm</sub>은 평균 이동을 차감한 합의 벡터의 10,000회 순열 검정 결과이다. *정방향 대 역방향 1단계 순서 검정(<em>n</em>&nbsp;=&nbsp;5): <em>d</em>&nbsp;=&nbsp;1.76, Welch <em>P</em>&nbsp;=&nbsp;0.0119.</div>
</div>

<div class="two-col">
  <h2>고찰</h2>
  <p>AlphaFold Kinome의 3차원 인산화 예측<sup>15</sup>과 CellGemma 단일세포 전사체 모델링<sup>13</sup>을 두 독립 임상 CAR-T 코호트<sup>1,16</sup>와 총 211회 추론에 걸쳐 결합한 결과, 탈진 CAR-T 세포의 약물 재프로그래밍에 관한 일관된 다중 스케일 계층 원리가 확인되었다. 범용 HDAC(vorinostat), 선택적 HDAC1/3(entinostat), CK2(silmitasertib) 및 GSK3&beta;(CHIR-99021) 등 네 가지 하류 표적 모두 단독 처치로는 <em>n</em>&nbsp;=&nbsp;5 반복에서 20종 음성대조를 넘지 못하였으나(<em>P</em>&nbsp;&ge;&nbsp;0.487), PI3K&delta; 억제를 선행하는 순차 처치에서는 일관된 임상 방향 전환이 유도되었다. AlphaFold Kinome은 이러한 순서 의존성의 생화학적 배경을 설명한다. 상류 AKT1/2/3가 FOXO1 T24, S256, S319에서 핵 배출 인산화를 개시한 뒤 GSK3&beta;/CK1이 S325에서 세포질 잔류를 고착화하며, CK2&alpha;(CSNK2A1)가 Class I HDAC1/2/3 효소 활성과 TOX 인산화를 유지한다. 따라서 상류 PI3K–AKT 축을 먼저 차단한 뒤 GSK3&beta;를 억제하는 순차 idelalisib&nbsp;&rarr;&nbsp;CHIR-99021(GSE151511, GSE197268 전체, axi-cel CD28z 및 tisa-cel 4-1BBz 네 층위 전부 1위)은 홍해파리에서 확장된 Wnt 및 FoxO 축<sup>12</sup>과 구조적·전사체적으로 일치한다.</p>
  <p>아울러 본 검증 스위트는 세포 파운데이션 모델 활용 시 필수적인 두 가지 방법론적 안전장치를 입증하였다. 첫째, 단일 실행(<em>n</em>&nbsp;=&nbsp;1)의 우연적 고득점은 신뢰하기 어렵다. 분포 외 동시 병합 idelalisib&nbsp;+&nbsp;entinostat이 +0.1287(<em>n</em>&nbsp;=&nbsp;1)에서 +0.0329(<em>n</em>&nbsp;=&nbsp;5)로 급락한 사실은 다중 반복, BH-FDR 보정 및 평균 이동 차감 순열 검정이 필수임을 보여준다. 둘째, 공자극 도메인이 다른 CAR-T 산물(CD28z axi-cel과 4-1BBz tisa-cel)을 단순 합산하면 외부 평가가 교란되나(<em>P</em>&nbsp;=&nbsp;0.763)<sup>16</sup>, 제품별 층화 평가에서는 양 플랫폼을 아우르는 교차 효능이 선명하게 복원되었다.</p>
  <p>본 연구는 네 가지 한계를 가진다. 첫째, 실험적(wet-lab) 검증이 수행되지 않았으므로 실제 FOXO1 핵 전위, 표면 CAR 안정성, ATAC-seq 크로마틴 접근성 및 종양 살상력을 직접 입증하지 못한다. 둘째, 본 연구에서 임상 검증을 CD28z와 4-1BBz를 포괄하는 두 독립 LBCL 코호트(38명, 131,590세포)로 확장하였으나, 고형암 및 자가면역 CAR-T 코호트로의 추가 검증이 필요하다. 셋째, 암세포주 기반 tahoe 디코더는 소수 림프구 마커 평균의 반복 간 희소성을 유발하므로 일차 인간 T세포 전용 디코더 미세조정이 요구된다. 넷째, 단일 시점 예측은 일시적 약물 노출 후 세척(wash-out)을 통한 살상력 회복 동역학을 반영하지 못한다.</p>
  <p>이러한 예측을 실험적으로 검증하기 위해 다음의 4단계 후속 실험 설계를 제안한다. (1) 일차 인간 CD19-28z 및 CD19-BBz CAR-T 세포에 4회 연속 NALM6 종양 항원 자극을 가하여 말기 탈진 모델을 구축하고, (2) 48시간 펄스 조건으로 순차 idelalisib(1&nbsp;&mu;M)&nbsp;&rarr;&nbsp;CHIR-99021(1&nbsp;&mu;M), idelalisib&nbsp;&rarr;&nbsp;silmitasertib(1&nbsp;&mu;M), idelalisib&nbsp;&rarr;&nbsp;entinostat(0.5&nbsp;&mu;M), idelalisib&nbsp;&rarr;&nbsp;vorinostat(0.5&nbsp;&mu;M), 역순 처치 및 DMSO 대조군을 비교한 뒤 24시간 약물 세척을 수행한다. 이어서 (3) 웨스턴블롯으로 phospho-FOXO1(T24, S256, S325) 및 phospho-HDAC3(S424) 감소를 확인하고 이미징 유세포분석(FOXO1 핵 전위), 유세포분석(TCF7·CCR7·IL7R 대 PD-1·TIM-3·TOX), <em>TCF7</em>/<em>CCR7</em> ATAC-seq 및 IncuCyte 연속 종양 살상력을 정량하며, (4) NSG 이종이식 종양 모델에서 체내 증식, 장기 지속성 및 항종양 효능을 평가한다.</p>
</div>

<div class="methods-sep">
  <h2>연구 방법 (Methods)</h2>
  <div class="two-col">
    <p><strong>임상 단일세포 코호트 전처리.</strong> 탐색 코호트 GSE151511<sup>1</sup>에서 항-CD19 axi-cel 주입 산물 완전관해 4명(ac05, ac08, ac09, ac12)과 질병진행 4명(ac03, ac04, ac11, ac22; 32,460세포)을 추출하였다. 외부 검증 코호트 GSE197268<sup>16</sup>에서는 Haradhvala 등 보충표 1을 기준으로 반응 평가 가능한 primary 주입 산물 30명 전원(부분반응 Axi-P-05, 주입 산물 부재 Axi-N-06 및 재투여 Patient29-retreatment 제외; axi-cel CD28z 17명[R 11, NR 6] 및 tisa-cel 4-1BBz 13명[R 5, NR 8]; 동일 품질관리[유전자 &ge;200개, 미토콘드리아 &lt;15%] 통과 99,130/173,011세포)을 동일한 18,238개 유전자 공간에 정렬하여 library-size 정규화(10<sup>4</sup>) 및 log1p 변환을 적용하였다.</p>
    <p><strong>CellGemma 추론 및 음성대조 약물군.</strong> 총 211회의 섭동 추론은 로컬 Apple Silicon(M6, 24&nbsp;GB 통합 메모리)에서 google/cellgemma-e4b의 8-bit MLX 양자화 모델(galinilin/cellgemma-e4b-MLX-8bit, temperature&nbsp;=&nbsp;0.7, 최대 1,024 토큰)과 공식 PyTorch 3층 MLP ExpressionDecoder(decoders/tahoe/)로 수행하였다. 모든 약물 구조는 PubChem 기준으로 RDKit Canonical Isomeric SMILES로 정규화하였다(add_special_tokens=False). GSE151511 음성대조 20종(1.0&nbsp;&mu;M)은 aspirin, acetaminophen, ibuprofen, caffeine, penicillin G, amoxicillin, ciprofloxacin, fluconazole, acyclovir, omeprazole, loratadine, cetirizine, amlodipine, lisinopril, atorvastatin, furosemide, hydrochlorothiazide, diazepam, ondansetron 및 saccharin으로 구성하였으며, 이 중 10종을 GSE197268 전체 30명 기준선에도 추가 적용하였다.</p>
    <p><strong>AlphaFold Kinome 3차원 인산화 분석.</strong> EMBL-EBI AlphaFold Database REST API(alphafold.ebi.ac.uk/api/kinase-annotations; CC BY-NC 4.0)<sup>15</sup>에서 인간 UniProt 12종(FOXO1 Q12778, TCF7 P36402, LEF1 Q9UJU2, BACH2 Q9BYV9, HDAC1 Q13547, HDAC2 Q92769, HDAC3 O15379, TET2 Q6N021, PRDM1 O75626, NR4A3 Q92570, EGR2 P11161[부위 없음], TOX O94900)의 사전 계산된 3차원 키나아제–기질 인산화 예측을 수집하여 점수 0.30 이상 및 고신뢰(0.50 이상) 부위를 집계하였다.</p>
    <p><strong>정량 지표, 소거 벤치마크 및 통계 분석.</strong> 임상 전환 유사도는 상위 500개 임상 차등 유전자에 대해 산출하였으며, 디코더 독립 1단계 순일치도는 상위·하위 500개 임상 유전자 대비 일치 토큰 수에서 불일치 토큰 수를 차감하여 계산하였다. 통계 검정에는 단측 Mann–Whitney U 검정과 11개 <em>n</em>&nbsp;=&nbsp;5 처방 대상 Benjamini–Hochberg FDR 보정, Welch <em>t</em>-검정, Cohen's <em>d</em>, 대응표본 <em>t</em>-검정(LOPO) 및 전체·평균이동 차감 잔차 벡터 대상 10,000회 유전자 라벨 순열 검정을 사용하였다. 비누출 ROC/AUPRC 소거 평가는 20종 음성대조 분포만으로 표준화하였다(2,000회 층화 부트스트랩 95% 신뢰구간).</p>
    <p><strong>데이터 및 코드 공개 (Data and code availability).</strong> 임상 단일세포 데이터는 NCBI GEO(GSE151511, GSE197268)에서, AlphaFold Kinome 3차원 인산화 예측은 EMBL-EBI(alphafold.ebi.ac.uk)에서 공개 접근 가능하다. 본 연구의 전체 분석 코드와 결과 파일은 https://github.com/syntechkorea/turritopsis-cart-rejuvenation에 공개되어 있다(연계 CRISPR/사이토카인 벤치마크: https://github.com/syntechkorea/cart-vs-cellgemma).</p>
  </div>
</div>

<div class="refs-section">
  <h2>참고문헌 (References)</h2>
  <ol class="refs">
    <li>Deng, Q. et al. Characteristics of anti-CD19 CAR T cell infusion products associated with efficacy and toxicity in patients with large B cell lymphomas. <em>Nat. Med.</em> <strong>26</strong>, 1878–1887 (2020). doi:10.1038/s41591-020-1061-7</li>
    <li>Doan, A. E. et al. FOXO1 is a master regulator of memory programming in CAR T cells. <em>Nature</em> <strong>629</strong>, 211–218 (2024). doi:10.1038/s41586-024-07300-8</li>
    <li>Jung, I.-Y. et al. BLIMP1 and NR4A3 transcription factors reciprocally regulate antitumor CAR T cell stemness and exhaustion. <em>Sci. Transl. Med.</em> <strong>14</strong>, eabn7336 (2022). doi:10.1126/scitranslmed.abn7336</li>
    <li>Jung, I.-Y. et al. Type I interferon signaling via the EGR2 transcriptional regulator potentiates CAR T cell–intrinsic dysfunction. <em>Cancer Discov.</em> <strong>13</strong>, 1636–1655 (2023). doi:10.1158/2159-8290.CD-22-1175</li>
    <li>Jung, I.-Y. et al. Tissue-resident memory CAR T cells with stem-like characteristics display enhanced efficacy against solid and liquid tumors. <em>Cell Rep. Med.</em> <strong>4</strong>, 101053 (2023). doi:10.1016/j.xcrm.2023.101053</li>
    <li>Funk, C. R. et al. PI3K&delta;/&gamma; inhibition promotes human CART cell epigenetic and metabolic reprogramming to enhance antitumor cytotoxicity. <em>Blood</em> <strong>139</strong>, 523–537 (2022). doi:10.1182/blood.2021011597</li>
    <li>Petersen, C. T. et al. Improving T-cell expansion and function for adoptive T-cell therapy using ex vivo treatment with PI3K&delta; inhibitors and VIP antagonists. <em>Blood Adv.</em> <strong>2</strong>, 210–223 (2018). doi:10.1182/bloodadvances.2017011254</li>
    <li>Klebanoff, C. A. et al. Inhibition of AKT signaling uncouples T cell differentiation from expansion for receptor-engineered adoptive immunotherapy. <em>JCI Insight</em> <strong>2</strong>, e95103 (2017). doi:10.1172/jci.insight.95103</li>
    <li>Urak, R. et al. Ex vivo Akt inhibition promotes the generation of potent CD19CAR T cells for adoptive immunotherapy. <em>J. Immunother. Cancer</em> <strong>5</strong>, 26 (2017). doi:10.1186/s40425-017-0227-4</li>
    <li>Verma, V. et al. MEK inhibition reprograms CD8<sup>+</sup> T lymphocytes into memory stem cells with potent antitumor effects. <em>Nat. Immunol.</em> <strong>22</strong>, 53–66 (2021). doi:10.1038/s41590-020-00818-9</li>
    <li>Weber, E. W. et al. Transient rest restores functionality in exhausted CAR-T cells through epigenetic remodeling. <em>Science</em> <strong>372</strong>, eaba1786 (2021). doi:10.1126/science.aba1786</li>
    <li>Grigorenko, A. P., Gusev, F. E., Rogaev, E. I. et al. Genome reprogramming drives life cycle reversal and organismal rejuvenation. <em>Cell</em> (2026). doi:10.1016/j.cell.2026.10.048</li>
    <li>Wang, E., Mahmoudieh, P., June, C. H., Baker, D. J., Azizi, S. et al. Predicting transcriptional responses to diverse perturbations with CellGemma. <em>bioRxiv</em> (2026). doi:10.64898/2026.12.02.770332</li>
    <li>Fraietta, J. A., Jung, I.-Y. et al. TET2 regulates early and late transitions in exhausted CD8<sup>+</sup> T cell differentiation and limits CAR T cell function. <em>Sci. Adv.</em> <strong>10</strong>, eadp9371 (2024). doi:10.1126/sciadv.adp9371</li>
    <li>Basu, S., Zielinski, M., Assael, Y., Curran, J., Nurse, P., Kohli, P. et al. Structure-based prediction of kinase signalling across evolution. <em>bioRxiv</em> (2026). doi:10.64898/2026.12.10.772706</li>
    <li>Haradhvala, N. J. et al. Distinct cellular dynamics associated with response to CAR-T therapy for refractory B cell lymphoma. <em>Nat. Med.</em> <strong>28</strong>, 1848–1859 (2022). doi:10.1038/s41591-022-01959-0</li>
  </ol>
</div>

</body>
</html>
"""


def render_pdf(html_path: Path, pdf_path: Path) -> None:
    cmd = [
        CHROME_BIN,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(f"Chrome PDF failed ({res.returncode}): {res.stderr}")
    print(f"[Rendered] {pdf_path} ({pdf_path.stat().st_size / 1024:.1f} KB)")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    imgs = {
        "ga": img_data_uri("figures/graphical_abstract.jpg"),
        "fig1": inline_svg("figures/fig1_dose_response_curves.svg", "f1"),
        "fig2": inline_svg("figures/fig2_pareto_tradeoff.svg", "f2"),
        "fig3": inline_svg("figures/fig3_dual_drug_synergy.svg", "f3"),
        "fig4": inline_svg("figures/fig4_stage1_and_clinical_alignment.svg", "f4"),
        "fig5": inline_svg("figures/fig5_replicate_validation.svg", "f5"),
        "fig6": inline_svg("figures/fig6_biorxiv_validation.svg", "f6"),
        "fig7": inline_svg("figures/fig7_alphafold_kinome_multiscale.svg", "f7"),
        "fig8": inline_svg("figures/fig8_scie_cross_cohort_and_benchmark.svg", "f8"),
    }

    en_html = OUT_DIR / "Turritopsis_CART_Rejuvenation_Preprint_EN.html"
    en_pdf = OUT_DIR / "Turritopsis_CART_Rejuvenation_Preprint_EN.pdf"
    en_html.write_text(build_english_html(imgs), encoding="utf-8")
    render_pdf(en_html, en_pdf)

    kr_html = OUT_DIR / "Turritopsis_CART_Rejuvenation_Preprint_KR.html"
    kr_pdf = OUT_DIR / "Turritopsis_CART_Rejuvenation_Preprint_KR.pdf"
    kr_html.write_text(build_korean_html(imgs), encoding="utf-8")
    render_pdf(kr_html, kr_pdf)


if __name__ == "__main__":
    main()
