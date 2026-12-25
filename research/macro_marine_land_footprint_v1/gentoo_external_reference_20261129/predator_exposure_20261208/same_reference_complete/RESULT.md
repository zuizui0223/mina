# Same-reference bridge completed — v0.17

14 December 2026 (Asia/Tokyo). Frozen post-result design: `1ffc423eda14234a6aee3e2d25992bbcbdf5bd64`.

## Main result

Within each tolerance, the identical regional historical T/S reference can have separate shallow matches and a joint deeper match; nonzero bridge mass occurs under all four existing settings. This connection persists at both search radii and after omitting MRI. The selected references need not be identical across tolerances. Its amount is strongly dependent on tolerance, radius and model; it is not a uniform model consensus. The primary title and abstract remain unchanged.

Every high-emissions shallow split-to-deeper witness occupies water saltier than the reference layer at the same future horizontal cell. Its temperature can be lower or higher. Thus joint T/S matching, with explicit depth and horizontal support, is the consistent interpretation; uniform cooling at the selected deeper match is not.

## 1. Complete high-emissions sensitivity grid

All numbers below are equal-model results for historical shallowest-layer references. Split-to-deeper mass and full-column loss are percentages of **all** historical reference mass. Recovery fraction conditions on split mass. Depths to 100 m are searched. There are 13 models and 38 overlapping regional tiles.

| Tolerance | Radius (km) | Split-to-deeper (% all refs) | Recovered (% split) | Paired support (% all refs) | No match to 100 m (% all refs) | Models with split / recovered |
|---|---:|---:|---:|---:|---:|---:|
| 0.5 SD | 100 | 1.4961 | 71.6242 | 4.8817 | 57.6835 | 7 / 7 |
| 0.5 SD | 1,000 | 29.8943 | 98.1780 | 96.7540 | 2.8991 | 13 / 13 |
| 1 SD (primary) | 100 | 1.3779 | 70.3493 | 20.0960 | 36.1314 | 7 / 7 |
| 1 SD (primary) | 1,000 | 15.1466 | 100.0000 | 99.0519 | 0.8765 | 7 / 7 |
| 2 SD | 100 | 1.7829 | 100.0000 | 40.2051 | 15.8425 | 6 / 6 |
| 2 SD | 1,000 | 2.0004 | 100.0000 | 100.0000 | 0.0000 | 2 / 2 |
| Absolute T=0.25 / S=0.1 | 100 | 1.5792 | 72.0048 | 3.2892 | 70.7615 | 5 / 4 |
| Absolute T=0.25 / S=0.1 | 1,000 | 44.4574 | 96.4593 | 95.8787 | 4.3074 | 13 / 13 |

The strict absolute and half-SD settings have nonzero wide-radius recovery in all 13 models; the primary SD1 has seven informative models and six without split. At 2 SD only two models contribute wide-radius recovery. These are different tolerance-defined sets, not four independent replications. At 1,000 km under moderate emissions and 2 SD, no split occurs: its recovery fraction and witness quantities are undefined, not zero.

At 100 km, the high-emissions paired support is only 3.29% at the absolute tolerance and 4.88% at half SD, compared with 20.10% at SD1 and 40.21% at 2 SD. Across tolerances these conditional populations differ. Unconditional split-to-deeper mass decreases from moderate to high emissions at 100 km in three settings and increases at 2 SD. It increases in all four settings at 1,000 km. A general claim that higher emissions increase local split recovery would therefore be false.

## 2. Model and institution sensitivity

| Tolerance | Radius (km) | Equal models (% all refs) | Omit MRI (% all refs) | Equal institutions (% all refs) | MRI share of model-equal recovered mass (%) |
|---|---:|---:|---:|---:|---:|
| 0.5 SD | 100 | 1.4961 | 1.6208 | 1.8072 | 0.00 |
| 0.5 SD | 1,000 | 29.8943 | 24.0522 | 31.7007 | 25.73 |
| 1 SD (primary) | 100 | 1.3779 | 1.2077 | 1.7148 | 19.10 |
| 1 SD (primary) | 1,000 | 15.1466 | 8.0859 | 18.9819 | 50.72 |
| 2 SD | 100 | 1.7829 | 0.8785 | 2.0739 | 54.52 |
| 2 SD | 1,000 | 2.0004 | 2.1671 | 2.6005 | 0.00 |
| Absolute T=0.25 / S=0.1 | 100 | 1.5792 | 1.7108 | 2.0141 | 0.00 |
| Absolute T=0.25 / S=0.1 | 1,000 | 44.4574 | 39.8289 | 42.7577 | 17.30 |

At SD1 and 1,000 km, MRI supplies 50.72% of recovered mass: the all-model mean is 15.15%, compared with 8.09% after its omission. The bridge survives that omission, but its size remains model-sensitive. At 2 SD, CMCC-CM2-SR5 supplies 85.43% of wide-radius recovery; MRI is not the only possible influential model. The complete influence and all leave-one-out ranges are retained in `bridge_influence.csv`.

