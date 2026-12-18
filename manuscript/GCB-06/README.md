# Vertical ocean structure shapes how much familiar water breeding penguins can reach

Global Change Biology • Submission candidate 06 • 18 December 2026 • [Original draft 06](https://github.com/zuizui0223/mina/tree/review/gcb-06/manuscript/GCB-06)

| Document | PDF | Editable |
|---|---|---|
| Manuscript | [23 pages](mina_GCB_manuscript.pdf) | [Word](mina_GCB_manuscript.docx) |
| Biology supplement | [8 pages](mina_GCB_biology.pdf) | [Word](mina_GCB_biology.docx) |
| Regional appendix | [17 pages](mina_GCB_regional_appendix.pdf) | [Word](mina_GCB_regional_appendix.docx) |
| Cover letter | [1 page](mina_GCB_cover_letter.pdf) | [Word](mina_GCB_cover_letter.docx) |

## Figure 2, pages 18–19 and Table B1a, biology page 8

Direction of recovery across 38 areas, Palmer projections across 24 tiles, 12 acoustic survey days and 150 deployments at Signy have distinct denominators. The depth band was selected after examining coverage and projections. It links depth use across sites. Feeding encounters, future prey availability and demographic responses remain unresolved.

## Reproduction

Run sha256sum -c SHA256SUMS here. From replay/ run python plot6.py with the dependencies pinned in the [GCB 06 workflow](../../.github/workflows/gcb06.yml). It regenerates panels d–g from the aggregate CSVs and compares the pixels with the Word figure. The separate source workflows produced the underlying results.

* [Regional direction](https://github.com/zuizui0223/mina/actions/runs/50219562574) and [code](../../research/gcb04_vertical/)
* [Palmer](https://github.com/zuizui0223/mina/actions/runs/50230970196) and [sources and analysis](../../research/palmer_vertical/) for profile.csv and background.csv
* [Signy](https://github.com/zuizui0223/mina/actions/runs/50232542790) and [deployment summaries](../../research/signy_band_results/) for band.csv
* [Physical supplement](../GCB-02/support/v0.23/mina_v023_supporting_information.pdf)

Original climate archives are required for a full replay. Confirm author details, disclosures, permissions and permanent archiving before submission.

## Candidate freeze

The abstract and letter report 16.6% as the mean daily share of detections. The pooled share is 650/4,007 (16.2%). The 40 to <50 m band is a post hoc comparison. Across the 38 areas all 13 models favoured deeper-only recovery over shallower-only recovery. Around Palmer the most frequent 10 m interval depends on model weighting.

Run python check.py from audit/ for the sensitivity checks. daily.csv comes from the Palmer replay. depths.csv sums mass from Palmer levels.csv by scenario, model and target level. direction.csv averages the regional replay over 38 tiles at 100 km under SSP5-8.5. The pooled distribution weights each recovered combination according to its original tile, month and model weight. The alternative averages conditional depth distributions across the 12 models with positive recovery. The model with zero recovery has no conditional distribution. Omission ranges describe sensitivity, not confidence intervals.
