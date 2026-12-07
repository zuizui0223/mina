# From leaving the nesting area to sustained foraging dives at Cape Crozier

All 109 previously eligible trips from 24 parents over 47 departure days in three breeding seasons could be tracked from gate to gate in the pressure record. These are successful breeders in the chick-provisioning calendar window. There were 11,856,187 one-second pressure measurements within those trips, with no missing seconds. All 34 instrument-season identities matched the same bird, logger, season and colony in the publisher’s separate dive-classification file. [Original 2018/19 field methods](https://doi.org/10.1038/s41598-021-02451-4) · [Public data catalogue](https://data.pointblue.org/apps/penguin_science/) · [Seasonal archive and derived dive series](https://doi.org/10.1073/pnas.2306840120)

## What happens after first submergence?

On the original tag clock, the aggregate median gate-to-first sustained submergence (≥2 dbar, ≥5 s elapsed) was **10.92 minutes**. The first dive identified by the published shape classifier as a foraging dive began a median of **22.53 minutes** after the gate. We defined the first likely feeding bout as a sequence including at least two classified foraging dives and allowing ≤47.6 s between consecutive dives. Its first foraging dive began a median of **43.22 minutes after the gate**, or **27.97 minutes after initial submergence** when calculated within each trip. All 109 had a qualifying bout. These markers locate foraging-like activity in time. They provide no direct evidence of the first prey encounter, ingestion, or the feeding *location*. The 2018/19 field paper related foraging-dive **frequency** to mass gain per trip. It did not validate an individual bout as a prey encounter. [Published classification and bout criterion](https://doi.org/10.1038/s41598-021-02451-4)

| Season | Trips | Gate to first likely feeding bout, median min | First 2 dbar to first likely feeding bout, median min | Gate interval, median h | Submerged, median h | Gate-interval duty, median |
|---|---:|---:|---:|---:|---:|---:|
| 2016/17 | 16 | 107.64 | 51.99 | 23.03 | 10.31 | 45% |
| 2017/18 | 63 | 29.80 | 15.62 | 30.18 | 18.63 | 61% |
| 2018/19 | 30 | 61.91 | 38.64 | 30.76 | 19.60 | 63% |
| All | 109 | 43.22 | 27.97 | 29.13 | 18.38 | 60% |

We counted **79,691** complete annotated dives inside the original-clock gate intervals. The published labels were 41,217 foraging, 4,376 exploratory and 34,098 other dives. We used all consecutive dive types to define the series, then required two foraging dives within the series; time to the series is the time of its first foraging dive. The median first-submergence-to-bout estimate was **70.03, 27.97 and 10.02 minutes** at inter-dive limits of 30, 47.6 and 90 seconds, respectively. This sensitivity sets a limit on interpreting the absolute time of arrival at a prey patch. The canonical 47.6 seconds comes from the 2018/19 Crozier study; its reuse in other seasons is an assumption.

The first-to-last qualifying submerged span was 28.63 h at its median, including intervening surface activity. The median cumulative time inside sustained ≥2-dbar spells was 18.38 h. The median duty fraction was 60.19% of the full gate-to-gate interval and 62.21% of the first-to-last submerged span. Median gate duty at ≥1 and ≥5 dbar was 67.51% and 53.69%, respectively. Summing the publisher’s entire annotated dive durations gave a median 16.72 h and a trip-level Pearson correlation of 0.991 with the raw ≥2-dbar seconds. Different depth and duration thresholds account for some of the difference. Time at the sea surface and time on floating ice remain indistinguishable. An independently checked inward-gate pressure calibration existed for 78 trips; the other first-to-last spans remain descriptive raw pressure spans. [Previous return-leg verification](../../first_entry/external/README.md)

## The January 2017 dates

| Departure UTC | Parent | Gate to 2 dbar, min | 2 dbar to first likely feeding bout, min | Gate interval, h | Submerged, h | Gate-interval duty |
|---|---:|---:|---:|---:|---:|---:|
| 3 Jan 00:53 | 7056628 | 7.03 | 21.50 | 11.71 | 5.19 | 44.4% |
| 10 Jan 16:07 | 8028544 | 123.68 | 34.95 | 31.66 | 14.87 | 47.0% |
| 10 Jan 19:02 | 583001318 | 6.93 | 5.42 | 41.79 | 23.48 | 56.2% |

Both 10 January trips involved more cumulative time diving. Once the birds submerged, one reached the criterion later and the other earlier than the 3 January bird. Each bird occurs on only one of these dates; the date and individual differences cannot be separated in this comparison. Flightless access to the sea and the time to a sustained series of foraging dives can therefore be observed separately, while identifying a specific eddy, lead or fish patch requires contemporaneous positions.

## Timing and location checks

The primary alignment uses the source's `begdesc_orig` to share a clock with the raw pressure series, alongside gate time interpreted as UTC+13. We repeated matching on the source's `begdesc` timestamps, applying the nearest dive's measured difference between the two timestamp fields to the raw initial immersion. Trip median observed differences between the two published timestamp fields ranged from −3 to +210 seconds. Gate-to-first likely feeding bout shifted from 43.22 to 45.12 minutes at the median. Within-trip 2-dbar-to-bout intervals changed by ≤1 s across all 109 trips; the same 41,217 F dives were retained. The first publisher-annotated descent and the first sustained raw 2-dbar rise agreed within 10 s in 77/109 cases. The largest absolute difference was 24.1 minutes. They use different criteria. Gate and logger clock agreement to the second remains unverified.

The GDRs measured pressure, temperature and ambient light. Their light-based locations are calculated from twilights. For 32 of the 34 instrument-seasons (105 of the trips) the public model table contained locations for the matching ID. We inspected 14,331 twilight intervals in one retained model realization. We verified sorted order at 130 byte offsets in each of the two archives, using the unpadded ID as text for geolocations and the fixed-length filename for dives. Within each season, the earliest matching interval began on 12 February 2017, 17 February 2018 and 23 February 2019. **Zero of the 109 gate trips** overlapped a modeled interval, including interpolated intervals. The other realizations are uncertainty draws over twilight data, not independent GPS fixes. We found no same-bird GPS in the releases used here. The project’s 2022/23 GPS–dive pairing at this colony samples different birds and years. [Geolocation release](https://doi.org/10.15784/601482) · [Light-level geolocation methods](https://doi.org/10.1002/ecy.4196) · [2022/23 tracking](https://doi.org/10.15784/601928)

## Reproduction and table keys

Use Python with pandas, NumPy, requests and the packages specified for the previous gate analysis. Paths below assume this directory as the working directory. The original pressure cache may be reused. The derived files keep the complete trip-level results and original timestamps. The large raw inputs are obtained from the first-party catalogue using bounded HTTP ranges. The reader checks both endpoints of each instrument/date slice. Before analysis, verify that the pressure table has 109 unique gate trips, the dive table has 109 on each of two alternative time axes, and location overlap has one row per trip. Raw dives, raw pressure and signed catalogue URLs are excluded.

```text
python fetch_dives.py /path/to/derived-cache
python feeding_bouts.py /path/to/derived-cache feeding_bouts.csv
python pressure_budget.py /path/to/raw-pressure-cache pressure_budget.csv
python location_overlap.py /path/to/derived-cache location_overlap.csv
```

Join tables on `bird, gate_utc`. For the original-clock cohort select `time_axis=original` in `feeding_bouts.csv`. Durations with suffix `_s` are seconds; duty is a fraction. For `span_duty`, the denominator contains both endpoints of the span. The separate `raw_observed_fraction` compares the observed and expected one-second samples, including both gates. `[1,2,5]` in the pressure field names means dbar above predeparture atmospheric pressure. `first_bout_from_2dbar_47_6_s` measures the interval between the initial pressure rise and the first F in the first qualifying bout. Individual-season location counts repeat across that animal’s trips. Deduplicate by `season, file_id` before summing them. See [frozen endpoint specification](DESIGN.md).
