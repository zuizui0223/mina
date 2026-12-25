# 27-model DJF offshore common-support results — 2026-12-03
Exploratory branch; original manuscript unchanged. Successful run 47030027395/job 143992322683, workflow ecac0fd74f91cc14ad151aa19c5d45ef41cd5650. Artifact 15683382670 (10856079 bytes, SHA256 eb22da2d78e647643da4df4c21a451ccfe5061a4a347587f98e36aca9731c44a). All 27 pre-frozen models, all nine stores/model, exact common marine sample-center validity; 16 institutions. All 27 individual extraction jobs previously verified. Model-internal 1995–2014 monthly DJF reference climate within100km, nearest analogue within300km under future 20-year climatologies. Standard componentwise thresholds 10 SIC pp, .25C SST, .1 SSS. No GPS reference, observational correction or biological tolerance. Fixed OSI summer mask, sample-center distances approximate native model-cell location.
## Primary model-equal means, 100km maximum native mapping displacement
8148/8256 marine sample centers, 1334/1362 coastal tiles, all 108 recorded breeding tiles. Percentages are average fraction of reference center-month climate vectors per tile, NOT proportion of tiles, individual birds, or habitat lost.
| Scenario | All <=100 | All 100–150 | All 150–300 | All none300 | Recorded <=100 | Recorded 100–150 | Recorded 150–300 | Recorded none300 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| historical split |58.08|9.85|10.51|21.55|64.41|9.84|10.40|15.34|
| SSP245 mid |23.84|9.20|16.46|50.50|27.67|10.33|20.19|41.81|
| SSP585 mid |16.86|8.06|16.56|58.51|20.61|8.28|20.74|50.38|
| SSP245 late |10.18|5.89|12.58|71.35|12.74|6.15|15.42|65.69|
| SSP585 late |2.27|2.06|6.88|88.79|3.60|2.51|9.18|84.71|
High-minus-moderate none300 +8.015/+17.442 pp all mid/late, +8.566/+19.024 pp recorded. Positive models 22/27 and 27/27 all, 23/27 and 27/27 recorded. Institution-equal late none300 72.22/89.27% all, 66.69/85.03% recorded; high-minus-moderate +17.05/+18.34 pp. Model range late high 49.43–100% all, 40.70–100% recorded. Past split compares 1995–2004 to 2005–2014 (10-year vs 10-year), not a duration-matched formal control for future 20-year windows.
## Mapping-distance sensitivity, standard climate thresholds
| Maximum mapping | Common centers | All/recorded tiles | Late none300 moderate/high all | Late none300 moderate/high recorded | Models positive all/recorded |
|---|---:|---:|---:|---:|---:|
|100km|8148|1334/108|71.35/88.79|65.69/84.71|27/27,27/27|
|75km|8044|1116/77|70.63/88.29|63.01/82.64|27/27,27/27|
|50km|6685|194/29|68.02/86.55|61.85/81.08|27/27,26/27|
Different subsets of coast, not identical spatial populations across cutoffs. All model rosters unchanged. 50km sensitivity is severely selected support, not a substitute for primary. No quantitative statement about all tolerance sensitivities until their full artifact is read. No species-specific niche claim.
## Integration
Same-tile comparison with earlier Aug–Nov forward novelty launched at 0bb9046a304a87b6c1854f6ed2bdd1a1d511f041. Run 47030568398 failed with KeyError because integer 0/1 recorded labels used as dataframe column selection, before reporting any complete result. Label-mask repair 8eeb4a8f1fe528a24985a824d13c246b838d164e and retry workflow 750e1c749ca877c98e2a2a080a6ca1e1d906f689. No change of thresholds, weights, model roster or primary results. Need keep distinctions: earlier endpoint compares future climate to continent-wide historical coastal climate; new endpoint searches for local historical marine climate in future within finite radius; seasons also differ. Joint association is descriptive only. Submission remains frozen.
