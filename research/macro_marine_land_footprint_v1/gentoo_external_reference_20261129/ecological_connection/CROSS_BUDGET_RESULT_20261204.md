# Cross-budget analogue availability — exploratory follow-up (2026-12-04)

## Question and estimand
For the same cohort, period, tolerance and averaging convention, compare the *fractions* of reference climate states matched by at least one future joint analogue at two different scenario/radius combinations. Define C(Rlo,Rhi)=100[A585(Rhi)-A245(Rlo)] percentage points. Evaluate all six ordered radius pairs Rhi >= Rlo from {100,300,1000} km, both periods, all three existing multipliers, three weighting conventions. This is a post-result exploratory aggregate diagnostic, not preregistered, not a new CMIP6 fit, and not a measure of actual foraging or adaptive compensation. Positive C means the aggregate matched fraction exceeds the comparator; it does not demonstrate that the same historical reference states are recovered. Negative C does not establish no compensatory behavior or biological impact. No interpolation/extrapolation beyond evaluated radii, no new threshold selection.

## Provenance and execution
Script radius_cross_budget.py, commit 2a39765c5dd7e9e54ecbf61e591a47fefea42307. Executed locally on verified v0.4 source artifact 15816342708 (run 47282042217) and three source regional shards 15812918185, 15813539058, 15813656932 (run 47275461889), all archive SHA256 and internal manifests verified. The regional model endpoints reproduce exactly across aggregate and shard tables; max error of reweighted 100/1000-km endpoints versus existing regional summary = 1.11e-16. All regional model/block radius fractions are monotone. Output 864 regional rows and 216 full-coast rows, plus coverage and receipt. Local outputs SHA256: regional_cross_budget.csv 4d29034a327b1cab49481703bb036584bc3ef571d705f6666b5996fd7cb285a1; full_coast_cross_budget.csv e54441fb49c4e0fde53fa66f60138efb34cc5991fe346fd9179f987e2cf8420a; regional_support.csv 68b1e8b0cf89dedb1edbf1a7ceb786dc899605af59e3755933096bf0a8d0ebf2. Script and summary archived here; CSVs delivered in chat, not committed. Reproduce with python radius_cross_budget.py REVIEW.zip SHARD0.zip SHARD1.zip SHARD2.zip OUTDIR.

## Late-century standard-scale tile/model means
Comparator: SSP2-4.5 at 300 km versus SSP5-8.5 at 1000 km. Values are percent matched; delta is pp; counts are negative / positive / tied among 27 paired models.
| Cohort | Region | Moderate 300 | High 1000 | Delta | Negative / positive / tied |
|---|---|---:|---:|---:|---:|
| all | Antarctic coast | 28.58 | 35.41 | +6.83 | 8/19/0 |
| recorded | Antarctic coast | 34.31 | 46.06 | +11.75 | 5/22/0 |
| all | AP | 34.75 | 45.83 | +11.08 | 10/17/0 |
| all | Ross | 33.58 | 18.17 | -15.41 | 24/1/2 |
| all | AmBel | 23.02 | 16.01 | -7.02 | 17/7/3 |
| all | Prydz | 27.54 | 29.97 | +2.43 | 10/13/4 |
| all | Terre Adelie | 20.53 | 15.53 | -5.00 | 15/5/7 |
| recorded | AP | 33.78 | 52.80 | +19.02 | 3/24/0 |
| recorded | Ross | 34.91 | 16.42 | -18.49 | 24/1/2 |
| recorded (LIMITED) | Terre Adelie | 19.56 | 15.53 | -4.04 | 14/5/8 |

Across 3 scales x 3 weighting conventions, recorded AP C(300,1000) ranges +9.13 to +19.02 pp; recorded Ross -31.32 to -4.82 pp. Institution weighting at standard scale: AP positive in 14/16, Ross negative in 15/16. Full recorded coast +2.91 to +11.75 pp, full all coast -6.99 to +7.55 pp (not uniformly positive). All-coast regional ranges: AP +3.39 to +18.27; Ross -30.63 to -3.41; AmBel -17.08 to -1.05; Prydz -7.22 to +4.24; Terre Adelie -18.14 to +0.64 pp.

Other ordered comparisons, recorded regions, late-century range over nine settings:
| Region | 100->300 | 100->1000 | 300->1000 |
|---|---:|---:|---:|
| AP | +1.78 to +5.26 | +28.04 to +46.89 | +9.13 to +19.02 |
| Ross | -17.25 to -0.93 | -9.49 to +4.00 | -31.32 to -4.82 |

Thus the Ross 100->1000 comparison is not sign-robust and must not be generalized as absolute failure of any distance expansion. At mid-century recorded C(300,1000) AP +10.82 to +28.61; Ross -7.26 to +6.22 pp; standard-scale tile means AP +23.97, Ross -1.74 pp. Descriptive regional contrast, not an independent formal region-by-scenario test. AP recorded 52 tiles/5 blocks, Ross 14/3. Terre Adelie recorded one tile is limited; DML/Weddell absent. No model-sign count as independent biological replicates.

## Interpretation and integration decision
The result makes the fixed-origin exposure question more concrete: an equal expansion of the geometric search budget is associated with very different *aggregate analogue availability relative to the moderate pathway*. In late-century recorded AP, increasing the budget from 300 to 1000 km more than offsets the scenario difference in the matched fraction; in Ross it does not, robustly across existing scale and weighting choices. No causal or behavioral interpretation; no claim of measured mobility, accessible ocean paths, energetic costs, same-vector replacement, regional refuge status, or demographic impact. Existing Figure 4 and v0.4 review remain unchanged. Candidate compact discussion sentence or optional supplemental sensitivity panel after author review; do not inflate the number of principal outcomes or reopen failed response analyses. Source rights and author-review holds remain.
