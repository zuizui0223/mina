# Recorded breeding-coast exposure: decision
Protocol e82e0cfa20403001fb945a873df69e11e4c301ca. Initial run 46266949337 failed because d.hist resolved to a pandas method; explicit column indexing fixed this without changing estimand. Successful run 46267000658, commit d6c4edd0073c3f8cdfad82f85dfe0c34b589c335. Downloaded artifact 15312268840 SHA256 d9b4f50461b36e2ab2f063f7c40bb5cf8ccfed2480e567416b6a8dad21ebb576 independently checked, ZIP CRC passes, species exposure 1296 rows, common-block 864 rows.
## Primary held-block Q95 all tiles, late SSP585
Percent recorded tiles above common all-coast historical distance threshold.
|Species|n|blocks|Historical|ACCESS-CM2|BCC-CSM2-MR|CESM2|
|---|---:|---:|---:|---:|---:|---:|
|ADPE|31|9|3.226|45.161|45.161|45.161|
|CHPE|62|7|1.613|100|100|100|
|GEPE|37|6|2.703|100|94.595|100|
CHPE and GEPE each exceed ADPE in all 12 model-scenario-period panels in every combination of held-block/held-tile, Q90/Q95/Q99, all/common-unclipped sensitivity (144 design-panel comparisons per species pair, not independent replicates). Common-unclipped late SSP585 retains only 18/13/4 recorded ADPE/CHPE/GEPE tiles: primary future rates 5.56/100/100, 5.56/100/75, 5.56/100/100; subset is highly selected, not an independent validation.
Equal occupied-block weighting late future: ADPE 55.556 each; CHPE 100 each; GEPE 100/94.167/100. Equal-block local background future exposure ADPE 55.983/54.523/57.417, CHPE 100/95.991/100, GEPE 100/94.523/100. Recorded vs local background differences at most 4.01 percentage points. No general between-species difference after common geography.
## Common-block paired change differences (first minus second; pp)
|Pair|Common blocks|Discriminating blocks|ACCESS|BCC|CESM2|
|---|---:|---:|---:|---:|---:|
|ADPE-CHPE|3|3|0|0|0|
|ADPE-GEPE|4|4|-18.75|-12.50|-18.75|
|CHPE-GEPE|5|4|-1.25|+0.75|-1.25|
ADPE-GEPE future differences 0,+6.25,0; paired change difference is largely due to historical differences (+18.75 pp). LOBO reaches zero for all three. CHPE-GEPE LOBO reaches/crosses zero. All pairs fail predeclared >=5 discriminating common blocks gate; exclusive labels only 1/3/3 blocks. Future binary outcome near saturation in common blocks; continuous distance changes show mixed signs for ADPE-CHPE and ADPE-GEPE and positive CHPE-GEPE in shared-retained comparisons, but limited support and no confirmatory ranking. Absence of a detectable difference does not establish equality.
## Interpretation
Robust descriptive geographic exposure contrast on this fixed sampled coastal frame, not a species-specific susceptibility effect or prediction of distribution, demographic change, migration, or adaptation. The local-background contrast suggests broad geographic distribution explains much of the observed difference, not a causal mediation estimate. Retain with joint novelty and present-day polynya evidence, explicitly separate time, geographic frame, and estimands. Historical threshold calibrated on same all-coast sample, native ocean pixels shared, no future polynya or changing land, no census denominator. No merge into main. Stop species-rank tuning on this frame; next independent geographic extension requires representative subantarctic coastal background and common survey denominators, or use existing results for scoped manuscript synthesis.
