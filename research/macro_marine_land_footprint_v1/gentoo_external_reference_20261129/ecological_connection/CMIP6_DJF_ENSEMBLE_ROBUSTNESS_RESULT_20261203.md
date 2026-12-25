# DJF ensemble robustness — executed 2026-12-03
Separate exploratory branch; manuscript unchanged. Frozen 27-model common-support artifact 15683382670 and joint geography artifact 15688662111 verified by SHA256 and internal manifests. Audit workflow 75abd9402f1c5ebdc796e2681cff30c815a0e069, run 47042407316/job 144033774433 completed successfully; artifact 15690155075 (12900 bytes; SHA256 ae8f570465ab2c6ef52916ecf930cf02ba5de25a9ec38c941e0d045a80c2ab06). All 27 models and 16 institutions retained. Primary 1334 coastal tiles/108 recorded. Late century high-minus-moderate contrast in fraction of earlier local climate vectors with no analogue within300km. Not habitat or movement forecast.
| Cohort | Scale | SSP245 none300 % | SSP585 none300 % | Delta pp | Positive models | Positive institutions | Equal institution delta pp | Leave-one-institution range pp | Equal block delta pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All |0.5|86.98|95.36|8.37|27/27|16/16|8.01|7.23–8.53|8.05|
| All |1|71.35|88.79|17.44|27/27|16/16|17.05|15.76–18.06|16.04|
| All |2|47.60|76.70|29.10|27/27|16/16|30.21|28.49–31.69|28.24|
| Recorded |0.5|82.43|93.49|11.06|26/27|16/16|10.26|9.24–10.94|9.30|
| Recorded |1|65.69|84.71|19.02|27/27|16/16|18.34|17.04–19.38|17.51|
| Recorded |2|40.71|70.59|29.87|27/27|16/16|30.32|28.16–31.67|28.81|
All coast 27/27 positive at all nine combinations of mapping cutoff (100/75/50km) and climate scales (.5/1/2). Recorded subsets less unanimous, e.g. 50km, .5x 23/27; all aggregate contrasts positive. No model independence assumed; leave-out ranges are deterministic sensitivity, not CI.
## Separate geography attrition from cell remapping
On identical 1116 coastal/77 recorded strict75 subset, standard high-minus-moderate contrast computed from 100km then75km mappings: 17.650/17.654 pp all, 19.623/19.625 pp recorded. On identical 194 coastal/29 recorded strict50 subset, 100km then50km mappings: 18.930/18.532 pp all, 19.677/19.223 pp recorded. At standard scales the same-subset remapping effect on scenario contrast is small (<.46pp); spatial attrition remains substantial. Does not demonstrate fine-scale swimming-path validity.
## Next gate
Cross-season comparison was repaired and documented in c1d87296e53c02cd2e5ddb4a0000c5e5a1b233b4. Its late >50% reference-loss categorical result is saturated and cannot itself isolate direction. Independent matched DJF direction implementation 359d3e88d9632d69665af670b990c7971d6aa329/workflow 2e23e9b91cb721ec4296b4ba5f865e5ba5d45381, run 47042238025 includes fixed scales and model-specific historical Q95 calibration; requires reverse exact replay. 50km subset completed with replay error 3.61e-16; primary100 and75 not yet confirmed at this write. Q95 uses in-sample two ten-year historical windows; not independent validation or biological tolerance. No changes to prior endpoints/submission.
