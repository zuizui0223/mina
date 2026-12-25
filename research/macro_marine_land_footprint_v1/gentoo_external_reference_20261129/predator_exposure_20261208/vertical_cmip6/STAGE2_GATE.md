# Stage 2 metadata gate (13 Dec 2026; no new deep climate values read)
Archive: inventory artifact 16609895633 (SHA256 7cde44d958bf402e0abd06b23e6a7b817d717330e145a83020536fbd0084a3d1). Retain all 12 unscored fixed-depth candidates, including failed ACCESS. Same exact-member/gn stores, 36 GB total decoded cap and 1 GB per chunk. Metadata-only lower bound computed by minimum over all phases of the 20-year calendar-month index pattern (January, February, December), each time chunk spanning complete horizontal and depth dimensions. Budget is decoded bytes, not compressed transfer or RAM. Before any climate field extraction require the exact calendar/depth gate; no missing-month substitution or alternate member. Lower-bound exclusions remain in denominator and may only be reconsidered by separately justified resource protocol.
| Model | Lower-bound GB | Max chunk GB | Action |
|---|---:|---:|---|
| ACCESS-CM2 |17.236800|0.129600|diagnose prior time coverage assertion, do not retry scoring blindly|
| CanESM5 |18.215669|0.131998|exact gate|
| CanESM5-CanOE |18.215669|0.131998|exact gate|
| CMCC-CM2-SR5 |18.646186|0.169126|exact gate|
| HadGEM3-GC31-LL |23.950080|0.178200|exact gate|
| CESM2-WACCM |27.367834|0.353894|exact gate|
| GFDL-ESM4 |35.417088|0.696730|exact gate|
| CNRM-ESM2-1 |35.568238|0.383141|exact gate|
| CNRM-CM6-1 |37.803226|0.383141|budget HOLD|
| IPSL-CM6A-LR |38.579064|0.432662|budget HOLD|
| UKESM1-0-LL |48.826800|0.427680|budget HOLD|
| GFDL-CM4 |82.736640|0.435456|budget HOLD|
Stage 2 gate workflow reads only time/depth coordinate arrays and exact store metadata for eight non-budget-excluded candidates. For each of six stores log calendar, first/last timestamps, missing/duplicate/reordered wanted year-month keys, exact decoded chunk estimate, depth units and common level eligibility. Do not impute or shift dates. No climate values or scores in gate. Exact original surface archive pins are in .github/workflows/gcb-annual-marine-variance.yml; annual-variance archive pins in ../axis_calibration/annual_artifacts.csv. The eight corresponding annual archives have been retrieved, but model-specific scales are not yet reconstructed on the original 1346-tile weighting. Keep full scoring held until exact scale replay and calendar/geometry/budget support pass. Three non-fixed-depth models and four incomplete-member models remain excluded under original protocol. Preserve all previous analysis and manuscript versions.
