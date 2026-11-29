# V35–V35b decision: synchronous multispecies counts and conditional composition
2026-11-29 JST. Exploratory historical comparison, not a demographic forecast. Separate branch from e45fc73ef401398793538c6ed9ce588c99123045 to preserve ongoing work. No main merge or submission.

## Actual dated support
Protocol and original source support code at 67e8755e3b2f86cf4416ef154ec168ee53ecc0f9. Successful [run 46271155123](https://github.com/zuizui0223/mina/actions/runs/46271155123), [artifact 15313618494](https://github.com/zuizui0223/mina/actions/runs/46271155123/artifacts/15313618494), downloaded ZIP SHA256 0db6d903dcadf9ac4bba1eb220d53686eb5bd3d5d2f0d1b6bb9fdd7e1b448ca8 and CRC verified. Four frozen MAPPPD v5 source hashes checked; 5487 distinct raw observation IDs, 3903 three-target-species nest rows. 1466 dated in-frame ground rows 1995–2025 after exclusion of 70 outside frame, 1055 outside period, 829 not ground, 483 incomplete/inconsistent date. 178 exact-date event rows have at least two valid species, 242 season-citation event rows; latter is a different duplicate rule, not a strict superset. No unrecorded species zero-filled. Same site/date/vantage/citation does not verify full coverage or identical colony boundaries. All original 594 geographic assignments reproduced.

Exact-date support after join to the original complete 1323 coast tiles, primary common 2004–2010 and 2013–2018 marine calendar years:
|Counted species|Events|Site-seasons|Sites|Tiles|Blocks|Informative blocks (>=2 tiles)|Repeated sites|Repeated blocks|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|ADPE+CHPE|20|15|6|6|4|1|2|2|
|ADPE+GEPE|35|26|13|12|3|2|3|1|
|CHPE+GEPE|100|74|22|17|6|5|9|2|
|All three|14|10|3|3|3|0|1|1|

The frozen five-informative-block spatial gate passes only for the chinstrap–gentoo pair in this window; none passes repeated-site temporal gate. Recent 2015–2025 exact-date support for CHPE+GEPE is 55 events, 17 sites, 13 tiles, four informative blocks; all-three eight events, three tiles, zero informative blocks. The prior annual-only 365-row support audit differs because it discarded ambiguous repeated within-season records before date matching; do not compare those group counts as identical estimands.

## Executed composition result
Pre-calculation contrast protocol 53c82b8506b6f24dd84e2a9e4c8848abc9e49322. Conditional log(1+GEPE)-log(1+CHPE) per matched date, median within site-season, equal-season mean per site, equal-site mean per tile; within-block equal-weight concordance. Primary predictor is original V30c P100 residual after weighted within-block regression on SIC/SSS/SST and four terrain variables, using all 1323 physical tiles independently of outcome. V30c R² 0.19343374844114603; all four seasonal/regression coefficient sets reproduced (max absolute coefficient error 5e-16), 24 source support rows reproduced exactly.

|Comparison / predictor|Events|Tiles|Informative blocks|Concordant pairs / total|Block-equal concordance|
|---|---:|---:|---:|---:|---:|
|Raw P100|100|17|5|16/27|0.704762|
|Original V29 marine-only within-block residual|100|17|5|15/27|0.638095|
|V30c marine+terrain residual (primary)|100|17|5|10/27|0.285714|
|Winter marine+terrain residual|100|17|5|9/27|0.085714|
|Primary, both accuracy code 1|93|17|5|10/27|0.285714|
|Primary, positive counts only|96|16|4|12/26|0.380952|
|Positive-count unshifted log ratio|96|16|4|12/26|0.380952|

Primary C=2/7, exact conditional two-sided tail 0.27118055555555554 (241920 permutations). Block C: -10:4=0, -10:5=9/21, -10:6=1, -11:6=0, -11:7=0; three blocks have just one pair. LOBO C [0.107143,0.357143]. Pooled C=10/27. Same-source same-season restricted comparison: 15 groups in three blocks, 39 pairs, block-equal C=0.266667 (0, .8, 0); 35 of 39 pairs come from one block. No calibrated spatial inference or independent pair replication. SIC/SSS/SST contextual C .695238/.628571/.542857, not new confirmatory tests.

## Decision
The predeclared positive association fails. The raw positive direction reverses when using the physical residual including terrain, but the negative direction is not established by the exact conditional diagnostic. This is not causal decomposition, a direct partial biological regression coefficient, or a whole-community census. The V29/V30 positive contrasts against locally available coastal geography remain descriptive and are different estimands from conditional species composition. No three-species composition model, no temporal model, no future polynya forecast. Retain largely nonredundant physical descriptor and observed breeding geography/food-web evidence; do not promote a species-specific preference, numerical demographic ranking, or climate-driven species replacement. Next step: independent same-survey multi-species census or a direct observation-effort audit, not more outcome-tuned windows.

## Replay
Local independent reconstruction used nested plain group means, Kendall concordance and rank inversion enumeration: exactly C=2/7 and p=.27118055555555554. Repeated full calculation returned seven byte-identical outputs. Full executed Python code, input ZIPs, exact event IDs, support table, results and checks in delivered conversation archive penguin_composition_v35_replay.zip, SHA256 3f34cc8f9b6582a7e788a003f027fd04d7ce4e298b803ba3c44fd975cbe53adf. After extracting, run python results/test_composition.py . replay. Python dependencies NumPy/pandas; independent check used SciPy. Source archives V29b 15249745700, V30 terrain 15249701928, V30b/c 15249532378; exact hashes in the replay code.
