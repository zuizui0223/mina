# Three-axis conditional marine-use niche transfer — executed 2026-12-02
Separate exploratory branch. Frozen analysis 856ca11fcac4187c4e7ddc5ebab5ce793b4e5dd8, workflow 53ad2c46aa2559a7a35feab69111cdadafe30435, completed run 46888952528/job 143487507393. Aggregate artifact 15607712950 (17101 bytes, SHA256 7d9f8c987d01ebc29d5ebd61a25d93b86478297dd22520d35fe1183c8a0c03af). Same pinned EN4 snapshot and OSI/GPS source support; no raw tracking positions released. Linear primary, additive quadratic secondary, fixed ridge 0.05; held region or year excluded from scaling and fitting. Conditional multinomial choice among valid cells in the same 50km distance ring, monthly, relative to uniform availability; equal site, season, deployment, month weighting. Positive gain in nats/fix = higher held-out log score. Marginal range coverage is a necessary, not sufficient, check of non-extrapolation. 
## Geographic transfer — ADPE
| Held site | train/test n | linear gain | quadratic gain | used marginal coverage |
|---|---:|---:|---:|---:|
| Hukuro Cove |124/5|-.005607|+.024862|.7000|
| Pointe Geologie |29/100|-.092297|-.173549|.9941|
| Signy |105/24|-.055218|-.048795|1.0000|
Primary geographic gate FAILED, 0/3 gains positive. Near-complete marginal coverage in two large held samples yet negative gain. Nonlinear model 1/3 positive, only the smallest held site with poor envelope coverage. Site, stage, GPS vs SSM, and year confounding remain; not proof of adaptation, plasticity or intrinsic different regional niches. No geographic prediction for CHPE or GEPE (single site). 
## Temporal transfer — separate site/species/stage
| Panel | Held season start | train/test n | linear gain | quadratic gain | marginal coverage |
|---|---:|---:|---:|---:|---:|
| Pointe Geologie ADPE unknown |2010|70/30|+.039253|-.263005|.5500|
| Pointe Geologie ADPE unknown |2011|70/30|-.019451|-.078442|.8152|
| Pointe Geologie ADPE unknown |2012|60/40|+.003744|-.082571|1.0000|
| Signy ADPE guard |2011|7/5|+.076965|-.326397|0|
| Signy ADPE guard |2013|5/7|+.239590|-2.831904|0|
| Signy CHPE guard |2011|14/3|+.067619|+.118354|1.0000|
| Signy CHPE guard |2013|11/6|+.214369|-.199036|.1553|
| Signy CHPE guard |2015|9/8|+.111390|+.083234|1.0000|
| Signy CHPE incubation |2013|9/14|+.423512|+.580055|.0063|
| Signy CHPE incubation |2015|14/9|+.086432|+.573763|.9384|
CHPE linear 5/5 positive gains; temperature coefficient negative and salinity positive in all five trained folds, ice unidentifiable in guard (constant zero) and negative coefficients in the two incubation fits conditional on other axes. Only 3/5 folds have >=80% marginal range coverage; guard 2013 and incubation 2013 are largely extrapolations. Model score improvements under extrapolation are diagnostic only. No independent significance, causal preference, population inference or future suitability. ADPE guard temporal gains positive but zero marginal coverage, quadratic highly unstable. All folds retained, no winner selection.
## Decision
Prioritize source-support expansion of CHPE (same published BAS archive includes Laurie, Monroe, Powell and Signy; non-Signy metadata/anchors not previously audited) before any new model family. External Deception Island GPS archive and NOAA King George Island Argos dataset are potential independent sources, not acquired or verified here. Data device/stage/season differences must be handled separately. Do not project this model into future SST/SSS/SIC (season and potential-temperature mismatch, failed transfer gate). Preserve frozen submission and all null results.
