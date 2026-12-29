"""Build authentic Nature-style English and Korean PDF manuscripts.

Design principles modeled directly after published Nature / Nature Medicine articles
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
    content: "github.com/syntechkorea/turritopsis-cart-rejuvenation";
    font-family: "Helvetica Neue", Arial, sans-serif;
    font-size: 6.6pt;
    color: #777777;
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
  margin-bottom: 3pt;
}
.affiliations {
  font-family: "Helvetica Neue", Arial, "Apple SD Gothic Neo", sans-serif;
  font-size: 7.2pt;
  color: #444444;
  margin-bottom: 10pt;
  line-height: 1.42;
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

<div class="authors">Taewoo Koo<sup>1*</sup></div>
<div class="affiliations">
  <sup>1</sup>Independent Computational Immunology Research, Suwon, Republic of Korea. <sup>*</sup>Code and data: github.com/syntechkorea/turritopsis-cart-rejuvenation (companion CRISPR/cytokine benchmark: github.com/syntechkorea/cart-vs-cellgemma).
</div>

<div class="abstract">
  <p>T-cell exhaustion limits durable clinical responses to chimeric antigen receptor (CAR) T-cell therapy, whereas permanent genome editing imposes safety and manufacturing barriers across <em>ex vivo</em> and <em>in vivo</em> platforms. Recent work in the hydrozoan <em>Turritopsis dohrnii</em> showed that RAS/PI3K–AKT attenuation, Wnt-associated renewal, and histone deacetylase inhibition (vorinostat) converge on conserved FoxO signaling to reverse differentiated cell states. Here we integrate 3D structural kinase–substrate phosphorylation mapping (AlphaFold Kinome; 214 phosphosites across 12 CAR-T regulators) with single-cell-derived virtual perturbation modeling (CellGemma; 100 perturbations on progressive-disease [PD] CD19 CAR-T infusion products from GSE151511, 32,460 cells) to identify reversible partial-reprogramming regimens. Whereas single-agent screens did not surpass an empirical null of 20 unrelated FDA-approved drugs (<em>P</em>&nbsp;=&nbsp;0.347), dual PI3K&delta; and low-dose HDAC inhibition (idelalisib&nbsp;+&nbsp;vorinostat; <em>n</em>&nbsp;=&nbsp;5 replicates) significantly outperformed the null on clinical reversal cosine (+0.1048&nbsp;&plusmn;&nbsp;0.0330 versus +0.0596&nbsp;&plusmn;&nbsp;0.0441; Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.0176) and decoder-independent Stage 1 concordance (+21.0&nbsp;&plusmn;&nbsp;8.9 versus +7.3&nbsp;&plusmn;&nbsp;17.5; <em>P</em>&nbsp;=&nbsp;0.0446) and generalized across 4/4 individual PD patients under leave-one-patient-out evaluation (trametinib&nbsp;+&nbsp;vorinostat versus aspirin, paired <em>t</em>-test <em>P</em>&nbsp;=&nbsp;0.0165). AlphaFold Kinome resolved canonical AKT1/2/3 sites on FOXO1 (T24, S256, S319), placed GSK3&beta; at the adjacent FOXO1 S325 export lock (score&nbsp;=&nbsp;0.51), and identified CK2&alpha; (CSNK2A1) as the top network hub across HDAC1/2/3 activation sites (0.68–0.73) and TOX S220 (0.49). Closed-loop CellGemma validation showed that downstream kinase inhibitors fail alone but restore memory without exhaustion when sequentially primed by PI3K&delta; inhibition, nominating idelalisib&nbsp;&rarr;&nbsp;entinostat (&Delta;Memory&nbsp;=&nbsp;+0.0662, &Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0003) and idelalisib&nbsp;&rarr;&nbsp;CHIR-99021 (&Delta;Memory&nbsp;=&nbsp;+0.0500, &Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0134) for experimental testing.</p>
</div>

<figure class="full-fig hero">
  <img src="{imgs['ga']}" alt="Graphical Abstract">
  <figcaption><strong class="fig-id">Graphical overview | Conserved rejuvenation circuitry linking <em>Turritopsis dohrnii</em> life-cycle reversal to human CAR-T reprogramming.</strong> RAS/PI3K–AKT attenuation, Wnt/GSK3&beta; modulation, and epigenetic remodeling converge on FOXO1-regulated memory maintenance across hydrozoan reversal (<em>Cell</em>, 2026) and human CAR-T cells (<em>Nature</em>, 2024). AlphaFold Kinome (3D phosphorylation signaling) and CellGemma (single-cell transcriptional perturbation) were coupled on clinical PD CAR-T profiles (GSE151511).</figcaption>
</figure>

<div class="two-col">
  <p>Autologous CD19-directed CAR-T cell therapies induce high initial response rates in relapsed or refractory B-cell malignancies, yet long-term remission is frequently restricted by T-cell exhaustion, attrition of stem-like memory subsets, and complex <em>ex vivo</em> manufacturing<sup>1,2</sup>. Single-cell transcriptomic profiling of clinical CAR-T infusion products demonstrated that complete response (CR) is associated with memory-associated genes (<em>TCF7</em>, <em>CCR7</em>, <em>IL7R</em>, <em>FOXO1</em>), whereas progressive disease (PD) is enriched for terminal dysfunction and exhaustion programs<sup>1</sup>. As <em>in vivo</em> CAR-T delivery platforms advance to reduce manufacturing cost and turnaround time, therapeutic strategies must reprogram heterogeneous, pre-exhausted endogenous T cells without <em>ex vivo</em> sorting.</p>
  <p>Genetic ablation of exhaustion-associated regulators—including <em>PRDM1</em>, <em>NR4A3</em>, <em>EGR2</em>, and <em>TET2</em>—or ectopic expression of the memory master regulator <em>FOXO1</em> improves CAR-T persistence in preclinical models<sup>2–5,14</sup>. However, permanent genome editing entails chromosomal translocation risks and additional regulatory oversight. Pharmacological modulation offers a reversible alternative: transient PI3K&delta;/&gamma;, AKT, or MEK inhibition during <em>ex vivo</em> expansion enriches stem-cell memory T cells (T<sub>SCM</sub>)<sup>6–10</sup>, and transient rest promotes epigenetic remodeling of exhausted CAR-T cells<sup>11</sup>. Because the combinatorial space of compounds, doses, and dosing orders exceeds practical wet-lab throughput, computational prioritization is needed before experimental testing.</p>
  <p>Recent comparative biology provides a mechanistic framework for multi-axis reprogramming. Grigorenko, Rogaev and colleagues<sup>12</sup> reported that life-cycle reversal in the hydrozoan <em>Turritopsis dohrnii</em>—which exhibits genomic expansion of Wnt and RAS signaling families—is induced by pharmacological inhibition of RAS/PI3K–AKT signaling together with histone deacetylase inhibition (vorinostat/SAHA), activating an evolutionarily conserved FoxO transcriptional program. In human T cells, persistent antigen receptor signaling hyperactivates PI3K–AKT, driving FOXO1 phosphorylation, nuclear export, and loss of memory maintenance, whereas restrictive chromatin architecture stabilizes terminal exhaustion<sup>2,11</sup>. Unlike whole-organism dedifferentiation in hydrozoans, CAR-T engineering requires partial reprogramming that restores memory circuitry while retaining T-cell identity and cytotoxicity (<em>GZMB</em>, <em>PRF1</em>, <em>IFNG</em>).</p>
  <p>Because transcriptional foundation models cannot directly observe post-translational phosphorylation switches such as FOXO1 nuclear export or HDAC enzymatic activation, we coupled two complementary frameworks: CellGemma (google/cellgemma-e4b)<sup>13</sup> for single-cell-derived transcriptional perturbation prediction (100 local runs) and AlphaFold Kinome<sup>15</sup> for structure-based 3D kinase–substrate phosphorylation mapping (214 phosphosites across 12 CAR-T regulators).</p>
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
  <p>We closed the loop by testing four clinical inhibitors of these structurally nominated kinases in CellGemma (18 additional runs; 100 total perturbations): silmitasertib (CK2), CHIR-99021 (GSK3&beta;), umbralisib (dual PI3K&delta;/CK1&epsilon;), and GSK-650394 (SGK1; Fig. 7c; Table 3). All four inhibitors failed as monotherapies to exceed the 20-drug null (silmitasertib <em>n</em>&nbsp;=&nbsp;5 cosine&nbsp;=&nbsp;+0.0037&nbsp;&plusmn;&nbsp;0.0419, Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.988; umbralisib <em>n</em>&nbsp;=&nbsp;5 cosine&nbsp;=&nbsp;+0.0397&nbsp;&plusmn;&nbsp;0.0351, <em>P</em>&nbsp;=&nbsp;0.756; CHIR-99021 cosine&nbsp;=&nbsp;&minus;0.0303). However, sequential PI3K&delta; priming first reproduced the order-dependent synergy observed with HDAC inhibitors: sequential idelalisib&nbsp;&rarr;&nbsp;silmitasertib raised clinical alignment from +0.0072 to +0.0984 (Stage 1&nbsp;=&nbsp;+16, &Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0003), and sequential idelalisib&nbsp;&rarr;&nbsp;CHIR-99021 achieved &Delta;Memory&nbsp;=&nbsp;+0.0500 with the largest exhaustion reduction of any combination (&Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0134; net rejuvenation&nbsp;=&nbsp;+0.0634; cumulative cosine&nbsp;=&nbsp;+0.0888), whereas simultaneous co-prompts failed or elevated exhaustion.</p>
</div>

<figure class="full-fig">
  {imgs['fig7']}
  <figcaption><strong class="fig-id">Fig. 7 | Multi-scale AlphaFold Kinome 3D phosphorylation mapping and closed-loop CellGemma validation.</strong> <strong>a</strong>, AlphaFold Kinome score matrix across top kinases and 11 annotated CAR-T regulators, showing CSNK2A1 (CK2&alpha;) spanning HDAC1/2/3 activation switches (0.68–0.73) and TOX S220 (0.49), AKT1/SGK1 on FOXO1, GSK3B on FOXO1 S325, and CK1 on HDAC3/TCF7. <strong>b</strong>, Structural confidence and top predicted kinases across FOXO1 nuclear-export phosphosites (T24, S249, S256, S319–S325). <strong>c</strong>, Closed-loop CellGemma comparison of Kinome-nominated monotherapies (above dashed line) versus PI3K&delta;-primed sequential regimens (below dashed line).</figcaption>
</figure>

<div class="table-wrap">
  <div class="table-caption">Table 3 | Sequential two-step single-drug inference and AlphaFold-Kinome closed-loop CellGemma validation</div>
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
  <h2>Discussion</h2>
  <p>Coupling AlphaFold Kinome structural phosphorylation mapping<sup>15</sup> with CellGemma single-cell perturbation modeling<sup>13</sup> reveals a unified multi-scale hierarchy for pharmacological CAR-T reprogramming. Across four downstream targets—pan-HDAC (vorinostat), selective HDAC1/3 (entinostat), CK2 (silmitasertib), and GSK3&beta; (CHIR-99021)—monotherapy failed to overcome either the 20-drug null barrier or inter-patient heterogeneity, whereas sequential PI3K&delta; priming first consistently unlocked clinical reversal and memory gene induction without elevating exhaustion. Structurally, AlphaFold Kinome explains this sequence requirement: AKT1/2/3 initiate the FOXO1 nuclear-export cascade at T24, S256, and S319 before GSK3&beta;/CK1 reinforce cytoplasmic retention at S325, while CK2&alpha; (CSNK2A1) sustains HDAC1/2/3 enzymatic activity and TOX phosphorylation. Releasing upstream AKT-driven FOXO1 export before modulating GSK3&beta;/Wnt or HDAC1/3 thus aligns both post-translational and transcriptional timescales, mirroring the Wnt and FoxO axes expanded in <em>T. dohrnii</em><sup>12</sup>.</p>
  <p>Four limitations define the scope of this computational study. First, all predictions require wet-lab validation; neither CellGemma nor AlphaFold Kinome directly measures live FOXO1 nuclear translocation, CAR surface stability, ATAC-seq chromatin accessibility, or tumor lysis. Second, clinical benchmarking rests on a single cohort (GSE151511; <em>n</em>&nbsp;=&nbsp;8 LBCL patients) and should be extended to solid-tumor and autoimmune CAR-T scRNA-seq cohorts. Third, the cancer-cell-line tahoe decoder introduces sparsity in narrow T-cell marker averages across replicates, motivating primary T-cell decoder fine-tuning. Fourth, static post-treatment snapshots do not model drug wash-out kinetics required to restore acute cytotoxicity.</p>
  <p>To test these predictions experimentally, we propose a four-step Phase 2 validation workflow: (1) induce dysfunction in primary human CD19-28z and CD19-BBz CAR-T cells through four rounds of NALM6 antigen stimulation; (2) apply 48&nbsp;h pulsed sequential idelalisib (1&nbsp;&mu;M)&nbsp;&rarr;&nbsp;entinostat (0.5&nbsp;&mu;M), idelalisib&nbsp;&rarr;&nbsp;CHIR-99021 (1&nbsp;&mu;M), idelalisib&nbsp;&rarr;&nbsp;silmitasertib (1&nbsp;&mu;M), reverse-order dosing, and DMSO vehicle followed by 24&nbsp;h wash-out; (3) quantify phospho-FOXO1 (T24, S256, S325) and phospho-HDAC3 (S424) by immunoblotting, FOXO1 nuclear translocation by imaging flow cytometry, TCF7/CCR7/PD-1/TOX panels, <em>TCF7</em>/<em>CCR7</em> ATAC-seq, and serial IncuCyte cytotoxicity; and (4) evaluate expansion, persistence, and tumor control in NSG xenograft models.</p>
</div>

<div class="methods-sep">
  <h2>Methods</h2>
  <div class="two-col">
    <p><strong>Clinical dataset preprocessing.</strong> Raw 10x Genomics single-cell count matrices for anti-CD19 axi-cel infusion products (GSE151511<sup>1</sup>) were analyzed across four 3-month PET/CT CR patients (ac05, ac08, ac09, ac12) and four PD patients (ac03, ac04, ac11, ac22; 32,460 QC-passed cells; 19,277 PD cells). Per-patient pseudobulk profiles were mapped to the 18,238 protein-coding gene vocabulary, library-size normalized, and log1p-transformed. Cohort reversal was defined as &Delta;<sub>clinical</sub>&nbsp;=&nbsp;CR<sub>mean</sub>&nbsp;&minus;&nbsp;PD<sub>mean</sub>, and leave-one-patient-out vectors as CR<sub>mean</sub>&nbsp;&minus;&nbsp;mean(PD<sub><em>j</em>&ne;<em>i</em></sub>).</p>
    <p><strong>CellGemma inference and negative-control panel.</strong> All 100 perturbations were run locally on Apple Silicon (M6, 24&nbsp;GB unified memory) using 8-bit MLX quantization of google/cellgemma-e4b (galinilin/cellgemma-e4b-MLX-8bit via mlx-lm, temperature&nbsp;=&nbsp;0.7, max 1,024 tokens) paired with the official PyTorch 3-layer MLP ExpressionDecoder and mean_delta_global.json from google/cellgemma-e4b/decoders/tahoe/. PubChem-verified structures were normalized to canonical isomeric SMILES with RDKit and formatted in the official Gemma 4 turn prompt template (add_special_tokens=False). The 20 negative-control drugs (1.0&nbsp;&mu;M) comprised aspirin, acetaminophen, ibuprofen, caffeine, penicillin G, amoxicillin, ciprofloxacin, fluconazole, acyclovir, omeprazole, loratadine, cetirizine, amlodipine, lisinopril, atorvastatin, furosemide, hydrochlorothiazide, diazepam, ondansetron, and saccharin.</p>
    <p><strong>AlphaFold Kinome querying.</strong> Precomputed 3D kinase–substrate phosphorylation predictions were retrieved from the EMBL-EBI AlphaFold Database REST API (alphafold.ebi.ac.uk/api/kinase-annotations; CC BY-NC 4.0)<sup>15</sup> for 12 human UniProt accessions: FOXO1 (Q12778), TCF7 (P36402), LEF1 (Q9UJU2), BACH2 (Q9BYV9), HDAC1 (Q13547), HDAC2 (Q92769), HDAC3 (O15379), TET2 (Q6N021), PRDM1 (O75626), NR4A3 (Q92570), EGR2 (P11161; no sites returned), and TOX (O94900). Hub rankings aggregated pairs with score&nbsp;&ge;&nbsp;0.30 and high-confidence hits (&ge;&nbsp;0.50).</p>
    <p><strong>Metrics, statistics, and availability.</strong> Clinical reversal cosine was computed over the top 500 clinical differentially expressed genes; decoder-independent Stage 1 net concordance was defined as (|U<sub>pred</sub>&cap;U<sub>clin</sub>|&nbsp;+&nbsp;|D<sub>pred</sub>&cap;D<sub>clin</sub>|)&nbsp;&minus;&nbsp;(|U<sub>pred</sub>&cap;D<sub>clin</sub>|&nbsp;+&nbsp;|D<sub>pred</sub>&cap;U<sub>clin</sub>|). Signature deltas averaged LFC across Memory/FOXO1 (9 genes), Exhaustion (10 genes), and Cytotoxicity (8 genes). Significance was evaluated via one-sided Mann–Whitney U tests (versus 20-drug null), Welch's <em>t</em>-tests (<em>n</em>&nbsp;=&nbsp;5), and one-sided paired <em>t</em>-tests (<em>n</em>&nbsp;=&nbsp;4 patients). All code and outputs are archived at github.com/syntechkorea/turritopsis-cart-rejuvenation.</p>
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

<div class="authors">구태우<sup>1*</sup> (Taewoo Koo)</div>
<div class="affiliations">
  <sup>1</sup>독립 전산면역학 연구, 대한민국. <sup>*</sup>코드 및 데이터: github.com/syntechkorea/turritopsis-cart-rejuvenation (연계 CRISPR/사이토카인 벤치마크: github.com/syntechkorea/cart-vs-cellgemma).
</div>

<div class="abstract">
  <div class="abs-head">초록 (Abstract)</div>
  <p>키메라 항원 수용체(CAR) T세포 치료제의 장기 관해는 T세포 탈진과 기억 T세포 집단의 소실로 인해 제한되며, 영구적 유전자 편집은 체외(<em>ex vivo</em>) 및 체내(<em>in vivo</em>) 제조 공정에서 안전성과 규제 장벽을 수반한다. 최근 홍해파리(<em>Turritopsis dohrnii</em>) 연구에서는 RAS/PI3K–AKT 경로 억제와 히스톤 탈아세틸화효소 억제제(vorinostat) 투여가 보존된 FoxO 경로를 활성화하여 분화 세포 상태를 역전시킴이 보고되었다. 본 연구에서는 3차원 구조 기반 인산화 예측(AlphaFold Kinome; CAR-T 조절 단백질 12종, 214개 인산화 부위)과 단일세포 기반 가상 섭동 모델(CellGemma; GSE151511 임상 비반응 CD19 CAR-T 32,460세포 대상 총 100회 추론)을 결합하여 가역적 부분 재프로그래밍 조합을 탐색하였다. 단일 약물 패널 전체는 무관한 FDA 승인 약물 20종의 음성대조 분포를 유의하게 넘지 못하였으나(<em>P</em>&nbsp;=&nbsp;0.347), PI3K&delta; 및 저농도 HDAC 억제 병용(idelalisib&nbsp;+&nbsp;vorinostat; <em>n</em>&nbsp;=&nbsp;5)은 임상 전환 코사인 유사도(+0.1048&nbsp;&plusmn;&nbsp;0.0330 대 +0.0596&nbsp;&plusmn;&nbsp;0.0441; Mann–Whitney <em>P</em>&nbsp;=&nbsp;0.0176)와 1단계 순일치도(+21.0&nbsp;&plusmn;&nbsp;8.9 대 +7.3&nbsp;&plusmn;&nbsp;17.5; <em>P</em>&nbsp;=&nbsp;0.0446) 모두에서 유의하게 높았고 비반응 환자 4명 개별 평가에서도 전원 양의 전환을 보였다(trametinib&nbsp;+&nbsp;vorinostat 대 아스피린, 대응표본 <em>t</em>-검정 <em>P</em>&nbsp;=&nbsp;0.0165). AlphaFold Kinome 분석은 FOXO1의 정규 AKT 핵 배출 부위(T24, S256, S319)와 인접 GSK3&beta; 부위(S325; 점수 0.51)를 구조적으로 검증하고, HDAC1/2/3 활성 스위치(0.68–0.73)와 TOX S220(0.49)을 아우르는 최상위 허브로 CK2&alpha;(CSNK2A1)를 도출하였다. 폐루프 CellGemma 검증 결과 하류 키나아제 억제제는 단독 처치 시 효과가 없었으나 PI3K&delta; 선처리 후 순차 투여 시 탈진 증가 없이 강한 기억 회복을 유도하여, 순차 idelalisib&nbsp;&rarr;&nbsp;entinostat(&Delta;Memory&nbsp;=&nbsp;+0.0662, &Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0003)과 idelalisib&nbsp;&rarr;&nbsp;CHIR-99021(&Delta;Memory&nbsp;=&nbsp;+0.0500, &Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0134)을 후속 실험 검증 후보로 제시하였다.</p>
</div>

<figure class="full-fig hero">
  <img src="{imgs['ga']}" alt="Graphical Abstract">
  <figcaption><strong class="fig-id">연구 개요 | 홍해파리(<em>Turritopsis dohrnii</em>) 역발달 회로와 인간 CAR-T 약물 재프로그래밍의 다중 스케일 연결 구조.</strong> 홍해파리 역발달(<em>Cell</em>, 2026)과 인간 CAR-T 기억 유지(<em>Nature</em>, 2024)에 공통으로 관여하는 RAS/PI3K–AKT, Wnt/GSK3&beta; 및 후성유전 개방 축을 AlphaFold Kinome(3차원 인산화 신호)과 CellGemma(단일세포 전사체 섭동) 폐루프 파이프라인으로 평가하였다.</figcaption>
</figure>

<div class="two-col">
  <p>자가 유래 CD19 표적 CAR-T 세포 치료제는 재발성·불응성 B세포 혈액암에서 높은 초기 반응률을 보였으나, 장기 관해는 T세포 탈진과 줄기세포 유사 기억 T세포의 고갈, 그리고 복잡한 체외 제조 공정에 의해 제한된다<sup>1,2</sup>. 임상 CAR-T 주입 산물의 단일세포 전사체 분석에 따르면, 완전관해(CR) 환자의 주입 산물은 <em>TCF7</em>, <em>CCR7</em>, <em>IL7R</em>, <em>FOXO1</em> 등 기억 관련 유전자가 풍부한 반면 질병진행(PD) 환자는 말기 기능 저하와 탈진 프로그램이 우세하였다<sup>1</sup>. 향후 제조 비용과 대기 기간을 줄이기 위한 체내(<em>in vivo</em>) CAR-T 전달 플랫폼이 도입될 경우, 체외 선별 없이 환자 체내의 이질적이고 이미 탈진된 내인성 T세포를 직접 조절할 수 있는 전략이 필요하다.</p>
  <p><em>PRDM1</em>, <em>NR4A3</em>, <em>EGR2</em>, <em>TET2</em> 등 탈진 조절 인자를 유전적으로 제거하거나 기억 조절 인자 <em>FOXO1</em>을 과발현하면 전임상 모델에서 CAR-T 세포의 지속성이 향상된다<sup>2–5,14</sup>. 그러나 영구적 유전자 편집은 염색체 전좌 위험과 추가적인 규제 심사 부담을 동반한다. 이에 대한 가역적 대안으로 체외 배양 중 PI3K&delta;/&gamma;, AKT 또는 MEK 억제제를 일시 처리하여 줄기세포 유사 기억 T세포(T<sub>SCM</sub>) 비율을 높이거나<sup>6–10</sup> 일시적 휴식을 통해 탈진 CAR-T 세포의 후성유전적 재구성을 유도하는 방법이 보고되었다<sup>11</sup>. 다만 항암 살상력(<em>GZMB</em>, <em>PRF1</em>, <em>IFNG</em>)을 보존하면서 탈진 상태를 되돌리는 약물, 농도 및 투여 순서 조합은 탐색 공간이 방대하여 실험 이전 단계의 전산적 우선순위화가 필수적이다.</p>
  <p>최근 비교생물학 연구는 다중 축 약물 재프로그래밍의 기전적 근거를 제시하였다. Grigorenko와 Rogaev 연구팀은 Wnt 및 RAS 계열 유전자가 확장된 홍해파리(<em>Turritopsis dohrnii</em>)에서 RAS/PI3K–AKT 경로 억제와 히스톤 탈아세틸화효소 억제제(vorinostat/SAHA) 처리가 진화적으로 보존된 FoxO 전사 경로를 활성화하여 역발달을 유도함을 보고하였다<sup>12</sup>. 인간 T세포에서도 만성 항원 자극에 의한 PI3K–AKT 과활성화는 FOXO1의 인산화와 핵 외 배출을 유발하여 기억 유지를 차단하며, 닫힌 크로마틴 구조는 말기 탈진 상태를 고착화한다<sup>2,11</sup>.</p>
  <p>전사체 모델만으로는 FOXO1 핵 배출이나 HDAC 효소 활성화 같은 번역 후 인산화 스위치를 직접 관찰할 수 없으므로, 본 연구에서는 단일세포 전사체 섭동 모델 CellGemma(google/cellgemma-e4b; 총 100회 추론)<sup>13</sup>와 3차원 구조 기반 키나아제–기질 인산화 예측 모델 AlphaFold Kinome(12종 CAR-T 조절 단백질, 214개 인산화 부위)<sup>15</sup>을 폐루프 형태로 결합하였다.</p>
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
  <p>AlphaFold Kinome이 도출한 키나아제를 표적하는 임상 억제제 4종(silmitasertib[CK2], CHIR-99021[GSK3&beta;], umbralisib[이중 PI3K&delta;+CK1&epsilon;], GSK-650394[SGK1])을 PubChem 정규 SMILES로 검증하여 CellGemma 폐루프 스크리닝(18회 추가, 총 100회 추론)을 수행하였다(Fig. 7c; Table 3). 4종 억제제는 모두 단독 처치 시 20종 음성대조 분포를 넘지 못하였다(silmitasertib <em>n</em>&nbsp;=&nbsp;5 유사도 +0.0037&nbsp;&plusmn;&nbsp;0.0419, <em>P</em>&nbsp;=&nbsp;0.988; umbralisib <em>n</em>&nbsp;=&nbsp;5 유사도 +0.0397&nbsp;&plusmn;&nbsp;0.0351, <em>P</em>&nbsp;=&nbsp;0.756; CHIR-99021 &minus;0.0303). 그러나 PI3K&delta; 억제를 선행하는 순차 2단계 처치에서는 HDAC 억제제와 동일한 선처리 법칙이 재현되었다. 순차 idelalisib&nbsp;&rarr;&nbsp;silmitasertib은 임상 전환 유사도가 +0.0072에서 +0.0984로 상승하였고(1단계 순일치도&nbsp;=&nbsp;+16, &Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0003), 순차 idelalisib&nbsp;&rarr;&nbsp;CHIR-99021은 &Delta;Memory +0.0500과 함께 전체 병용 조건 중 가장 큰 탈진 감소(&Delta;Exhaustion&nbsp;=&nbsp;&minus;0.0134; 순회춘 지수 +0.0634; 누적 유사도 +0.0888)를 달성하였다. 반면 동시 병합 입력에서는 효과가 소실되거나 탈진 표지자가 상승하였다.</p>
</div>

<figure class="full-fig">
  {imgs['fig7']}
  <figcaption><strong class="fig-id">Fig. 7 | AlphaFold Kinome 3차원 인산화 신호 지도 및 CellGemma 폐루프 검증.</strong> <strong>a</strong>, 11개 CAR-T 조절 단백질과 상위 키나아제 간 AlphaFold Kinome 점수 행렬(CSNK2A1의 HDAC1/2/3·TOX 집중, AKT1/SGK1의 FOXO1 표적, GSK3B의 FOXO1 S325 표적 및 CK1의 HDAC3/TCF7 표적). <strong>b</strong>, 인간 FOXO1 핵 배출 인산화 부위(T24, S249, S256, S319–S325)의 구조 신뢰도와 상위 키나아제. <strong>c</strong>, AlphaFold Kinome 도출 억제제의 단독 처치(점선 위) 대 PI3K&delta; 선처리 순차 병용(점선 아래) CellGemma 결과.</figcaption>
</figure>

<div class="table-wrap">
  <div class="table-caption">Table 3 | 순차 2단계 단일 약물 추론 및 AlphaFold Kinome 도출 키나아제 억제제의 폐루프 CellGemma 검증</div>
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
  <h2>고찰</h2>
  <p>AlphaFold Kinome의 3차원 인산화 예측<sup>15</sup>과 CellGemma의 단일세포 전사체 모델링<sup>13</sup>을 결합한 결과, 탈진 CAR-T 세포의 약물 기반 재프로그래밍에 관한 일관된 다중 스케일 계층 원리가 도출되었다. 범용 HDAC(vorinostat), 선택적 HDAC1/3(entinostat), CK2(silmitasertib) 및 GSK3&beta;(CHIR-99021) 등 네 가지 하류 표적 모두 단독 처치로는 20종 음성대조 기준선이나 환자 간 이질성을 극복하지 못하였으나, PI3K&delta; 억제를 선행하는 순차 처치에서는 일관된 임상 방향 전환과 기억 유전자 활성화가 유도되었다. AlphaFold Kinome은 이러한 순서 의존성의 생화학적 배경을 설명한다. 상류 AKT1/2/3가 FOXO1 T24, S256, S319에서 핵 배출 인산화를 개시한 뒤 GSK3&beta;/CK1이 S325에서 세포질 잔류를 고착화하며, CK2&alpha;(CSNK2A1)가 Class I HDAC1/2/3 효소 활성과 TOX 인산화를 유지한다. 따라서 상류 PI3K–AKT 축을 먼저 차단해 핵 내 FOXO1을 안정화한 뒤 GSK3&beta;/Wnt 또는 HDAC1/3 경로를 조절하는 순차 전략은 홍해파리에서 확장된 Wnt 및 FoxO 축<sup>12</sup>과 구조적으로 일치한다.</p>
  <p>본 연구는 전산 예측 연구로서 네 가지 한계를 가진다. 첫째, 실험적(wet-lab) 검증이 수행되지 않았으므로 실제 FOXO1 핵 전위, 표면 CAR 안정성, ATAC-seq 크로마틴 접근성 및 종양 살상력을 직접 입증하지 못한다. 둘째, 임상 기준 데이터는 단일 코호트(GSE151511; LBCL 8명)에 기반하므로 고형암 및 자가면역 CAR-T 코호트로의 확장 검증이 필요하다. 셋째, 암세포주 기반 tahoe 디코더는 반복 추론 시 소수 림프구 마커 평균의 희소성을 유발하므로 일차 인간 T세포 전용 디코더 미세조정이 요구된다. 넷째, 단일 시점 예측은 일시적 약물 노출 후 세척(wash-out)을 통한 살상력 회복 동역학을 반영하지 못한다.</p>
  <p>이러한 예측을 실험적으로 검증하기 위해 다음의 4단계 후속 실험 설계를 제안한다. (1) 일차 인간 CD19-28z 및 CD19-BBz CAR-T 세포에 4회 연속 NALM6 종양 항원 자극을 가하여 말기 탈진 모델을 구축하고, (2) 48시간 펄스 조건으로 순차 idelalisib(1&nbsp;&mu;M)&nbsp;&rarr;&nbsp;entinostat(0.5&nbsp;&mu;M), idelalisib&nbsp;&rarr;&nbsp;CHIR-99021(1&nbsp;&mu;M), idelalisib&nbsp;&rarr;&nbsp;silmitasertib(1&nbsp;&mu;M), 역순 처치 및 DMSO 대조군을 비교한 뒤 24시간 약물 세척을 수행한다. 이어서 (3) 웨스턴블롯으로 phospho-FOXO1(T24, S256, S325) 및 phospho-HDAC3(S424) 감소를 확인하고 이미징 유세포분석(FOXO1 핵 전위), 유세포분석(TCF7·CCR7·IL7R 대 PD-1·TIM-3·TOX), <em>TCF7</em>/<em>CCR7</em> ATAC-seq 및 IncuCyte 연속 종양 살상력을 정량하며, (4) NSG 이종이식 종양 모델에서 체내 증식, 장기 지속성 및 항종양 효능을 평가한다.</p>
</div>

<div class="methods-sep">
  <h2>연구 방법 (Methods)</h2>
  <div class="two-col">
    <p><strong>임상 단일세포 데이터 전처리.</strong> GSE151511<sup>1</sup>의 항-CD19 axi-cel 주입 산물 scRNA-seq 원시 행렬에서 완전관해 4명(ac05, ac08, ac09, ac12)과 질병진행 4명(ac03, ac04, ac11, ac22; 총 32,460세포, PD 19,277세포)을 추출하여 18,238개 단백질 코딩 유전자에 정렬한 뒤 library-size 정규화 및 log1p 변환을 적용하였다. 코호트 임상 전환 벡터는 &Delta;<sub>clinical</sub>&nbsp;=&nbsp;CR<sub>mean</sub>&nbsp;&minus;&nbsp;PD<sub>mean</sub>, 개별 환자 LOPO 벡터는 CR<sub>mean</sub>&nbsp;&minus;&nbsp;mean(PD<sub><em>j</em>&ne;<em>i</em></sub>)로 정의하였다.</p>
    <p><strong>CellGemma 추론 및 음성대조 약물군.</strong> 총 100회의 섭동 추론은 로컬 Apple Silicon(M6, 24&nbsp;GB 통합 메모리)에서 google/cellgemma-e4b의 8-bit MLX 양자화 모델(galinilin/cellgemma-e4b-MLX-8bit, temperature&nbsp;=&nbsp;0.7, 최대 1,024 토큰)과 공식 PyTorch 3층 MLP ExpressionDecoder(decoders/tahoe/)로 수행하였다. 모든 약물 구조는 PubChem 기준으로 RDKit Canonical Isomeric SMILES로 정규화하고 공식 Gemma 4 턴 프롬프트 형식(add_special_tokens=False)을 적용하였다. 음성대조 20종(1.0&nbsp;&mu;M)은 aspirin, acetaminophen, ibuprofen, caffeine, penicillin G, amoxicillin, ciprofloxacin, fluconazole, acyclovir, omeprazole, loratadine, cetirizine, amlodipine, lisinopril, atorvastatin, furosemide, hydrochlorothiazide, diazepam, ondansetron 및 saccharin으로 구성하였다.</p>
    <p><strong>AlphaFold Kinome 3차원 인산화 분석.</strong> EMBL-EBI AlphaFold Database REST API(alphafold.ebi.ac.uk/api/kinase-annotations; CC BY-NC 4.0)<sup>15</sup>에서 인간 UniProt 12종(FOXO1 Q12778, TCF7 P36402, LEF1 Q9UJU2, BACH2 Q9BYV9, HDAC1 Q13547, HDAC2 Q92769, HDAC3 O15379, TET2 Q6N021, PRDM1 O75626, NR4A3 Q92570, EGR2 P11161[부위 없음], TOX O94900)의 사전 계산된 3차원 키나아제–기질 인산화 예측을 수집하여 점수 0.30 이상 및 고신뢰(0.50 이상) 부위를 집계하였다.</p>
    <p><strong>정량 지표, 통계 분석 및 공개.</strong> 임상 전환 유사도는 상위 500개 임상 차등 발현 유전자에 대해 산출하였으며, 디코더 독립 1단계 순일치도는 상위·하위 500개 임상 유전자 대비 일치 토큰 수에서 불일치 토큰 수를 차감하여 계산하였다. 통계 검정에는 단측 Mann–Whitney U 검정(20종 음성대조 대비), Welch <em>t</em>-검정(<em>n</em>&nbsp;=&nbsp;5) 및 단측 대응표본 <em>t</em>-검정(<em>n</em>&nbsp;=&nbsp;4 환자)을 사용하였다. 전체 코드와 데이터는 github.com/syntechkorea/turritopsis-cart-rejuvenation에 공개되어 있다.</p>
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
    }

    en_html = OUT_DIR / "Turritopsis_CART_Rejuvenation_Nature_EN.html"
    en_pdf = OUT_DIR / "Turritopsis_CART_Rejuvenation_Nature_EN.pdf"
    en_html.write_text(build_english_html(imgs), encoding="utf-8")
    render_pdf(en_html, en_pdf)

    kr_html = OUT_DIR / "Turritopsis_CART_Rejuvenation_Nature_KR.html"
    kr_pdf = OUT_DIR / "Turritopsis_CART_Rejuvenation_Nature_KR.pdf"
    kr_html.write_text(build_korean_html(imgs), encoding="utf-8")
    render_pdf(kr_html, kr_pdf)


if __name__ == "__main__":
    main()
