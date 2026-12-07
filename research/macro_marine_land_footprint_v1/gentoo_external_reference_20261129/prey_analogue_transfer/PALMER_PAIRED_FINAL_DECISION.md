# Palmer 2020 paired-swarm lane — final metadata disposition, 7 December 2026

**CLOSE: no adequate direct paired support. No biological effect fitted.** Both prior independently retrieved source files were hash-pinned and read again successfully. Original data unchanged; all source rows and failures preserved in receipts.

## Clock diagnosis
Run 47764380751, job 146446033280; initial access failure run 47764124839 (HTTP403, no outcome). All 164214 tracking rows have printed naive datetime minus Unix epoch interpreted as UTC exactly -18000s; no exceptions. 13936 finite nonnegative depth rows, of which 2269 differ in UTC calendar date. The original source does not establish the actual absolute time; Palmer Station 2020 UTC-3 does not explain the five-hour difference as station local time. No shift of source data. Tag labels are not assumed to identify unique penguins; original methods describe reused tags. Prepared clarification draft but not sent.

## Unchanged paired support check
Run 47764659943 / job 146446938209, successful computation of the metadata-only gate. Acoustic source 4529 valid detected-swarm records, 4074 distinct timestamp/coordinate records, 15 acoustic dates. Depth-valid tracking rows 13936. Median positive same-species/tag time gap 94 s. No mixed species or island tag labels or duplicate species/tag/epoch timestamps among eligible records; still no deployment/individual identity crosswalk.

| Clock interpretation | Same-date overlap rows / dates | Primary 1 km/1 h >=1 / >=3 donors | ADPE eligible tag-days / dates | GEPE eligible tag-days / dates | Wide 2 km/2 h >=3 donors | Wide eligible tag-days ADPE / GEPE |
|---|---:|---:|---:|---:|---:|---:|
| Epoch UTC | 2032 / 4 | 24 / 8 | 0 / 0 | 0 / 0 | 162 | 2 / 3 |
| Printed UTC | 1980 / 4 | 0 / 0 | 0 / 0 | 0 / 0 | 55 | 0 / 3 |
| Printed Palmer local UTC-3 | 2044 / 4 | 108 / 54 | 1 / 1 | 2 / 2 | 211 | 1 / 3 |

Every primary, strict and wide metadata gate fails; zero days satisfy eligible tag-day support for both species under any scenario. All-clock primary tracking-row intersection zero. The maximum four same-UTC-day overlap dates is below the predeclared five-date requirement even without the distance filter. No interpretation is selected based on match counts. These are three plausible clock interpretations, not an exhaustive set of possible timestamp corrections. Exact time provenance remains unresolved. No claim that swarms and penguins do not co-occur biologically: the result is insufficiency of this sampling overlap, not a negative association.

## Decision
Do not widen or tune time/distance windows, construct artificial dive events, treat tracking rows as birds, or fit local prey-selection/dive-depth/capture models to this panel. The previous 50m swarm structure date-support failure also remains. The earlier aggregate KRILLBASE primary failure and limited exploratory matched-distance tendency remain unchanged. A different paired acoustic-tracking source with concurrent survey design, independent deployments, actual effort and documented absolute clocks is needed. No GCB manuscript merge or biological claim; no request sent. The current public-source holdings alone do not close the climate-to-swarm-to-predator chain.
