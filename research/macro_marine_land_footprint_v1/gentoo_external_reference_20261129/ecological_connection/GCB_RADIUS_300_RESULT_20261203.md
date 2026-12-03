# Radius budget 300-km results — 2026-12-03
Full 27-model run 47048392015 success and readback run 47050885270 success (artifact 15691993315, sha256 c707d566b8ecedf622ffded64973065dc70fe68969dafe7f7c8c679ee9479a9c). 1334 eligible tiles, 108 recorded, 16 institutions. Exact legacy 300-km category error 3.33e-16. Model-equal means at standard tolerance 1x, mapped native cutoff 100km, recorded cohort:
| Period/scenario | A(100) | A(300) | Absolute gain 100->300 |
|---|---:|---:|---:|
| historical split |64.41%|84.66%|20.24 pp|
| mid SSP245 |27.67%|58.19%|30.52 pp|
| mid SSP585 |20.61%|49.62%|29.01 pp|
| late SSP245 |12.74%|34.31%|21.57 pp|
| late SSP585 |3.60%|15.29%|11.69 pp|

Late high-minus-moderate absolute gain -9.88 pp (23/27 models negative; 15/16 institutions negative), mean model-level recovered fraction (A300-A100)/(1-A100) 27.43% vs 12.64% (-14.79 pp; 25/27 models, 16/16 institutions negative; institution-equal delta -13.97 pp). Do not substitute ratio of ensemble means (24.72% vs 12.12%). Absolute gain smaller under late high at all 3 predeclared tolerance multipliers (0.5/1/2): recorded delta -6.78/-9.88/-9.09 pp; recovered fraction -8.07/-14.79/-22.19 pp. Not universal across individual models. All-coast standard gain 18.47 vs 8.94 pp (26/27 negative), fraction 22.28 vs 9.44% (27/27 negative). 
Important nonmonotonicity: mean absolute gain larger at mid-century than historical split and late-century under both scenarios; historical split has different averaging duration and cannot serve as matched temporal control. Compare mid vs late future windows descriptively. No claim of generally monotonic erosion of mobility benefits, biological fitness or adaptive capacity. Relative recovery fraction is model-level ratio after equal-tile aggregation, conditional on nonzero lost fraction. 
1000-km run 47050885312 pending at this readback. Independent block audit uses original 250-km geography, equally weighted blocks and deterministic leave-one-institution/block sensitivities, fixed query and radius, same 300-km artifact. Results of this extra audit are not yet known. Main/DDI manuscripts unchanged.
