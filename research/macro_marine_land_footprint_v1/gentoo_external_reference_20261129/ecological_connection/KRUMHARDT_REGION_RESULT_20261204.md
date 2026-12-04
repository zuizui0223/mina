# Seven-region analogue comparison — executed log readback (2026-12-04)

## Provenance and QA
This is a non-destructive, log-derived result receipt, not a new model run or a sensitivity audit. Preserves the frozen gate in KRUMHARDT_REGION_COMPARISON_GATE_20261204.md (46c81e64cb2d1ee63f037c6be8c67372794042a2). Aggregate run [47275661300](https://github.com/zuizui0223/mina/actions/runs/47275661300), job 144848672226, workflow head bfbbb6445457c0b183c3eb215a10dce86a143c01, completed successfully. Artifact 15813123228, krumhardt-region-aggregate, digest sha256:3403a3b594c998898f753d11206b588291eed1a93bd157c63fdc509305d8842f; expires 2027-01-03. Source run 47275461889. Receipt: 27 models, 16 institutions, 658 anchors, 67 recorded anchors, 2592 model/cohort aggregate rows, maximum prior-endpoint replay error 1.1102230246251565e-16. The five-state partition is checked by source/aggregate code. This records the standard threshold and tile-model weighting printed in the log; the half/double-threshold and alternative weighting CSVs have not been independently read here.

## Support (fixed published ocean boxes, not exhaustive Antarctic sectors)
| Box | Anchors | Blocks | Recorded anchors | Recorded blocks | Recorded support |
|---|---:|---:|---:|---:|---|
| AP | 451 | 6 | 52 | 5 | DESCRIPTIVE_REGION |
| DML | 0 | 0 | 0 | 0 | ABSENT |
| Weddell | 0 | 0 | 0 | 0 | ABSENT |
| Terre_Adelie | 15 | 3 | 1 | 1 | LIMITED |
| Ross | 115 | 5 | 14 | 3 | DESCRIPTIVE_REGION |
| AmBel | 17 | 4 | 0 | 0 | ABSENT |
| Prydz | 60 | 6 | 0 | 0 | ABSENT |

The original geographic cohort has 1,346 eligible anchors and 108 recorded anchors; the exact seven boxes contain 658 and 67 respectively. The original search extends across box boundaries. DML and Weddell have zero eligible anchors. The predeclared Ross–DML contrast is not estimable; no replacement region is declared confirmatory. Terre Adelie recorded values (one anchor/block) are descriptive limited-support output only. All-coast means all eligible anchors within each box, not total ocean area.

## Standard threshold, 1,000-km search (percent of evaluated baseline states; equal tile/model aggregation)
Same-month local historical DJF (1995–2014) reference states are searched within 1,000 km in each future climatology. SIC and T/S matches are subset diagnostics of the same simulated candidate pool; joint matching requires a single candidate satisfying SIC, SST and SSS. T/S absent with SIC present, separate matches without a joint match, SIC absent with T/S present, both absent, and joint match form an exhaustive partition. The compound and minimal unique warm/fresh fields are separate directional diagnostics, not disjoint parts of that partition.
| Cohort | Box | Period | SSP | SIC only | SST+SSS only | Joint | SIC match, no T/S match | Both subset matches, no joint | T/S match, no SIC match | Neither subset matches | Compound unmatched | Minimal unique warm/fresh |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| all | AP | 2041-2060 | ssp245 | 99.96 | 82.28 | 78.57 | 17.69 | 3.71 | 0.00 | 0.03 | 6.78 | 3.02 |
| all | AP | 2041-2060 | ssp585 | 99.93 | 81.57 | 77.18 | 18.36 | 4.39 | 0.00 | 0.07 | 7.79 | 5.71 |
| all | AP | 2081-2100 | ssp245 | 99.77 | 70.73 | 67.01 | 29.05 | 3.71 | 0.01 | 0.22 | 14.27 | 11.01 |
| all | AP | 2081-2100 | ssp585 | 97.64 | 50.17 | 45.83 | 47.59 | 4.22 | 0.12 | 2.24 | 34.18 | 24.00 |
| all | AmBel | 2041-2060 | ssp245 | 98.83 | 70.78 | 69.11 | 28.05 | 1.67 | 0.00 | 1.17 | 13.26 | 3.27 |
| all | AmBel | 2041-2060 | ssp585 | 98.46 | 60.94 | 59.05 | 37.54 | 1.87 | 0.01 | 1.52 | 18.88 | 5.42 |
| all | AmBel | 2081-2100 | ssp245 | 94.69 | 47.62 | 45.87 | 47.12 | 1.71 | 0.05 | 5.26 | 30.76 | 10.91 |
| all | AmBel | 2081-2100 | ssp585 | 88.75 | 16.81 | 16.01 | 71.94 | 0.80 | 0.00 | 11.25 | 61.19 | 24.20 |
| all | Prydz | 2041-2060 | ssp245 | 99.24 | 72.29 | 68.17 | 26.95 | 4.12 | 0.00 | 0.76 | 12.25 | 7.14 |
| all | Prydz | 2041-2060 | ssp585 | 97.61 | 68.75 | 65.17 | 28.86 | 3.58 | 0.00 | 2.39 | 15.95 | 7.81 |
| all | Prydz | 2081-2100 | ssp245 | 95.66 | 63.40 | 57.92 | 32.31 | 5.42 | 0.06 | 4.29 | 24.63 | 18.46 |
| all | Prydz | 2081-2100 | ssp585 | 87.76 | 36.14 | 29.97 | 52.34 | 5.45 | 0.72 | 11.52 | 49.92 | 27.61 |
| all | Ross | 2041-2060 | ssp245 | 99.25 | 70.94 | 64.25 | 28.32 | 6.69 | 0.00 | 0.75 | 9.70 | 1.16 |
| all | Ross | 2041-2060 | ssp585 | 98.46 | 59.31 | 54.77 | 39.41 | 4.28 | 0.27 | 1.28 | 15.75 | 3.86 |
| all | Ross | 2081-2100 | ssp245 | 96.82 | 49.32 | 44.81 | 47.57 | 4.43 | 0.07 | 3.11 | 23.34 | 6.97 |
| all | Ross | 2081-2100 | ssp585 | 84.27 | 22.60 | 18.17 | 61.82 | 4.27 | 0.16 | 15.57 | 50.73 | 16.61 |
| all | Terre_Adelie | 2041-2060 | ssp245 | 99.95 | 62.17 | 59.67 | 37.78 | 2.50 | 0.00 | 0.05 | 8.34 | 4.26 |
| all | Terre_Adelie | 2041-2060 | ssp585 | 99.86 | 54.35 | 49.90 | 45.51 | 4.45 | 0.00 | 0.14 | 19.58 | 10.09 |
| all | Terre_Adelie | 2081-2100 | ssp245 | 99.35 | 37.67 | 34.19 | 61.68 | 3.48 | 0.00 | 0.65 | 27.77 | 13.05 |
| all | Terre_Adelie | 2081-2100 | ssp585 | 90.05 | 17.68 | 15.53 | 72.38 | 2.14 | 0.01 | 9.94 | 62.42 | 22.89 |
| recorded | AP | 2041-2060 | ssp245 | 100.00 | 87.21 | 85.00 | 12.79 | 2.21 | 0.00 | 0.00 | 5.09 | 3.54 |
| recorded | AP | 2041-2060 | ssp585 | 100.00 | 86.58 | 84.18 | 13.42 | 2.40 | 0.00 | 0.00 | 5.87 | 5.97 |
| recorded | AP | 2081-2100 | ssp245 | 100.00 | 76.12 | 74.15 | 23.88 | 1.97 | 0.00 | 0.00 | 12.12 | 12.80 |
| recorded | AP | 2081-2100 | ssp585 | 99.13 | 55.03 | 52.80 | 44.14 | 2.19 | 0.04 | 0.82 | 29.07 | 27.51 |
| recorded | Ross | 2041-2060 | ssp245 | 99.44 | 72.97 | 66.30 | 26.47 | 6.67 | 0.00 | 0.56 | 7.22 | 1.28 |
| recorded | Ross | 2041-2060 | ssp585 | 98.84 | 61.31 | 56.62 | 37.81 | 4.41 | 0.28 | 0.87 | 13.37 | 3.55 |
| recorded | Ross | 2081-2100 | ssp245 | 97.82 | 49.14 | 44.81 | 48.80 | 4.21 | 0.12 | 2.06 | 20.65 | 6.63 |
| recorded | Ross | 2081-2100 | ssp585 | 86.04 | 21.34 | 16.42 | 64.89 | 4.73 | 0.19 | 13.76 | 47.71 | 16.08 |
| recorded | Terre_Adelie | 2041-2060 | ssp245 | 99.91 | 60.07 | 57.79 | 39.84 | 2.28 | 0.00 | 0.09 | 8.83 | 5.41 |
| recorded | Terre_Adelie | 2041-2060 | ssp585 | 99.91 | 53.99 | 49.53 | 45.92 | 4.46 | 0.00 | 0.09 | 19.90 | 12.06 |
| recorded | Terre_Adelie | 2081-2100 | ssp245 | 99.57 | 36.56 | 32.91 | 63.01 | 3.66 | 0.00 | 0.43 | 28.11 | 13.34 |
| recorded | Terre_Adelie | 2081-2100 | ssp585 | 91.07 | 17.38 | 15.53 | 73.69 | 1.85 | 0.00 | 8.93 | 62.11 | 22.98 |

## Paired scenario differences, 2081–2100
| Cohort | Box | Joint SSP585−245 (pp) | Joint negative / 27 | Joint positive / 27 | Compound unmatched difference (pp) | Compound positive / 27 | Minimal unique warm/fresh difference (pp) | Warm/fresh positive / 27 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| all | AP | -21.18 | 24 | 3 | 19.90 | 25 | 12.99 | 26 |
| all | AmBel | -29.86 | 25 | 1 | 30.43 | 26 | 13.30 | 24 |
| all | Prydz | -27.95 | 24 | 0 | 25.29 | 26 | 9.14 | 20 |
| all | Ross | -26.64 | 25 | 0 | 27.39 | 27 | 9.64 | 24 |
| all | Terre_Adelie | -18.66 | 24 | 2 | 34.65 | 26 | 9.85 | 19 |
| recorded | AP | -21.35 | 22 | 5 | 16.95 | 22 | 14.71 | 24 |
| recorded | Ross | -28.39 | 25 | 0 | 27.06 | 27 | 9.45 | 23 |
| recorded | Terre_Adelie | -17.38 | 19 | 2 | 34.00 | 26 | 9.64 | 16 |

Model agreement is not a test treating 27 models as statistically independent; zeros are ties. Limited recorded support is not a robust regional inference.

## Interpretive decision
- At standard thresholds, late-century SSP585 Ross sea-ice analogue availability is 84.27%, but joint availability is 18.17%; the 66.10 percentage-point gap decomposes into 61.82 pp where SIC matches exist but T/S matches do not, and 4.27 pp where both subsets separately match but no single candidate meets all axes. The corresponding recorded-anchor values are SIC 86.04%, joint 16.42%. This quantifies the magnitude and composition of the expected nesting effect; it does not constitute a causal variable-removal experiment.
- Krumhardt et al. (2026), Nature Climate Change 16, 364–371, DOI 10.1038/s41558-026-02561-9, model sea ice AND ecosystem components, including penguins. They report late emergence in the Ross Sea. Our spatial, multivariable, breeding-landscape analogue metric is complementary, not a reproduction or refutation of their emergence/biological models. JFM versus DJF, historical baselines, model ensembles and geographic supports differ.
- Suggested discussion sentence: "Delayed emergence of sea-ice change need not imply persistence of the joint marine climate around penguin breeding landscapes. In the Ross Sea box, late-century high-emissions projections retained sea-ice analogues for 84.3% of reference states but joint sea-ice, temperature and salinity analogues for only 18.2% within 1,000 km."
- This is descriptive physical exposure. Neither current biological suitability, realised foraging, demographic effects, nor functional refugia is established. A 1,000-km geometric search is not an accessible breeding-season foraging range. Do not infer a regional rank reversal relative to the Antarctic Peninsula (both metrics are higher there in these summaries), or substitute the missing Ross–DML comparison.
- Biological bridge remains unestablished. SETTLEMENT_FINAL_SUPPORT_DECISION_20261204.md at 3334c5c4a1b2fe726931026cbb8a009693acc38b closes the bounded phenology analysis: the standard-scale compound predictor has only one independent tile-year transition, and half-scale block CV does not improve on the basic model. No rescue fitting.
- Next evidence gate before promotion to a main figure: recover the full aggregate artifact, audit the predeclared half/standard/double thresholds, tile/block/institution weights and 100-km local counterparts; report the unsupported Ross–DML comparison explicitly. Do not modify frozen manuscript, main branch or submission status based on this readback alone.
