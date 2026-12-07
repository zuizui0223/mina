# Same-vessel predator / krill vertical-position lane — support decision, 7 December 2026

**CLOSE at frozen support gate.** Exact original datasets from Bahlburg et al. 2023 (10.1098/rsos.230520) and 2025 (10.1073/pnas.2417203122), same vessel Endurance in the 2020–21 season. Support-only workflow [47810419741](https://github.com/zuizui0223/mina/actions/runs/47810419741), job 146599069057, completed successfully. Protocol FISHERY_SAME_VESSEL_SUPPORT_PROTOCOL.md. All source hashes previously verified. No biological effect fitted.

## Metadata results
Of 10214 effort-period rows, 10212 valid: no duplicate or conflicting file keys; one duration-validity failure and period boundary exclusions. Zero overlapping valid effort intervals. All 2845 detected predator records map to exact admitted effort file keys, with complete clock and recorded-position agreement. UTC verified for original POSIX fields. 2727/2845 also pass the joint event-boundary, positive-duration and xRangeSeconds consistency conditions; **118 fail at least one event-level condition**, not diagnosed further because spatial support already fails. Cannot treat affected detections as zero. 2735 bubbleTrail and 110 whaleBlob source records in period. The acoustic types are not species-resolved: bubble trails can include penguins and fur seals, mammal echoes can include whales/seals. No captured prey, actual dive depth or energy data inferred from these classes.

62140 finite COM metadata rows, 62140 distinct time-position keys, zero conflicting COM groups. 8003 have temporal overlap, no ambiguous temporal assignments. 3596 match a unique file within 2 km; 1422 within 1 km. COM from 2023 is a shallow-water-column depth proxy, not calibrated mass, individual swarm geometry or instantaneous encounter. Author time conversion UTC-3 fixed; no time offset search.

| Panel | Unique point matches | Matched same-day effort files | Eligible day/cells | Distinct days | 250 km blocks | Informative months | Union exposure hours over eligible day/cells | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Primary 2km |3596|2453|33|25|3|3|175.2153|FAIL|
| Sensitivity 1km |1422|981|21|19|2|2|65.7111|FAIL|

Fixed gate >=30 days, >=5 blocks, >=3 informative months. Primary dates by month Jan 10, Jun 6, Jul 9. Sensitivity Jan 8, Jun 4, Jul 7. This is one vessel and season, not independent cross-regional or interannual replication. A day/cell requires >=60 min union exposure on uniquely matched files, >=12 distinct COM timestamps spanning >=3 UTC hours. Dates, months and blocks are support counts, not tests of an ecological association. Original data and all completed earlier analyses unchanged.

## Disposition
Do not fit despite temporal matching success, relax the spatial/date criteria, assign invalid event intervals as absence, or reinterpret the original archive's non-krill-specific Sv as calibrated prey density. No evidence here for or against prey-depth effects. No extrapolation to breeding success, future climate, or actual access/consumption. This new result identifies why existing records do not close the climate–swarm–predator chain: inadequate independent sampling coverage, even when clocks and file identity are resolved. Preserve FISHERY_SIGNAL_INTERPRETATION_AND_ANALYSIS_GATE.md and all existing results.

For the next genuinely new source, prioritize simultaneous acoustic prey and penguin deployments with full effort, independently documented clocks and the original paired measurement files. Existing access holds remain: Watanabe et al. 2026 Dryad official 403, Riaz et al. 2023 original paired acoustic/Adélie source requires author-supplied data, BROKE-West AADC download requires investigator email. No repeated access attempts, correspondence, threshold adjustment or manuscript merge. Original boids results support the conceptual separation of quantity, organization and realized access, not independent validation of this Antarctic path.
