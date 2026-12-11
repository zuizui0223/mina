# Executed synthesis extension — 2026-12-11
Frozen design 977fc67590007860f36386c52b2425d5fc7282f7. Prior annual coast/petrel outcomes known. New penguin recalibration uses exactly 196 eligible source histories, 190 retained at primary 25km/1000km and 24,953 points; every support record at 1000km replayed. 27 models/16 institutions/33711 centres; 138348 deployment-model-scenario-method-scale-cutoff rows; 2160 prior model summaries compared at absolute scale1 (both cutoffs and season supports), maximum difference 2.220446049250313e-16. Annual coast scales transferred, not fit to animals. Initial aggregation typo seasons/season repaired and full calculation rerun, no threshold changes. 752 scenario summary groups; scalar-Q calibrations with undefined joint loss explicitly excluded from joint decomposition, no fabricated joint values. All partition and scenario difference identities verified.
## Annual SD1, late SSP585, tracked positions (%)
| Group | n deployments | SIC | SST | SSS | Joint | Joint-only used | Joint-only available | Models with positive joint-only used |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Signy ADPE crèche |7|0|5.63|0|15.73|10.10|9.18|5|
| Signy ADPE guard |12|0|3.70|0|16.26|12.55|11.16|4|
| Signy ADPE incubation |5|0|3.70|0|17.32|13.61|11.16|4|
| Signy CHPE crèche |3|0|7.02|0|15.34|8.33|8.07|5|
| Signy CHPE guard |17|0|4.30|0|12.17|7.86|8.21|6|
| Signy CHPE incubation |23|0|4.87|0|14.40|9.53|8.69|5|
| Signy GEPE guard |3|0|3.70|0|15.57|11.87|11.34|4|
| Signy GEPE incubation |4|0|3.70|0|15.03|11.32|11.34|4|
| Hukuro ADPE stage unknown |12|16.47|22.22|0|39.91|11.94|15.19|7|
| Pointe Géologie ADPE stage unknown |104|2.51|8.48|1.32|38.91|28.39|28.71|19|
| NPDC petrel (78 birds) |—|14.48|35.81|0.73|49.83|11.16|12.55|20|
All ten penguin panels have positive model-mean joint-only loss, with many structural zero models at Signy; not ubiquitous per model or evidence of greater used-site loss. Different protocols not pooled. NPDC previous result, not a new sample.
## Paired scenario partition, annual SD1 late, model equal
| cohort | joint moderate/high | joint-only moderate/high | delta joint-only pp | positive/negative/tied models |
|---|---:|---:|---:|---|
| all coast |10.50/30.44|6.70/16.19|+9.49|23/4/0|
| East 30–150E |17.01/46.10|10.06/20.97|+10.91|21/6/0|
| Pygoscelis recorded |5.56/19.43|4.39/13.10|+8.71|26/1/0|
| BAS snow petrel modern |16.32/41.75|10.26/18.81|+8.55|21/6/0|
| NPDC petrel used |22.55/49.83|4.46/11.16|+6.71|18/8/1|
| NPDC available |27.43/55.51|5.68/12.55|+6.86|18/9/0|
All-coast joint high-minus-moderate +19.945 pp (27/27 positive); scalar-union +10.451 pp, joint-only +9.494 pp (47.6% of aggregate scenario contrast). Joint-only delta range -19.55 to +62.01 pp; institution equal +12.386 pp. Equal geographic block +10.000 pp (22/27 positive); detrended SD1 tile equal +9.459 pp (23/27). At .5/1/2 annual SD late, joint-only differences +8.09/+9.49/+3.10 pp, 22/23/22 positive; mid +2.61/+1.55/+0.15 pp, 21/23/18 positive. Ratio of model/tile-weighted aggregate joint-only mass to mass with all scalar matches is 6.96% moderate, 18.89% high; separate per-model conditional ratio increases in 25/27 (post-summary calculation). Unconditional increase counts and conditional increase counts differ. No causal statement about covariance or fixed marginal rates. Penguin model-mean joint-only delta positive 9/10 panels; Hukuro -2.05 pp; many ties; Pointe Géologie +17.64 pp (18 positive/1 negative/8 ties). Petrel matched available changes similar to used. Historical split remains unequal averaging-duration comparator, not independent null. 
## QA and delivery
Exact prior input ZIPs d0f130d1300f12d42b6f6d1a7dc30bd734821e7a7d9cbe201136a19345b2d06f (axis calibration) and c12ce7dffccd65302c79a675493bf5a2cb975ac9e70248dacecc450e8bd3bd73 (tracking replication). Executed penguin_calibrated.py SHA256 a6d3b45e2821f7e8bb9a9f79e7a3e07e3fdd9724533277b8b40fc6869df8cdaa; scenario_bridge.py f4e93c219e3b4ff8bbd3469f93e7f4c251bfebde2cede8fd359d8e4a8456424f; render_figures.py b1de8f2ef1713e33c56ef07217952992c01b1c4986b7965a1e793550a18060bb. penguin_model.csv ed71e544e7a534ee64086fcdc5f63d833c3c89ccb0d26402acb5cd3695113f1a; penguin_summary.csv 52dccb46397199fe221e2cfc957245336154c290e14da0e756577302b8d9f359; scenario_summary.csv 49b2095df7fd8d50bed65662f0fb64f0a773ba1c05af4bcbf61b90cf8fba579c; penguin_qa.json 2e5320f3c9b840e0d3864ddea7cbd7358703a883aa286144966329087661de3d. Three figures generated locally from exact tables, PNG and SVG, preview inspected and overlapping annotation moved. Figure 2 is coastal tile scatter, not continuous raster. Full code, aggregate tables and figures delivered in separate local companion bundle; raw tracks not redistributed. Main and earlier versions untouched. 
