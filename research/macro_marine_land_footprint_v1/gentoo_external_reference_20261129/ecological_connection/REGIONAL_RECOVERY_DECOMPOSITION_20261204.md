# Local obstruction versus regional recoverability — exploratory AP–Ross decomposition (2026-12-04)
Follow-up to CROSS_BUDGET_RESULT_20261204.md. Executed locally from the three pinned regional shards (15812918185, 15813539058, 15813656932; original run 47275461889). All source ZIP SHA256, CRC and internal manifests verified. Code at 51b67f3d84261a862d362cb172b5ef3ff6e65e38; local and Git code blob 0d06a573f34625a9ebc23816b5f68e0600608347 identical. 144 regional summaries, 72 AP-minus-Ross decompositions and 72 cross-budget component summaries; max source mass identity error 5.55e-16, max decomposition closure error 2.13e-14 pp. No new CMIP6 native-field run. Post-result exploratory diagnostics, not preregistered. The two regions have distinct local reference climates; no matching for full baseline-state identity across regions.

## 1. Why the 300-to-1,000-km cross-budget contrast differs
Let G=A585(1000)-A585(300), P=A245(300)-A585(300), C=G-P=A585(1000)-A245(300). All terms are matched fractions, not counts or identical-vector replacement. Late-century, recorded cohort, standard scale, tile/model weighting:
| Region | Moderate 300 (%) | High 300 (%) | High 1000 (%) | Distance gain G (pp) | Scenario penalty P (pp) | Net C (pp) |
|---|---:|---:|---:|---:|---:|---:|
| AP | 33.78 | 13.68 | 52.80 | 39.12 | 20.09 | +19.02 |
| Ross | 34.91 | 10.34 | 16.42 | 6.08 | 24.57 | -18.49 |
AP-minus-Ross C = 37.52 pp = 33.04 pp distance-gain difference + 4.48 pp smaller equal-budget scenario penalty. Across 9 scale/weight settings, gain difference +21.68 to +33.92 pp, penalty difference AP-minus-Ross -7.56 to +0.47 pp, net difference +21.22 to +41.10 pp. The cross-budget gap is mainly associated with weaker distance gains, not simply a larger high-minus-moderate penalty at 300 km.

## 2. Local minimum cardinality classes, conditional wider matches
K=min number of signed bound violations among eligible 100-km candidates (K=0 already matched). For region r, p_rk=weighted fraction of all reference states with K=k; q_rk=weighted fraction with K=k AND strict 1,000-km match divided by p_rk. Ratios of weighted masses, not averages of individual model ratios. Within each scenario, A_r(1000)=sum_k p_rk*q_rk. Decompose AP-minus-Ross via the symmetric two-factor identity:
composition=sum_k (p_APk-p_Rossk)*(q_APk+q_Rossk)/2;
conditional recoverability=sum_k (q_APk-q_Rossk)*(p_APk+p_Rossk)/2.
This is an arithmetic midpoint decomposition, not causal attribution, a physiological threshold or adjustment for differences within K.
| K | AP class mass (%) | Ross class mass (%) | AP conditional recovery (%) | Ross conditional recovery (%) | Models AP>Ross / defined |
|---|---:|---:|---:|---:|---:|
| 0 | 2.00 | 2.78 | 100 | 100 | not relevant |
| 1 | 46.84 | 45.76 | 61.3 | 21.6 | 22/27 |
| 2 | 43.67 | 36.88 | 46.5 | 8.8 | 23/27 |
| 3 | 7.48 | 14.58 | 23.6 | 3.5 | 16/20 |
Late SSP585 recorded, standard scale, tile/model. For K=1/2 respectively four/three paired models negative, one tie each; K=3 two negative, two ties, seven undefined and excluded.
AP-Ross 1000-km availability gap 36.382 pp = 0.595 pp composition + 35.787 pp conditional recoverability. Across nine sensitivities, gap 23.06–42.76 pp; composition -0.59 to +1.20 pp; conditional contribution +22.06 to +42.58 pp. Conditional contribution divided by gap 94.90–101.50%; >100% possible when composition opposes gap, not a proportion of causal effects. All 72 region-paired settings (2 cohorts, 2 periods, 2 scenarios, 3 scales, 3 weights) have positive AP-Ross conditional differences for each K=1,2,3. These are correlated sensitivities, not independent tests. Late SSP585 all-coast gap 27.66 pp (1.64 composition + 26.02 recoverability); nine-setting conditional contribution +14.95 to +35.61 pp.

## 3. Which physical combinations distinguish regions?
Late SSP585 recorded, at 1000 km:
| State of subset matches | AP (%) | Ross (%) | Ross excess (pp) |
|---|---:|---:|---:|
| SIC matches but no SST+SSS match | 44.14 | 64.89 | +20.75 |
| Neither subset matches | 0.82 | 13.76 | +12.94 |
| Both subsets match separately, no joint match | 2.19 | 4.73 | +2.54 |
| SST+SSS matches but no SIC match | 0.04 | 0.19 | +0.15 |
These four disjoint terms sum to the 36.38-pp AP-minus-Ross joint availability gap. All nine sensitivities positive for each excess. Lack of temperature–salinity matches is a major part of the gap, not a causal driver estimate.
At 100 km, uniquely minimal warming+freshening is more frequent in AP (27.51%) than Ross (16.08%), whereas uniquely minimal less ice+warming+freshening is more frequent in Ross (11.50%) than AP (0.97%). Ross-minus-AP contrast over nine settings: -12.50 to -3.58 pp for the pair, +5.58 to +15.48 pp for the triple. Local signed patterns are NOT jointly cross-tabulated with wider matches in these aggregates; cannot infer recovery of that specific pair or triple. No claim Ross warms/freshens faster, no attribution to circulation or meltwater.

## Integration decision
The most informative connection is a different conditional geography of climate analogues at comparable local cardinality, beyond the trivial nesting of match sets. Candidate result paragraph: "Under high late-century emissions, the wider-domain availability gap between breeding-recorded Antarctic Peninsula and Ross Sea anchors was 36.4 percentage points. Symmetric decomposition by the minimum number of local signed bound violations associated 35.8 points of this gap with differences in conditional regional analogue availability and only 0.6 points with differences in local class frequencies. Across nine scale/weight settings the conditional component remained positive. These descriptive differences do not establish identical local climate change, biological tolerances, or behavioral compensation." Recommend combine with cross-budget decomposition in a single optional supplementary panel, not add a fifth main figure automatically. Prior v0.4 unchanged; review author decision before changing main claims.
Outputs local SHA256: regional_recovery.csv d38ded7e0784ddd252355b1f4945f6f44bad0934a095d396934d82899c785809; regional_gap_decomposition.csv b8ee52e244963407fee4a02e3589476e72ffbd99daa8d2d51cb8dfd6090d41c7; cross_budget_components.csv 6225baf9414b652c7c4b7d61600af12516c713c224d2b3ae7209c1cd5acbcf3d; paired_recovery_model_signs.csv 300bf5317efe56b327e169bf5244ef19364b55814da5ebfe11c7bd3dc5be0df1. CSVs local chat delivery, not committed. Run code against the three verified shards to regenerate. AP 52 recorded tiles in 5 blocks, Ross 14 in 3. Descriptive regional comparison, not independently sampled regions; no biological outcome validation, no demographic implications, no source redistribution or submission.
