# Global Change Biology | Author review 04

18 December 2026. Draft for review, not submitted. [Previous version](../GCB-03/).

| Document | PDF | Word |
|---|---|---|
| Main text | [21 pages](mina_GCB_manuscript.pdf) | [Manuscript](mina_GCB_manuscript.docx) |
| Regional appendix | [17 pages](mina_GCB_regional_appendix.pdf) | [Regional analyses](mina_GCB_regional_appendix.docx) |
| Biology supplement | [7 pages](mina_GCB_biology.pdf) | [Biology](mina_GCB_biology.docx) |
| Cover letter | [1 page](mina_GCB_cover_letter.pdf) | [Letter](mina_GCB_cover_letter.docx) |

## Where to look

Main text page 8 and Figure 2 (page 17) connect depth and behaviour. Original figures 6, 4, B3, B4, 2 and 3 are now main figures 1–6. The regional appendix retains figures 1, 5 and 7 in the original numbering. See [physical supporting information](../GCB-02/support/v0.23/mina_v023_supporting_information.pdf) for S figures and [the table index](../GCB-02/support/v0.23/TABLE_INDEX.csv) for paths in the internal archive.

The 38-tile fixed-layer comparison and 90-tile deployment-limit analysis have different denominators. Under SSP5-8.5 at 100 km, 99.926% of recovered reference mass matched only deeper. The weighted mean minimum absolute offset was 20.952 m. Among all references, 11.14% versus 0.03% recovered exclusively at the adjacent lower versus upper layer. The cooler and saltier share of 99.87% applies to selected lower-only matches in this adjacent-layer analysis.

[Figure 2 replay](../../research/gcb04_vertical/) recomputes the full 3,952-row grid in [GitHub Actions](../../.github/workflows/gcb04-vertical.yml) and checks the vertical results above. See the workflow summary and downloadable tables for each successful run.

Run sha256sum -c SHA256SUMS in this folder. The local check_vertical.py audit uses the original author B directory (including run.py, input and out) and mina_v011_climate_replay_inputs.zip in the working directory. These restricted inputs are not bundled. The audit checks the 494 model–tile recovery fractions against the archived table and recalculates the weighted offset. It is separate from the [Ross Sea replay](../../research/crozier_ross_20261218/replay/).

Resolve author declarations, licence and archive arrangements before submission.