## 3. The actual matching cell: what changes with depth?

The selection rule is fixed: first deeper native layer with a joint match, then minimum standardized Chebyshev distance within that layer, then lowest native index on ties. The following means condition on split-to-deeper historical reference mass after equal month/tile/model aggregation. They are not means of model-level conditional means.

| High emissions, primary SD1 | 100 km | 1,000 km |
|---|---:|---:|
| First matching native depth (m) | 28.479507 | 19.399261 |
| Depth below historical reference layer (m) | 24.865964 | 18.126057 |
| Reference-layer T residual (degrees C) | 0.687947 | 0.760257 |
| Deeper-minus-reference T (degrees C) | -0.352760 | -0.364825 |
| Deeper-layer T residual (degrees C) | 0.335188 | 0.395432 |
| Reference-layer S residual (archived units) | -0.220023 | -0.780330 |
| Deeper-minus-reference S (archived units) | 0.211872 | 0.640197 |
| Deeper-layer S residual (archived units) | -0.008151 | -0.140133 |
| Cooler and saltier (% selected references) | 93.5675 | 75.9236 |
| Warmer and saltier (% selected references) | 6.4325 | 24.0764 |
| Too cold and too fresh at reference layer (% selected references) | 0.0000 | 8.6597 |

For each saved event, reference-layer residual + deeper-minus-reference difference = deeper-layer residual, independently for T and S. The deeper residual is within the chosen componentwise tolerance; it need not be zero. These differences describe vertical structure in one future scenario/month at the same horizontal cell. They do not measure historical-to-future cooling or salinification, nor movement of a water parcel.

All high-emissions shallow witnesses are saltier at the deeper level in all four tolerances and all three ensemble weightings. Temperature is less consistent: at primary SD1, 75.92% of selected wide-radius reference mass cools and 24.08% warms with depth. At 2 SD the wide-radius conditional mean deeper-minus-reference temperature is +0.291 degrees C; at primary SD1 after omitting MRI it is +0.033 degrees C. At primary SD1, 8.66% of wide-radius selected references start too cold and too fresh at the selected cell, so warming with depth can help their temperature match. Neither uniform cooling nor a universal temperature-versus-salinity dominance claim follows.

The earlier v0.16 adjacent-layer hydrography uses near-30-m references and immediate neighboring levels. Its nearly universal cooler/saltier lower layer is a different diagnostic from the first deeper match for shallow references here. The two results should not be substituted for one another.

## 4. Near-30-m bridge retained

All near-30-m outputs are included rather than restricting reporting to shallow successes. At high emissions and 1,000 km, deeper-only split mass is 19.39%, 3.03%, 0.033% and 23.52% at half SD, SD1, 2 SD and absolute tolerance; the SD1 additionally has 1.59% of all references with recovery in both directions. At 100 km, half-SD and absolute settings retain some shallower-only and bidirectional recovery. These all-level counts are not an equal-opportunity direction test; the original equal-adjacent analysis remains the directional control.

## 5. Verification and current state

- 15 original archive pins and their available member manifests verified. The common wet support, reference queries, model roster and original weighting are unchanged.
- 15,808 tile rows, 416 model rows and 96 weighted ensemble rows; 31,956 auditable selected-query/month records and 988 support rows.
- All 75,088 saved SD1 tile masses replayed; 2,600 model and 200 ensemble values additionally matched. Maximum reported numerical difference is 1.11e-16.
- 50,336 direct raw scalar checks, 712,448 direct raw joint checks and 231,648 KD-tree comparisons passed. The aggregator also checks 63,232 tolerance/radius nesting comparisons and 7,904 identical scenario paired-support values.
- Independent audit checked all tile event-weight sums and support rows, and a fixed first/last sample of 412 witness events against original archives (12,522,456 raw candidate-depth comparisons). All 416 strata were retained, including 209 with no witness. This is not an exhaustive source replay of every saved witness.

This specific analytical goal is complete. Remaining original-source reconstruction, formal author/reuse decisions and durable publication deposit are separate existing tasks. No extra biological-response model, submission or merge was performed.

## Evidence files

`bridge_tile.csv.gz`, `bridge_model.csv`, `bridge_summary.csv`, `bridge_scenario_contrast_unit.csv`, `bridge_scenario_contrast_summary.csv`, `bridge_influence.csv`, `TableS11_shallow_complete.csv`, the per-model checkpoint witnesses/support, `SCORING_QA.json`, `aggregation_qa.json`, `INDEPENDENT_WITNESS_AUDIT.json`, and `FigureS5_bridge_complete.png/.svg/.pdf`. All claims above derive from these saved results and the pinned archived model fields.
