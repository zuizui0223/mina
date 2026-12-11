# Executed local marginal / rank arrangement diagnostic — 2026-12-11

Protocol frozen before new outcomes: bdd84b9c0da13152658f10783ff66aad6f8743ae. All 27 models, 16 institutions, 1,346 tiles and four fixed tolerance conditions completed. Reused original common 33,711 marine centres and original query/target domains; no new extraction. 145,368 tile-model-method rows, 864 model-group-weighting rows, 2,160 seed-model summaries. 728,136 archived numerical comparisons passed, maximum error 3.3306690738754696e-16. Synthetic explicit-array tests verified ordinal interval implementation. Annual real U/C/L reproduced at tile grain; absolute real L at tile grain and U/C/L at archived model/group/weighting grain. Absolute prior tile table did not store U/C; the replay check was adapted to the actually archived summary grain, not the outcomes or thresholds.

## Main result
Late SSP245→SSP585, annual SD1, equal tiles/models, all coast. C denotes all scalar match sets nonempty but their triple intersection empty. L denotes any joint loss and U some scalar loss. All below are weighted means.
| Local marginal values / rank arrangement | C (%) |
|---|---:|
| Moderate / moderate (LL) | 6.69985 |
| High / moderate (HL) | 14.57958 |
| Moderate / high (LH) | 8.48769 |
| High / high (HH) | 16.19421 |

Symmetric two-order accounting of delta C: +7.79312 pp marginal term (25/27 positive), +1.70123 pp rank-arrangement term (18/27 positive, 9 negative, range −9.10523 to +17.51677 pp). Interaction −0.17321 pp. Both terms sum to actual +9.49435 pp. Rank term identical for L and C because U depends only on marginal availability. Total joint loss delta +19.94519 pp: marginal +18.24396 pp, rank +1.70123 pp. The statistical accounting does not establish a causal physical mechanism, transport, changed correlation coefficients, or necessity of individual variables for organisms.

| Cohort | C increment pp | marginal pp | rank pp |
|---|---:|---:|---:|
| all coast tile equal |9.494|7.793|1.701|
| all coast block equal |10.000|6.640|3.360|
| all coast institution equal |12.386|10.011|2.375|
| East coast 30–150 E |10.908|6.965|3.944|
| 108 recorded Pygoscelis tiles |8.713|8.589|0.125|
| 32 modern snow petrel tiles |8.548|4.686|3.862|

Regional differences are descriptive, not species effects. Rank positive in 24/27 East, 15/27 Pygoscelis, 22/27 snow petrel. All coast marginal mean exceeds rank mean under every fixed tolerance condition: absolute1 +4.347/+2.396 pp; annual .5 +6.447/+1.638; annual1 +7.793/+1.701; annual2 +2.359/+0.745. Absolute sizes not invariant. At annual SD1, marginal absolute term exceeds rank absolute term in 23/27 models. Average SIC tie fractions 37.19% moderate, 46.72% high; four fixed random priority assignments give global rank term 1.7007–1.7018 pp, deterministic native ordering 1.7248 pp, largest per-model spread across all five 0.6169 pp. These tie treatments do not exhaust possible ordinal couplings. Hybrid fields are local and not physically consistent GCM realizations.

## Exact pair intersection accounting
At annual SD1 all coast C partitions into at least one pair with no common cell, and all pairs intersecting but no common triple. First class 6.5384→15.9310%, +9.3926 pp (23/27 models positive); second 0.1614→0.2632%, +0.1017 pp. Thus almost all net C increment is already associated with an empty pair intersection. Nonexclusive flags within C:
| Pair | SSP245 % | SSP585 % | delta pp | positive models |
|---|---:|---:|---:|---:|
| SIC–SST |0.5320|1.1170|0.5851|19|
| SIC–SSS |3.0787|8.0992|5.0204|22|
| SST–SSS |5.1538|13.3596|8.2058|24|

The flags overlap and must not be added or called unique driver contributions. SST–SSS is the largest pair-empty flag increase at each of the four fixed tolerance conditions. These are finite-domain match-set diagnostics, not tests of altered physical covariance or climate velocity. No new biological-response claim; prior tracked-use results unaffected.

## Disposition
Preserve v0.3 and its central contrast. Add this as a bounded explanatory diagnostic: most extra noncoincidence is associated with marginal climate distribution changes in the symmetric rank-recombination accounting; rank arrangement matters regionally and has heterogeneous sign across models. Most of the incremental joint-only loss already manifests as pairwise incompatibility, particularly temperature–salinity. Do not claim a specifically three-way mechanism, a new generic copula method, or physiological necessity. Existing source rights, public reproducibility, AADC access, publication overlap and author approval remain open. No merge or submission.

## Local reproducibility bundle
`mina_noncoincidence_20261211.zip` SHA256 afbe29711c093b7c730928bb6c1c07a8caab7dfecb42d1aac09b33f9ab37ca8b (ZIP integrity verified; supplied in conversation). Full script, 27 compressed tile-level result files, seed/model/summary tables, QA, log and manifest. Script SHA256 1a37b44a31ee02ee75d30328b9ccc7efe622472060ddefcb3b534af7dc6734de; model.csv f5bb2d64adbc541ad338656e9c5f862115384277f4a2ea76514167be3fdb73c5; summary.csv 268ed2287facc4dd01bfff22bf8aa75e29e87943b72a61d5892207cd734e2cda; qa.json 431815a4a745365d5fa18b62dc072ad77f6776b71abc4f1b00ee473c02d74723. Full numeric and code outputs remain in the local companion, not uploaded in this commit.