# GCB mock review — 2026-12-01

This is a simulated reviewer assessment of GCB v0.2 at 7bcbb90bc6d37457c2c0a656182e6b38a13bdd5c, not an external journal decision. Conditional GCB first-shot after technical/author gates, substantial editorial rejection risk; DDI v0.10 protected fallback. No more CMIP6 models or unfocused outcome search.

## Editor: biological insight
GCB scope https://onlinelibrary.wiley.com/page/journal/13652486/homepage/forauthors.html requires new understanding of the biological/global-change interface. The strongest evidence is physical exposure. Youngflesh et al. 2026 (10.1016/j.cub.2026.06.028) already connected diet, ice and population change using the optical observations. Krumhardt et al. 2026 (10.1038/s41558-026-02561-9) modeled Antarctic ecosystem climate emergence through penguins. Landrum et al. 2026 (10.5194/tc-20-1815-2026, March 30) examined polynya detection sensitivity to resolution, thresholds, time aggregation and products. No claim of novelty of polynyas or emergence methodology. Actual contribution: fixed coastal inventory, bounded historical proxy association, robust continental scenario contrast and weak local timing agreement. No numerical acceptance probability.

## Reviewer 1: biology — unresolved
Optical slope -0.833 per 10 pp P100 corresponds to -0.132 per identifying residual SD; 60.18% identifying predictor variation in one region. Proxy calibration, reused observations, small support, post-exposure adjustments and non-independent records prevent causal inference or claims of independent dietary validation. Matched breeding geography differences small; common-region species comparisons failed. No independent reproductive panel or predictive gain. Effect scale belongs in abstract. No new biological effect or future polynya projection; CEMP request unsent. This limitation cannot be repaired editorially.

## Reviewer 2: environmental representation — executed diagnostic
Frozen all-seven-subset test: run 46604370272 success; artifact 15465346698 SHA256 2f8c1aaa0d802234d69871a5259a698d52ae5238b222e54f8b5c074db804fb63 (upload receipt). All 108 full-axis counts and fractions reconcile. Same 1362 queries, 1401 reference, each subset separately calibrated Q95, held-block; Q90/Q99 and held-tile sensitivities. 
| Classification | Historical % | Late SSP585 median % | Model range % |
|---|---:|---:|---|
| Joint not SIC |4.4787|27.2394|11.6006–52.9369|
| Joint not SSS |4.4053|40.3084|16.0793–59.3979|
| Joint not SST |4.5521|26.0646|7.0485–42.4376|
| Joint not any scalar |3.3774|9.6182|1.9824–17.6946|
| Joint not any pair |0.3671|0.3671|0–1.8355|
| Any scalar not joint |12.4082|5.6535|0.9545–12.7753|
Historical joint rate 5.1395%; scalar union 14.1703%; pair union 12.4816%. Union comparison is not matched aggregate false-positive-rate test. Paired >=80% joint-not-SIC agreement 6.021% (82/1362); joint-not-any-scalar and joint-not-any-pair both zero. Across six designs paired joint-not-SIC 2.717–9.104%, joint-not-any-scalar 0–.220%, joint-not-any-pair always zero. Primary on 399 paired-unclipped tiles joint-not-SIC 14.286%, stricter categories zero. Difference of separate consensus flags (35.389%, 25.330%, .294%) is not paired agreement. Joint flag is not ground truth; no necessity of exactly three axes, no biological superiority. Post-primary diagnostic, not independent confirmation.

## Reviewer 3: climate and scale — substantially addressed, limitations remain
27/27 late model differences positive; nested49 net +15.083 pp. Historical decade-change agreement weak. Model genealogy, coarse native grids and clipping limit local physical inference; Roach et al. 2020 (10.1029/2019GL086729) contextualizes known Antarctic sea-ice biases. 1401 reference /1362 query tiles, 108 recorded retained; not independent ocean realizations. Unclipped recorded support only 14 Adélie. No site-specific lead time, guaranteed avoided exposure, future habitat suitability or ecological risk ranking. No new threshold tuning or skill weighting.

## Reviewer 4: submission blockers
Current QA numerical/structural figures only, not human visual review. Formal 441-store experiment citations, approved lawful data/code access, source rights, full archive replay and authorship/AI disclosure/reviewer conflicts still open. Prior anonymous repack secondary held-tile rank discrepancies 16/864 summary and 16/21228 block rows (BCC SSP245 mid-century); no primary/sign change. Targeted original-environment replay launched; does not by itself validate anonymous repack. No automatic merge, correspondence, release or submission. 

## Strict legacy replay follow-up
Run 46604635601 success in Python 3.12.16 / NumPy 2.5.5 / pandas 3.1.1 / SciPy 1.18.1 with the six exact original pinned inputs. All six legacy polynya/future overlap CSVs match archived values using unchanged rtol 1e-9 and atol 1e-10: summary 864, blocks 21228, quartiles 96, local_quartiles 1632, species 72, tiles 33624 rows. Artifact 15465890215 SHA256 cc86148c1b83bcfc46fe36fd50d8fb96a78831796b684f17de6643100b149376. This verifies original-source replay and suggests a runtime/representation difference in the prior anonymous repack; it does not isolate the cause or establish that the repack itself passes. Full current replay and redistribution still held.
