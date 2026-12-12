# Executed axis-calibration and editorial decision — 2026-12-09
Frozen design 6f2841ab6d70a517a59be403b9be61a07483956d before new scalar and calibration outcomes; earlier SIC/joint results known. 27 models/16 institutions/1346 coastal anchors/33711 common marine centres/55 blocks. Exact archived support, DJF, 2–100km historical reference, 2–1000km future target. 1,453,680 original/decadal/Q calibration tile-condition rows and 1,090,260 annual-calibration rows. Original SIC replay max error 1.11e-16. All scalar losses <= joint. No new future GCM simulation. Annual historical source run 48306630819: 27/27 successful; 20 years of same-calendar-month values extracted using original native geometry and source-store pins, archived climatology replay max error 0.0 across models. Actual annual pooled SD and detrended variance computed on unchanged tile/centre/month weights. No model-specific threshold selection based on future results.
## Late SSP585, tile/model-equal fractions (%)
| Threshold | SIC | SST | SSS | Joint | Joint-only |
|---|---:|---:|---:|---:|---:|
| Absolute 0.5 |10.98|23.47|9.29|79.47|47.66|
| Absolute 1 |7.74|20.21|6.92|64.59|38.07|
| Absolute 2 |4.65|16.26|3.97|46.80|26.92|
| Decadal RMS 1 |9.11|17.14|4.72|54.44|31.23|
| Historical scalar Q95 |24.92|35.80|13.85|NA|NA|
| Annual SD 0.5 |8.91|16.98|4.41|52.45|29.85|
| Annual SD 1 |5.69|11.66|1.30|30.44|16.19|
| Annual SD 2 |2.65|4.94|0.30|10.63|4.36|
| Detrended annual SD 1 |5.74|11.83|1.33|30.76|16.36|
Q95 achieved ~4.9% historical scalar loss for each axis, no joint threshold estimated. Historical split calibration is in-sample, 10-year vs 10-year not independent equal-duration control. Absolute SST>SIC 23/27, SSS>SIC 12/27; decadal RMS1 20/27 and 7/27; Q95 26/27 and 5/27; annual SD1 19/27 and 7/27. Prespecified SIC-lowest editorial robustness gate FAILED. Median annual SD thresholds 15.78 SIC pp/.901 C/.397 practical salinity. Not physiological thresholds. Annual SD1 moderate/high joint loss 10.50/30.44%, joint-only 6.70/16.19%; historical split joint loss 0.74%, joint-only 0.60%.
Joint-only partition (post-primary, frozen before scoring): historical query for which EACH scalar has a future match somewhere in the same domain/month, but no centre matches all jointly. Exactly joint loss minus union of scalar failures. Nonnegative by construction; magnitude is empirical, not proof of a new covariance mechanism. High annual SD1 positive all 27, range 2.74–76.73%, institution-equal 19.62%. Absolute .5/1/2 and annual .5/1/2 high all positive, but magnitude threshold-sensitive. Annual SD1 original 108 Pygoscelis tiles joint/joint-only 19.43/13.10%, modern snow petrel 32 tiles 41.75/18.81%, East 46.10/20.97%.
## Observed marine-use extension
Post-coast design, same restricted NPDC petrel sample 78 birds/79 bird-seasons/15438 HMM foraging-like positions, single colony. Original absolute metrics replay 1.11e-16; annual coastal scale replay exact, no new animal-specific fit. Same-month/ring matched marine availability. 
| Threshold | SIC used | SST used | SSS used | Joint used | Joint-only used | Joint-only available |
|---|---:|---:|---:|---:|---:|---:|
| Absolute 1 |21.22|55.40|7.68|86.70|23.18|21.39|
| Decadal RMS 1 |23.99|48.84|3.43|77.88|22.44|21.65|
| Annual SD 1 |14.48|35.81|0.73|49.83|11.16|12.55|
| Detrended annual SD 1 |14.61|35.86|0.73|50.08|11.33|12.76|
| Historical Q95 |45.28|69.40|11.42|NA|NA|NA|
Annual SD1 joint-only positive 20/27, seven ties; no excess at used locations vs matched waters. Not new biological validation, same source and model ensemble; other tracked cohorts not recalibrated this turn. No prey capture or fitness inference.
## Editorial decision
Retire SIC-lowest claim; quantitative significance of multivariate noncoincidence, not sea-ice ranking or calibrated risk, should be tested as the physical/use-focused main framing. Prior 64.6% estimate strongly depends on absolute tolerance; report true annual SD prominently and historical split caveat. Retain v0.7 conditional distance as support and previous allocation analyses as optional supplement or nonoverlapping separate lineage. Do not assert unique predator effect, covariance-change mechanism, physiological loss, or independent biological response. Existing v0.1/v0.2/PR229/230 preserved; no complete new manuscript, merge, or submission. AADC effort-coded source and rights remain open.
## Reproduction
Local bundle axis_calibration_20261209.zip SHA256 d0f130d1300f12d42b6f6d1a7dc30bd734821e7a7d9cbe201136a19345b2d06f (85 members, integrity verified). Contains full derived per-model/tile tables, calibration scales, source SHA manifest, QA and scripts. annual_summary.csv SHA256 001b42b9c2b796290a81e880fd6d64ba97cd51e74c8de4d3f7beb89f1fd651d2; track_summary.csv 2ace43dc96d7141e7005578d2d822910550bce42d072c699c666e149e814ccba. Executed scripts analyze.py cb42f56bd1c38e8a58957305a1a09afdd2cc8a836bc8f077c7365f8e9b2e7654, annual_score.py d1aa3ff2cad0ef2370434ca943f62018d9972a51af5a83694449e811091f2268, joint_only.py 0a64cd0b95662d436804a9e1902944c121f1f5575bbbc47a0cd2a268273b4ec9, track_score.py d92083a85f44bdcfad73656cf6aabbc1a66719fab040d700250f97af8c1196f6. Full local numerical/code bundle delivered in conversation, not committed in this update. No raw track data or source archives redistributed.