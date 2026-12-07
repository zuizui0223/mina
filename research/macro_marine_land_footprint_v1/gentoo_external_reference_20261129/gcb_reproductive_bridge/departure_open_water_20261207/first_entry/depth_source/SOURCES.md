# Signy GPS and raw pressure provenance

Ratcliffe, Manco and Manthorpe (2025) deposited separate raw pressure and GPS archives in the NERC EDS UK Polar Data Centre. The British Antarctic Survey collected the observations with NERC funding and provides the data under the UK Open Government Licence v3. The 2018 combined dataset's catalogue documents mismatches; these analyses use the 2025 named-species records. [Pressure record and methods](https://data.bas.ac.uk/full-record.php?id=GB%2FNERC%2FBAS%2FPDC%2F02018) · [GPS record](https://doi.org/10.5285/55b4d36f-c5e1-4d64-bb14-0b832dcd4b88) · [2018 version notice](https://data.bas.ac.uk/full-record.php?id=GB%2FNERC%2FBAS%2FPDC%2F01105)

On 7 December 2026 the [publisher's pressure archive](https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=bf62d713-93e5-487f-acba-1ec2da35c7e1&output=zip.tree) returned 62,743,668 bytes, SHA-256 `1213b1fa4f750545d3499738c74583fbcabfaf3a6658909e250edece954a408f`. The [matching GPS archive](https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=55b4d36f-c5e1-4d64-bb14-0b832dcd4b88&output=zip.tree) previously archived by mina has SHA-256 `f326570ec4925ab427e26e68ae275182f455966b70fcf3cb7159c2a36fbd6801`. Each pressure file's byte digest appears in [deployment_audit.csv](deployment_audit.csv). The GPS and pressure deployment sheets had different byte digests (GPS `2b1974abe813a74b53e3c2fde253efa2f07ca351bfbcdc9ac5e2215d0286ccd8`, pressure `2900ee5782911ef113bdd4123df51b62247f28b249da396574d2c0269ab6e7c7`), but all 51 parsed rows, IDs and all 18 remaining fields agreed exactly.

| Breeding season | Pressure files | GPS files | Concurrent deployments | Both devices and explicit guard or crèche | Additional concurrent deployments with chicks recorded but substage unlabelled |
|---|---:|---:|---:|---:|---:|
| 2011/12 | 15 | 7 | 7 | 7 | 0 |
| 2013/14 | 22 | 23 | 20 | 15 | 0 |
| 2015/16 | 11 | 11 | 11 | 0 | 9 |

Deployment ID and complete device stems agree for 37 joint deployments verbatim. One additional match differs by a single space within the GPS serial field (SIA013); deployment ID and both device IDs otherwise agree. For SIA013 the field deployment date says 4 January 2011, but both sensors begin independently on 4 January 2012. The season above uses the sensor dates. Counts come directly from archive members and actual times; the counts printed in the catalogue prose differ.

The 48 pressure files all contain timestamp, pressure (dbar) and temperature (°C). Across 15,169,641 readings there were no missing pressures and no repeated or reversed timestamps. Every within-record gap was at most 2 seconds. Median cadence was 1 s in all 15 2011/12 deployments, 2 s in all 22 2013/14 deployments, and 1 s in six and 2 s in five 2015/16 deployments. Raw pressure includes sensor offset and drift; some instruments recorded negative nominal surface pressure. The files contain no conductivity, wet/dry channel or annotated first immersion. Submergence of a pressure sensor takes place after water contact. GPS fixes are where a satellite position was recorded, not a time-stamped observation of a bird entering water.

## Relative clock checks

The files label the timestamps without an explicit time zone. Field metadata do not document a per-deployment GPS-to-pressure or clock-to-UTC calibration. As a source-level diagnostic we checked whether recorded GPS positions, which normally require exposure to air, coincided with readings deeper than 5 dbar above the local pressure baseline. For this diagnostic the baseline for each minute is the tenth percentile of the minute minima in a centred 61-minute window. We compared the same set of fixes at the recorded time and at fixed displacements in the pressure clock. The comparison concerns all dual-tag deployments. Many consecutive fixes come from the same bird.

| Season | Common GPS fixes | >5 dbar 3 h earlier | >5 dbar at recorded time | >5 dbar 3 h later |
|---|---:|---:|---:|---:|
| 2011/12 | 4,197 | 557 | 627 | 791 |
| 2013/14 | 11,416 | 3,741 | 3,680 | 3,890 |
| 2015/16 | 10,088 | 3,874 | 2,005 | 3,836 |
| Total | 25,701 | 8,172 | 6,312 | 8,517 |

The nominal times work substantially better than the displaced times in 2015/16, yet many GPS fixes still coincide with apparently submerged pressure readings. Matching names and overlapping recording periods alone do not demonstrate synchronization to minutes. Possible reasons for a discrepancy include timing offsets, uncertainty about an exported GPS fix time, pressure drift and other recording differences. This check cannot establish absolute satellite time.

### Can a relative offset be validated separately on individual tags?

We performed an additional exploratory check after seeing the fixed-lag results. No sea-ice or trip-duration outcome enters this diagnostic. A shift is implemented as the pressure lookup time minus the archived GPS fix time. We searched −4 to +4 h in steps of 10 s, comparing the same GPS fixes across all shifts and interpolating the 1–2 s pressure samples to seconds. For each deployment we used the first half of the recording interval to choose the lag with the fewest GPS fixes with corrected pressure above 5 dbar (ties favour the smallest absolute shift). We then evaluated that fixed lag on the subsequent half.

Before running the scan we specified at least 30 common fixes in each half, early and late independently selected lags within 120 s, both at least 120 s inside the search bounds, no more than 5% apparently deep fixes in the second half at the early-selected lag, and a reduction of at least 10 percentage points relative to the second-half median over candidate lags. These are operational evidence thresholds for an exploratory calibration check. Failure can reflect few fixes or birds with little deep diving. The lags combine any recorder-clock and position-timestamp differences, and do not validate either clock against UTC.

| Season | Deployments passing | GPS-to-pressure lookup lag selected early | Later-half check |
|---|---|---:|---|
| 2011/12 | SIA004, SIA005 | −7,220 s | Same lag selected independently, 0 apparently deep positions out of 638 and 577 fixes |
| 2013/14 | SIA036 | −10 s | Later optimum −20 s, 1 out of 89 apparently deep at the early choice |
| 2015/16 | SIA042, 043, 045, 046, 047, 048, 049, 050 | −20 s | Later optima −10 to −20 s, at most 1 out of 479 apparently deep on any one tag |

Of the 11 supported deployments, ten carried explicit field evidence of chicks. SIA046 had unknown nest status. The other 27 paired tracks did not meet the diagnostic criteria. In particular, assigning zero lag to every 2011/12 deployment would displace the best-supported immersion times by about two hours for two of the birds. The reported lag is the amount added to the GPS clock to index the TDR. The inverse maps a TDR timestamp into GPS clock time. The table [relative_clock_audit.csv](relative_clock_audit.csv) preserves the early and later results and the number of common fixes.

The diagnostic source and the complete aggregate-by-deployment results can be reproduced locally. Both scripts accept either the publisher's single-species GPS ZIP or mina's bundle containing `ADPE.zip`.

```text
python audit_depth_source.py TDR_ZIP GPS_ZIP deployment_audit.csv
python audit_relative_clock.py TDR_ZIP GPS_ZIP relative_clock_audit.csv
```
