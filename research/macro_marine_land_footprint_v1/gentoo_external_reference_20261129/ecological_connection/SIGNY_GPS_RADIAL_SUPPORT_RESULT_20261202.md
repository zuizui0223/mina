# Signy GPS radial-support pilot — executed 2026-12-02
Independent exploratory diagnostic on analysis/ddi-ecological-connection-20261202. Do not replace FROZEN_TRACKING_BRIDGE_PILOT.md (separate stricter anchored same-month sea-ice analysis) or edit submission manuscript.
## Sources and replay
BAS UK PDC OGL v3 GPS datasets: ADPE 10.5285/55b4d36f-c5e1-4d64-bb14-0b832dcd4b88; CHPE 10.5285/8f8ccba5-01af-4b00-8a3b-c3c85b24bf92; GEPE 10.5285/9cb04ca6-f88f-4368-b715-45ff73ff81eb. Pinned acquisition run 46841386935 artifact 15584601503 (three exact archive SHA256 values verified in workflow). Protocol/script first committed 4e7d73faf52f4956f51cfa34273e0c169ad05b6f. First run 46841760167 failed on ambiguous duplicate track identifier SIC005; repair ddbb2dfe47f4f71f980aebd9d3d354ecd5ced880 excludes BOTH duplicate files rather than choosing a track, records attrition. Run 46841838012 job 143324164065 completed successfully; aggregate JSON logged as SIGNY_SUPPORT and uploaded as ddi-signy-gps-spatial-support. No climate/demography rows opened. No raw GPS committed.
## Results (island centre, not nest; one GPS surface fix closest to hour midpoint; median across deployments)
All Signy: ADPE 39/41 track files usable (one season mismatch, one <12 hourly bins), CHPE 115/121 (two duplicate files, four empty), GEPE 11/11. All-species pooled median within-100-km fraction 1.0 for each species separately, NOT all fixes within radius. Pooled d95 distances 73.614, 47.0755, 29.053 km respectively; stage mix differs substantially (including unknown stages). Not a valid cross-species comparison.
Only 2013/14 has all three species at >=3 deployments per same stage.
| Stage | Species | n | Median deployment d95 km | Median hourly fix fraction within 100 km | After excluding <=2 km |
|---|---|---:|---:|---:|---:|
| Guard | ADPE |10|74.7009|1.0000|1.0000|
| Guard | CHPE |6|19.5921|1.0000|1.0000|
| Guard | GEPE |4|25.7874|1.0000|1.0000|
| Incubation | ADPE |5|65.3885|1.0000|1.0000|
| Incubation | CHPE |15|154.7576|0.4130|0.3929|
| Incubation | GEPE |6|21.1160|1.0000|1.0000|

CHPE incubation median raw-fix fraction within 100 km 0.4324; median hourly fix fraction within 150 km 0.8804. This is a local descriptive coverage warning, not species-level inference. Replication gate >=2 eligible seasons FAILED (one). No significance testing. No claim of foraging or residence time from GPS fixes. Island centre is not individual nest or a documented actual breeding tile; no endpoint-return, speed, full deployment date interval or marine mask QC in this diagnostic; those belong to the separate stricter pilot. Unknown stage categories retained only for support descriptions, not inferred as known. Dec–Feb GPS cannot directly validate Aug–Nov novelty projections. No inference about future occupancy, adaptation, or niche tolerance.

## Next scientific decision
Retain as motivation for stage-specific accessible marine areas, not a manuscript result until anchor and support verification. The simultaneous FROZEN_TRACKING_BRIDGE_PILOT.md has stronger endpoint/anchor and native summer SIC gates. RAATD filtered Adélie and metadata acquisition succeeded (46841186741; original provider MD5 matched); do not treat interpolated state-space positions as raw GPS or pool overlapping Signy records as independent. For continental extension, inspect metadata for actual breeding status and distinct colonies first; obtain CHPE/GEPE if present in the exact archive and access permitted. To project a marine-use niche, fit on same-season sea-grid data and validate across independent colonies/regions, separate observed use from available habitat, and mask extrapolation relative to the fitted environmental support. Novelty classification alone is neither absence of any analog nor proof of reliable predictions in its complement. Preserve v0.18 and all negative ecological bridges.
