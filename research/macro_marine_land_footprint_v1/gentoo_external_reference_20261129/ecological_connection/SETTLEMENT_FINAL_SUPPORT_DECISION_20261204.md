# Settlement phenology — final support diagnosis and decision (2026-12-04)

Post-result diagnostic source code b81efa7352defca5e5c38401bb5f57d974205435, workflow d43d1cc7f612ca235a6f6edfc695f14f9527186f, run [47252539052](https://github.com/zuizui0223/mina/actions/runs/47252539052) succeeded. Artifact 15803111458 SHA256 1b124be35632377ff0dc92a6145dd01264bf5a08c68c7f396ce4264854f2773a. Replayed frozen panel and original compound coefficients via weighted Frisch–Waugh–Lovell residualization. Previous response receipt in SETTLEMENT_PAIRED_RESPONSE_RESULT_20261204.md (01d0fbaf5b7dab5dfd1d5dfeab9ffbaac2809f40).

## Identifiability, not a replication
| Matching scale | Nonzero species-pairs | Distinct nonzero tile-year transitions | Tiles | Blocks | Transition years | Compound slope, encoded days per pp |
|---|---:|---:|---:|---:|---:|---:|
| 0.5 |42|35|14|4|9|-0.276897|
| 1 |1|1|1|1|1|-1.179474|
| 2 |1|1|1|1|1|-12.974217|

At standard and double scales all raw squared compound-predictor information is concentrated in one tile (133104), one block (-10:6), one transition year (2021). Removing any of these eliminates all feature variation. Standard compound change range 0 to .1486486486; double 0 to .0135135135. The double-scale predictor equals the standard predictor times 1/11 (max residual 1.73e-18), hence apparent sign consistency and inverse coefficient rescaling are the same contrast, not independent robustness. All defined omission fits retain the influential exposure; 5/5 defined block omissions therefore mislead if interpreted as generalization. Full primary M3 block CV remains HOLD.

At half scale, 35 distinct changed exposures (14 tiles, four blocks); negative coefficient in all 6 block, 9 year, and 19 tile omission fits. This is descriptive sensitivity, not promotion to primary. Its full-block ridge MAE M0 7.4259506, M1 7.7549402, M2 7.8287728, M3 7.4954445 encoded days: M3 improves on M2 by .3333283 (5/6 blocks) but is worse than M0 by .0694939. No robust improvement over the basic species/year model. The four exposure-bearing blocks overlap geographically and are not independent ocean basins. No p-values or inferential causal statement.

## Final decision
The standard-scale two-axis historical compound predictor is not generally identifiable in this cohort. Close the bounded phenology exploration; do not adjust radius, season, threshold, sample or outcome to rescue a positive coefficient. Air-temperature association is exploratory and not a new broad biological result relative to the source paper. Measured-support salinity gate failed at all 22 tiles; all-valid background-dependent EN4 cannot be passed off as direct observation. Source date epoch and camera roster remain unresolved. Antecedent-season two-axis analysis is not a validation of the projected DJF three-axis diagnostic. The primary biological bridge remains unestablished. Preserve null/support-failure evidence and the frozen manuscript. An independent future test requires new appropriately timed observations with nondegenerate compound exposure across multiple genuinely separated regions and verified date/camera semantics, not additional fitting of this panel.

## Manuscript implication
Retain physical climate exposure as the defensible main result. In the internal evidence ledger, distinguish the observed-support hold from the completed exploratory two-axis association and one-transition identifiability failure. Do not add the large slope to abstract, claim causation, or upgrade GCB readiness on this basis. No external submission, publication, data redistribution, or author contact.
