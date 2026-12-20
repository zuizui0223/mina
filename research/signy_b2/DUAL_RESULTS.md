# Signy B2 | First exploratory outcome access, 20 December 2026

Neither clock scenario established positive or negative daily covariation. The point estimates changed sign. Both intervals include zero and +3 m per 10 m, the illustrative effect used in simulations. A meaningful positive response remains possible. The simulation detection rates were conditional on assumed noise and do not establish precision for the observed responses.

[Pre-score decision](DUAL_PLAN.md) · [Source audit](SOURCE_STATUS.md) · [Actions run](https://github.com/zuizui0223/mina/actions/runs/50589081610/job/156098772836) · [Aggregate output](report.json) · [Checksums](verification.txt)

## Results for the four observed seasons

Slopes measure change in median dive maximum in metres per 10 m increase in mixed-layer thickness, both positive downward. Comparisons use adjacent dates within a deployment and cell. The unchanged model controls for distance and solar timing changes and season intercepts, with equal total weight per deployment. The nominal 95% percentile intervals use the within-season crossed bootstrap. Both clocks were reported as planned. Absolute GPS and TDR time remains undocumented.

| Hours added jointly | Pairs | Deployments | Valid / 9,999 | Slope | 95% interval |
|---|---:|---:|---:|---:|---|
| 0 | 407 | 90 | 9,778 | −0.040 | −6.105 to +6.060 |
| +3 | 380 | 83 | 9,704 | +0.625 | −4.532 to +5.210 |

79 deployments and 285 deployment × season × cell × later-date keys were shared. Of these, 209 retained exactly the same peak membership on both days, while 76 changed. 122 keys occurred only at 0 h and 95 only at +3 h. These analyses are dependent. Matching times are hypotheses, not independent replications.

| Season omitted | 0 h | +3 h |
|---|---:|---:|
| 2011/12 | +0.009 | +0.659 |
| 2013/14 | −0.034 | +0.493 |
| 2015/16 | −0.037 | +1.255 |
| 2018/19 | −0.260 | −0.630 |

Omissions are point-estimate diagnostics only. The positive +3 h estimate reversed when 2018/19 was omitted. No seasonal causal claim follows. Keep the original B feasibility failure on record. The verified-clock workflow has not been satisfied. This analysis does not test prey capture or future compensation.

## Suggested supplementary text

In an exploratory analysis of Signy chinstrap penguins, we compared consecutive-day changes in median maximum dive depth and reanalysed mixed-layer thickness within deployments and grid cells. The archived time zone was undocumented, so we analysed the supplied times as UTC and repeated the analysis after adding three hours to both instruments. Estimated changes in dive depth per 10 m of mixed-layer deepening were −0.04 m (95% bootstrap interval −6.10 to 6.06 m, 407 pairs) and 0.62 m (−4.53 to 5.21 m, 380 pairs), respectively. Neither analysis resolved the direction of covariation.

## Reproducibility

The [workflow](../../.github/workflows/signy-b2-dual.yml) at 2fbc7e0a7454fcadf75ccc1a528c1081ae392dd5 verified both marine manifests, reproduced pair keys and calibration counts, and independently checked the fitted slopes by weighted residualization. The downloaded [artifact](https://github.com/zuizui0223/mina/actions/runs/50589081610/artifacts/17351565035) matched SHA-256 309b3131841de1c09ff2c92df3d5f2efa4bd1843c0080094356205f2bdb7ca35. Both log and artifact reports agreed. No manuscript edits or external correspondence.
