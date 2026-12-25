# Warming-level trajectories and WOA23 historical validation — action run 51744476877

## Result coverage and provenance

[Source run](https://github.com/zuizui0223/mina/actions/runs/51744476877); aggregate artifact 17834336290 (SHA256 cce7a5b3c9644c332db1184949c4bcda8327b2ded5df4623b6cbf7f7ce6f9d6d), catalog artifact 17832221701 (SHA256 83b76dc6508d76d6fc3ef7ebe0a0d5187b9aacd43fc6ef08bc7a7af41c39e7af). 37/39 model-scenario combinations scored, all 13 SSP245 and SSP585, 11 SSP126. 38 tiles per scored model-period; 38,152 scored and 1,710 warming-not-reached tile-method rows. Historical WOA23 comparisons available for all 13. Missing low-emissions cases are failed input reads, not ecological outcomes. Do not treat non-attainment of a warming level as a zero outcome.

## Primary descriptive warming trajectory

SD1 tolerance, 38 tiles, 100-km search radius, historical near-30-m native-depth reference (1995–2014); model equal weight, same 10 SSP585 models scoring all four nominal warming levels. Rates are fractions of original historical conditions (not prey or occupancy); conditional recovered = (baseline loss − residual at 100 m)/baseline loss, ratio of ensemble means.

| Nominal level | Actual mean GMST warming (°C) | Baseline loss (%) | Residual at 50 m (%) | Residual at 100 m (%) | Absolute recovery at 100 m (pp) | Conditional recovery (%) | Models with baseline loss |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | 1.729 | 0.22 | 0.00 | 0.00 | 0.22 | 100 | 1/10 |
| 2 | 2.057 | 0.33 | 0.00 | 0.00 | 0.33 | 100 | 1/10 |
| 3 | 3.020 | 34.96 | 8.52 | 6.29 | 28.67 | 82.02 | 8/10 |
| 4 | 4.036 | 56.14 | 24.77 | 16.40 | 39.75 | 70.80 | 10/10 |

First available window 2015–2034 produces overshoot at nominal 1.5°C (actual model range 1.514–2.292°C); do not present as exact 1.5°C or estimate a sharp threshold. Actual 3°C and 4°C ranges 3.001–3.048 and 4.008–4.067°C. From 3 to 4°C, absolute recovered opportunities increase but conditional recovery falls, and residual at 100m increases by 10.11 pp. Three and four models respectively have nonzero residual at those levels. The leave-one-model-out 4°C-minus-1.5°C residual increase is 9.63–18.22 pp; equal institution weight (7 institutions) residuals 0, 0, 6.17 and 13.78%. This is warming-path-specific modelled historical T/S availability, not an experimentally identified tipping point or future prey distribution.

## Low emissions and calendar trajectory

Same 11 models with all three SSPs, SD1, 2081–2100.

| SSP | GMST warming (°C) | Baseline loss (%) | Residual at 100m (%) | Recovery (pp) | Conditional recovery (%) |
|---|---:|---:|---:|---:|---:|
| SSP126 | 2.104 | 25.86 | 7.97 | 17.89 | 69.18 |
| SSP245 | 3.155 | 41.83 | 9.65 | 32.18 | 76.93 |
| SSP585 | 5.185 | 66.46 | 22.70 | 43.76 | 65.85 |

Residual at 100 m in consecutive 20-year windows 2021–40, 2041–60, 2061–80, 2081–2100 (%): SSP126 3.10, 4.19, 3.86, 7.97; SSP245 1.46, 5.23, 5.71, 9.65; SSP585 2.67, 4.79, 13.66, 22.70. For all 13 common medium/high models at late century, 100m residuals are 14.20% and 29.53%; not interchangeable with the 11-model comparison or earlier deployment-specific manuscript figures.

## WOA23 observational match

Historical DJF climatology 1995–2014, positive observed sample counts in both 1995–2004 and 2005–2014 WOA23 bins, potential temperature conversion, WOA interpolated to native model depths. 1-degree WOA; multiple model cells can share reference cells. The 4,747 native cell-depth comparisons (244 model-depth aggregates) are not independent validation samples. Pooled RMSE = sqrt(sum(n*RMSE_depth^2)/sum(n)).

| Model | Temperature RMSE °C | Salinity RMSE (practical salinity scale) |
|---|---:|---:|
| BCC-CSM2-MR | 0.677 | 0.139 |
| CESM2 | 0.889 | 0.709 |
| CESM2-WACCM | 1.167 | 0.741 |
| CIESM | 1.700 | 0.394 |
| CMCC-CM2-SR5 | 1.103 | 0.675 |
| CanESM5 | 1.295 | 0.367 |
| CanESM5-CanOE | 1.187 | 0.325 |
| EC-Earth3 | 1.673 | 0.249 |
| EC-Earth3-Veg-LR | 1.880 | 0.240 |
| FGOALS-g3 | 0.926 | 0.833 |
| HadGEM3-GC31-LL | 0.684 | 0.362 |
| MPI-ESM1-2-LR | 1.038 | 0.430 |
| MRI-ESM2-0 | 0.416 | 0.171 |

Exploratory post-result sensitivity (not preregistered exclusion): rank summed T and S RMSE across all 13, select best five from common 10, break ties by T: MRI-ESM2-0, HadGEM3-GC31-LL, CanESM5-CanOE, CESM2, EC-Earth3. Baseline loss 30.47% at 3°C and 61.18% at 4°C; 100-m residual 0.04% and 12.12%. Direction preserved, magnitudes uncertain. Historical climatology fit is not demonstrated predictive skill or fine-scale validation; coverage differs among models and no bias correction was applied.

## Geometry-dependent contrast (do not suppress)

In this regional fixed near-30m baseline-cap, 100-km radius experiment (not the observed deployment-specific 25% extension or time cost calculation), late-century 11-model absolute recovery in pp for 25% deeper cap vs 25% wider radius: SSP126 1.37 vs 4.11, SSP245 1.75 vs 4.40, SSP585 2.80 vs 3.86. At nominal 3°C common 10, 2.24 vs 4.06; at 4°C, 2.91 vs 1.74. Thus the direction of equal-percentage opportunity gain is not invariant to base geometry; do not claim universal vertical dominance. The empirical extra travel-time contrast is distinct. Keep the biologically interesting comparison of accessible opportunity and time costs conditional on actual foraging scales.

## Remaining source failures

- CanESM5 SSP126 artifact 17833696583 (SHA256 98ba5929a0eca324f735f5dffa8283e6956e3d2d335f5cb43e51bb5863d8d02d): stored ocean time chunk shape inconsistent with consolidated metadata (3432 vs 1032).
- CESM2-WACCM SSP126 artifact 17833867098 (SHA256 5782a65eeda7bdb19417788d86386dc1faf630a5f15df97d696648e96c1b1c99): nonstandard TAS latitude-bounds dimensions.

Retry only these two with source identity and chronology preserved; no interpolation or substituting other SSPs. Preserve the 11-model common comparison as an auditable result. No manuscript alteration in this review.
