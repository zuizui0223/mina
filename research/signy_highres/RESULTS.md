# Native high-resolution source audit (2026-12-20)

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
