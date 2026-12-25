# Native high-resolution source and completed analysis (2026-12-20)

**Current status: completed and independently reproduced.** See completed analysis section below; early entries are retained as execution history.

[Grid audit run 50601378403](https://github.com/zuizui0223/mina/actions/runs/50601378403): **success**. Its artifact checksum was verified against GitHub's SHA256 digest before archiving grid_audit.json (abf4259ec04c119f39cb53c071ad7cfec03d9b7863068e6888eebf5a3f80bc0f).

Actual model wet native cell centers, deeper than or equal to the model's 25-m layer, between 2 km and radius from Gourlay Point:
| Radius km | Native cells |
|---:|---:|
| 10 | 12 |
| 11.25 | 14 |
| 14.31 | 21 |
| 19.89 | 39 |
| 20 | 41 |
| 25 | 58 |
| 100 | 1,047 |

Median cell area within 100 km: 29.52 km² (equivalent square side 5.43 km). Native layer centers: 5–95 m, 10 m interval. Six files per experiment (three overlapping time blocks × two variables), 18 total. Actual sample profiles in each of the three experiments for both temperature and salinity were retrieved successfully, including correctly scaled salinity. These are *source feasibility* findings; common wet support for the 20-year climatologies and exact 23 excursions is measured in the paired replay.

[Paired replay run 50601200213](https://github.com/zuizui0223/mina/actions/runs/50601200213): failed during a single 120-month RCP4.5 SALT read (`NetCDF: Access failure`); all six historical files and first RCP4.5 SALT file read successfully, and BAS source verification completed. No future recovery score was produced. Revised source code reads only DJF in smaller requests, retries individual months on remote errors, and uses three separate bounded worker processes. [Retry run 50602041433](https://github.com/zuizui0223/mina/actions/runs/50602041433) then stopped because BAS GPS collection download timed out (curl 28), terminating background climate extraction. Separated climate and BAS into independent jobs; public climate subsets are preserved as artifacts even on failure, and BAS collections retry before score. [Run 50602333313](https://github.com/zuizui0223/mina/actions/runs/50602333313) started with this separation; scoring specification unchanged. Full-period exact trip recovery efficiencies are **not yet available**. Manuscript GCB-08 unchanged.

## Resume audit
Run 50602333313 failed on an **initial** RCP4.5 SALT DAP metadata connection (not a scientific or time-coverage assertion). Other future files finished, but the ordered iterator failed before saving them. The six historical subsets were preserved in artifact 17356174288. Archive SHA256 verified: d9d5ba5aafef5bcfdd55c54f38390259f2c38ce8cbacca092f07e5d5b9342e37. Each variable contains exactly 60 DJF monthly fields (12+30+18), range and dimensions independently checked; temperature -2.011 to 4.828°C; salinity 31.586 to 34.839 g/kg.
Run [50605501898](https://github.com/zuizui0223/mina/actions/runs/50605501898) successfully restored these six subsets. The revised resume worker validates month coverage, shape and units/ranges before using cached data; opens and network transfers retry separately; each future file is persisted immediately, with two concurrent workers. Scoring unchanged; no scientific outcomes inspected.

## Independent trip cost replay
[Run 50605769236](https://github.com/zuizui0223/mina/actions/runs/50605769236) succeeded. All 325 source hashes verified; exact original 23 chinstrap excursions, 19 deployment groups, three seasons, deployment-median incremental costs 172.40961490570527 and 9217.89482092285 s. Artifact 17357647963 contains only required deidentified per-trip parameters and grouping labels (no original animal tag IDs or coordinates); archive SHA256 independently matched 09f80e29d717464a90dd897ef9d92ae6d3be1e5e75d8c0409975574a029f4270. This makes scoring possible without redistributing BAS tracks or downloading them again. Climate replay remains in progress.

[Cached-input scoring run 50606121918](https://github.com/zuizui0223/mina/actions/runs/50606121918) now waits for the climate job of 50605501898 and scores the same pre-fixed method immediately when the public fields become available. It consumes the exact full-precision deidentified cost inputs verified separately, so a second BAS timeout cannot prevent scoring. No results have been read yet.

## Completed native CESM-HR 23-trip analysis (2026-12-20)
Climate job 50605501898 succeeded: all 18 source files and exactly 60 DJF monthly fields for each variable/experiment (three experiments, 20 calendar years each) verified. Public subset artifact 17357638073 archive digest independently matched 487c135719290786e595c7494f34ccf5138c0a2ada0c7af63750401861d6341e. Cached score run 50606121918 succeeded; aggregate artifact 17358086634 digest matched 2270b9d0548a6bd9b4c864e0306cbea3f07ea54cb40684bde2b4a8c3bee13b62. Full result archived in highres_results.json. Original trip-level bootstrap design and pre-fixed tolerance choices unchanged.

### Native spatial support
1047 native wet reference columns within 2–100 km; 12 and 41 within 10 and 20 km respectively. For 23 trips, native baseline columns min/median/max 4/21/421; expanded radius 4/31/656; 22/23 trips add genuinely distinct cells. At least 2, 5, or 10 wet baseline cells: 23, 19, 17 trips. Primary >=5 thus improves spatial support from 2 coarse-model trips to 19.

### Results (>=5 columns, deployment-weighted medians)
| T/S tolerance (historical anomaly calibration) | Status | Trips with nonzero loss / spatially eligible | Depth recovery % | Distance recovery % | Depth conditional pp/hour | Distance conditional pp/hour |
|---|---|---:|---:|---:|---:|---:|
| Primary local q90 (1.228°C, 0.385 g/kg) | high-only | 2/19 | 100 | 0 | 2849.68 | 0 |
| Primary local q90 | shared | 0/19 | NA | NA | NA | NA |
| Half local q90 (0.614°C, 0.192 g/kg) | high-only | 19/19 | 83.91 | 21.41 | 1875.95 | 7.37 |
| Half local q90 | shared | 15/19 | 53.82 | 2.91 | 1087.24 | 0.95 |
| Original CESM2 tolerance | high-only | 4/19 | 100 | 2.45 | 4845.83 | 1.22 |
| Original CESM2 tolerance | shared | 2/19 | 96.95 | 0 | 2788.50 | 0 |
| 1.5× local q90 | both statuses | 0/19 each | NA | NA | NA | NA |

Primary: 17/19 eligible excursions have no high-emission mismatch to recover under this model and tolerance. Two remaining high-only cases in separate seasons recover all their missing reference conditions by 25% greater dive depth, none by 25% greater radius. Insufficient conditional units for an interval; unconditional median paired difference zero. No shared losses. This is an informative absence of exposure mismatch in a tolerant matching definition, not evidence against vertical recovery.

Pre-specified narrower tolerance: high-only positive conditional difference 1862.89 pp/h (season-stratified deployment bootstrap 95% interval 1029.35–2261.68); unconditional paired difference 116.50 pp/h (66.09–152.04). All-season deletions retain a positive high-only conditional interval, including deletion of 2018 (111.22–2091.39). Deployment counts 14 depth wins, 1 tie, 1 radius win. Shared loss shows conditional difference 1084.05 pp/h (631.55–2011.43); all 12 nonzero-loss deployments favor depth. When dropping 2018, shared unconditional interval includes zero. The 2- and 10-cell support sensitivities retain positive intervals for both statuses in the half-tolerance analysis. Do not promote this sensitivity to primary after seeing the result.

### Ecological interpretation
At genuine local spatial resolution, expanding the horizontal range now opens new water columns for nearly all trips, yet additional vertical access can provide more environmental opportunity per estimated extra time under relatively restrictive matching. Under broader historical variability, most excursions already have access to analogous water; behavioral flexibility has little to recover. Thus the plausible biological distinction is the breadth of usable water-mass conditions, not a universal optimal strategy. No prey abundance, ingestion, energy, or reproductive benefit was measured. This one RCP-forced CESM-HR member is a separate sensitivity, not the SSP multimodel ensemble. GCB-08 unchanged pending integration decisions.

### Independent full raw-source replay
The paired job of [50605501898](https://github.com/zuizui0223/mina/actions/runs/50605501898) also succeeded after re-fetching and verifying the original BAS data. Artifact 17357594116 SHA256 independently matched 76d09c587307b240a5edac9384dc6abed5c7d18b47f737c2338171a508b19cd8. Parsed JSON exactly equal to the independent cached-cost score (all resolution fields, all four tolerances, three native-cell support thresholds, bootstrap summaries and leave-season results). No analysis inputs or criteria altered after scoring.
