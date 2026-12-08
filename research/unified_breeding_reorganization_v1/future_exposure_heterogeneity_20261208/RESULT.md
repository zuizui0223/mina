# Future exposure dispersion — executed 2026-12-08

Design frozen in adac2ab89a6437ebc9c07a3dc361cab63258aab8; offshore extension frozen in cadc2c6064fa281651ba4972005c7e9b63cb86f3 after support inspection but before allocation-weighted analogue results. Local Python execution on hash-verified archived sources. No new demographic or climate extraction. Not an independent biological replication.

## Primary Aug–Nov 3-GCM result
Reconstructed 24 unique sites in the four nested original historical rosters and all eight all/marine50 panels. 595 original climate sites, 21,420 model changes, 5,355 grid support records and 2,456 census rows. All 160 archived V8 mean quantities matched, maximum error 4.895135824467545e-10; 8,208 weighted moment identity checks. 864 model-level rows, 288 summaries. Main four roster x 3 models x 4 future conditions:
| Field | SIC reductions | SOS reductions | TAS reductions |
|---|---:|---:|---:|
| Change | 45/48 | 44/48 | 38/48 |
| Future level | 47/48 | 40/48 | 48/48 |
| Baseline level (repeated across scenario-periods) | 44/48 | 40/48 | 48/48 |
All 16 model-mean SIC anomaly SD contrasts negative; only 5/16 survive every estimable region omission in all 3 models. 16/16 SOS contrasts negative, 10/16 robust; TAS 15/16 negative, 2/16 robust. Marine50 SIC anomaly reductions 47/48, level 48/48; not independent rosters.

SSP585 2081–2100, mean of model-specific SD (SIC pp):
| Roster | Earlier anomaly SD | Recent anomaly SD | Earlier future-level SD | Recent future-level SD |
|---|---:|---:|---:|---:|
| long_parent23 |7.28685|5.27801|21.2502|12.1284|
| long_complete17 |8.90902|5.57188|29.4406|18.4239|
| short_parent15 |4.31330|3.85512|10.5111|9.3043|
| short_complete9 |6.46946|5.67671|18.8309|17.6518|

## Separate DJF 27-GCM analogue endpoint
Frame original geometry reprojected from atlas coordinates: 24/24 identical 10km tiles. 27 models/16 institutions, all source archive member hashes verified. 24 support conditions tested; 5 passed: 17 and 9 all, 13 and 4 marine50 at 100 km cutoff, 4 marine50 at 75 km. None at 50 km. Both parents missing BRDM, BRDN, BRDS, CRZE, CRZW, ROYD at 100 km. No imputed sites or changed rosters. 4,050 model rows/150 summaries, including historical split and 0.5/1/2 multipliers. Standard tolerance, 100km mapping, none300 endpoint, model-equal:
| Roster | Scenario | Period | Mean early | Mean recent | SD early | SD recent | Models SD down |
|---|---|---|---:|---:|---:|---:|---:|
| 17 |245|mid|47.7267|47.9171|20.3734|18.2372|23|
| 17 |245|late|70.6638|70.8377|16.4808|15.0750|16|
| 17 |585|mid|57.4579|58.2928|20.2162|17.8051|23|
| 17 |585|late|90.2362|91.2245|9.3656|7.7988|16|
| 9 |245|mid|59.4966|59.3296|14.6271|14.3028|20|
| 9 |245|late|80.2783|80.3238|11.5048|11.4296|12|
| 9 |585|mid|68.0876|67.8832|15.2071|14.9363|18|
| 9 |585|late|92.9096|92.7764|7.6842|7.6263|12|

Ties use ±1e-9 pp tolerance for offshore. All eight model-mean SD contrasts negative; none robust to every region omission. For long17 high late the mean none300 rises 0.9883 pp (institution-equal +0.8555 pp, 13 positive/8 negative/6 ties). Short9 high late mean -0.1332 pp (institution-equal -0.1320 pp). These are not evidence of general worsening due to allocation. The endpoint is the fraction of a tile's historical marine reference climate vectors without strict analogue within 300 km, not the fraction of animals, colonies, or prey lost. High values near saturation can constrain SD. Different seasonal windows/physical endpoints and incompletely supported rosters preclude pooling with 3-GCM results.

## Interpretation
Observed historical reallocation makes fixed projected environmental states and anomalies more similar among nest-count-weighted locations, especially on long panels. It does not necessarily reduce mean anomaly magnitude or climate-analogue loss. Concentration of exposure may weaken spatial diversification as a hypothesis, but common demographic covariance, realized niches, adaptation, resilience and actual future redistribution have not been estimated. No calibrated risk metric or future population prediction. Nested cohorts, repeated baseline fields, shared model ancestry/grid, coarse spatial support and leave-region-out instability all limit inference. Keep main and prior manuscripts unchanged.

## Reproduction
Download exact actions artifacts 13669533413 (census), 14214704362 (3-GCM), 15169338322 (frame), 15683382670 (27-GCM). Use original V8 ANTARCTIC_V8_FIGURE_EXTRACT.csv (git blob 5c6c7c566571fdc324717000d1cb234198aba4e9). Run:
    python analyze.py census.zip cmip6.zip ../ANTARCTIC_V8_FIGURE_EXTRACT.csv output
    python offshore.py census.zip frame.zip offshore27.zip output/support.csv output

Local output SHA256 (full tables delivered separately, not committed here):
- model_results.csv 8972c0583074e4a3364bf896b2ef0a25342cba4d68d0f4accafc52aad609fc33
- summary.csv 02f9bade2ac012e60fe375072afbdb89411b1207c48f2b8de94c2af27c690151
- offshore_model_results.csv d3715d38ed363372eec32dd4f4cc7c4ca64331b0c52bbcd9ae6289604f3c8b49
- offshore_summary.csv a5ac7a32ee06ffe0625cf183b1bbce93cd3563e78537586a6fbab795feede9a8
- support.csv 1243aab38fd4b9851c30e4afcd1ca5f943deb26ad4bfdde1149780be5283cf18
- offshore_support.csv 56839728816ac46f134f830e25e3eaa6ef513bf894f3bb2473eddae62911acfd
- qa.json 6ac97e95352edf89a76f46f042be5b6a0318e34bfd6696ea97a1e34799ad76a1

Next scientific gate: distinguish geographical common exposure from synchronized observed environmental anomalies on the actual historical roster before making portfolio/resilience claims. Do not multiply local foraging or reproductive coefficients by these physical results.
