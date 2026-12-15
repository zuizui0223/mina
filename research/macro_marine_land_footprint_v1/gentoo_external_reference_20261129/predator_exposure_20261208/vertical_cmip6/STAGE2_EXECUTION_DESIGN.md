# Stage 2 coordinate gate — completed 13 Dec 2026
Run 49011600732; all eight jobs completed and reports retrieved. "Job success" only means the metadata audit ran; five reports METADATA_PASS and three METADATA_HOLD. No climate values read by this gate.
| Model | Exact decoded GB | Gate | Artifact ID |
|---|---:|---|---:|
| CanESM5 |18.668232|PASS|16632382580|
| CanESM5-CanOE |18.668232|PASS|16632324836|
| CMCC-CM2-SR5 |30.6118784|PASS|16632014794|
| CESM2-WACCM |31.997952|PASS|16632533748|
| HadGEM3-GC31-LL |32.4324|PASS|16632870543|
| CNRM-ESM2-1 |40.2936408|HOLD budget|16632706391|
| GFDL-ESM4 |46.44864|HOLD budget|16632284771|
| ACCESS-CM2 |incomplete|HOLD time|16632428942|
ACCESS pinned SSP585 thetao begins January 2181 and so begins January 2171, both end 2300; each lacks all 60 wanted month/year keys in 2081–2100. Historical and SSP245 cover requested periods. Do not shift or impute timestamps; exact source and member unchanged. Four lower-bound budget holds from STAGE2_GATE remain.
## Calibration
Reconstructed pooled historical within-centre/month sample variances from the hash-pinned annual variance archives on 33,711 original common centres and the original 1,346 eligible tiles (1362 candidates, >=80% support and >=5/20 centre gates at 100/1000 km); equal tile, equal historical centre, equal month. Conservative spherical index prefilter followed by exact WGS84 distances; reference geometry from FGOALS original surface artifact 15691847824, frame 15169338322. Every annual archive's zip hash and internal SHA256SUMS passed; FGOALS prior T/S scale replay max absolute difference 3.4e-15. One initial transcription error of HadGEM annual artifact hash was corrected to the independently archived digest before rerun, no threshold change. All 5 T/S scales in stage2_scales.csv, fixed before new deep values. Local calibration code and support table preserved separately.
## Frozen execution extension
All five coordinate-pass models, no outcome selection. Reuse extract_stage1.py and score_stage1.py with exact surface pins and same 36GB/1GB bounds, common levels, periods, regional 38 tiles, four blocks and all prior support rules. Also run score_depth_reference_stage2.py for all native depths <=50m; primary nearest 30m, identical historical shallow and historical depth query supports, four tolerances, nested and fixed searches. Exact Chebyshev trees, independent Boolean check on representative tiles and shallow replay against original stage1 scorer. Record failed geometry, data, and support gates, do not substitute models. Job wall-clock allowance 55 minutes for two scoring passes; decoded resource cap unchanged. Aggregate only successful verified outputs on common tile intersections, equal models and institutions, leave-MRI-out and all leave-one-model summaries. No general biological refuge inference; retain v0.5 until results. No merge or submission.
