# Reproducing the first-submergence comparison

The primary analysis is the three-season, mapped-weighbridge-centred analysis in [README.md](README.md). This is a retrospective reanalysis. [Signy decisions](DESIGN.md) and [the original 2018/19 Crozier screen](CROZIER_DESIGN.md) retain the definitions used before the corresponding environment–bird join. The two earlier Crozier cohorts, the published RFID correction field, the mapped gate subcolony and the image-registration checks were identified during the source search. None is a prospective field replication. The archived image tables distinguish the rounded paper coordinate from the mapped WB centre. The primary analyses use the latter for the 5-km coastal disk and the rounded study coordinate for the regional 25–100 km annulus. The selected geometry check is relative registration against independent images. A blind analyst requiring geometry certification in the Landsat metadata would have no two-day contrast.

## From the deposited measurements

In this folder, with Python 3, pandas, NumPy and Matplotlib, run the following in order.

```text
python all_seasons.py
python trip_parts.py
python radar_contrasts.py
python plot_crozier.py
python verify_results.py
```

The primary rows in `crozier_all_events.csv`, `crozier_all_days.csv` and `crozier_all_pairs.csv` have `offset=13` and `detector=both optical`. Offset rows and sensor-specific rows are alternative interpretations of the same birds. The independent sampling unit for the environmental contrast is a pair of dates with distinct images. `crozier_all_bounded_pairs.csv` instead retains every pair of events with a view and checks distance bounds within each sensor. It can contain multiple estimates for the same two dates. Neither repeated sensor rows nor different birds on the same date provide an additional date contrast. The table `parts_summary.csv` uses only individually resolved outbound and inbound records. All primary arithmetic can be rerun offline from the deposited derivatives.

## From original sources

1. For the RFID, pressure, mapped WB polygon, breeding-status link, return checks, the 2007/08 Signy cohort and the Hukuro workbook inventory, use [external field data and reproduction commands](external/README.md). Individual instruments have a one-second UTC pressure channel. The multi-hypothesis gate-clock check uses `gate_clock.py GATE_CSV CACHE OUT_CSV --held-out --year YYYY` for start years 2016–2018 (provide the original-ID roster used for a restricted check via `--roster`). The 30-second temperature sensitivity uses `crozier_cooling.py PRESSURE_CSV WINDOW_CACHE OUT_CSV`. Each yearly temperature output includes unsuccessful detections and the alternative clocks where applicable.
2. For the 2011–16 Signy GPS/pressure, see the [source download links and digests](depth_source/SOURCES.md). Use `first_submergence.py GPS_ZIP TDR_ZIP events.csv tracking_roster.csv` with default core-fix gap 15 min; `--max-core-gap-minutes 125` produces the long-bracket sensitivity. Use `--clock-audit depth_source/relative_clock_audit.csv` for the independent GPS–pressure clock sensitivity. [Temperature definition](TEMPERATURE_CHECK.md) and [long-bracket definition](INTERVAL_CHECK.md) specify how the alternatives differ.
3. Obtain OSI-450-a concentration using `daily_background.py` and the file URLs and digests in [crozier_background.csv](crozier_background.csv). For Crozier, run `python daily_background.py events.csv CACHE crozier_background.csv --sites Crozier --window-only --additional-window 2016-12-19 2017-01-16 --additional-window 2017-12-19 2018-01-16 --additional-window 2018-12-19 2019-01-16`. The code uses ≥80% observable marine cells in the annulus. [OSI SAF product](https://osi-saf.eumetsat.int/products/osi-450-a)
4. For the multi-year 30/20 m optical extraction and registration, follow [imagery/CROZIER_IMAGES.md](imagery/CROZIER_IMAGES.md), including `crozier_wb.py`. That script writes the table required by `all_seasons.py`. Each row is an acquisition or multi-tile pass, not an independent bird. For the independent Signy cloud/swath search follow [imagery/SOURCES_AND_RESULTS.md](imagery/SOURCES_AND_RESULTS.md), then `python contrast_support.py`. The [radar instructions](crozier_radar/SAR_RULES.md) document the separate dark-patch proxy and optical comparison. Follow the providers' data use/citation instructions when acquiring the raw files.
5. Recreate the outcome and validation tables with the commands in the preceding section. Original raw imagery and field archives stay at the linked data providers. Raw file digests and/or archive identifiers are in the source inventories. Missing satellite observations and unknown chick stages are retained as such.
