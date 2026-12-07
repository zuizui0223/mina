# Crozier radar comparison rules

Set before looking at radar intensities, optical labels or entry-time outcomes. Query Sentinel-1 at Cape Crozier (169.2 E, 77.45 S) from 20 December 2018 to 15 January 2019, including the evening before the first requested field date. Use every EW GRDM HH/HV scene intersecting the site. The two IW HH-only observations do not meet the two-channel rule. Work within 5 km of the colony on a 100 m grid, excluding ADD land and ice shelves plus 200 m. Read native GRD measurements, bilinearly interpolate the native calibration LUT and reconstruct the annotated thermal noise using the range and azimuth factors. Use 3x3 grid medians of noise-corrected sigma-zero power and retain only positive median signals. Mark coherent dark objects (at least ten 8-connected cells) using HH ≤ −18 dB and HV ≤ −25 dB. Fixed alternative bounds are HH/HV ≤ −16/−23 and ≤ −20/−27 dB. These are diagnostic thresholds, not a validated Ross Sea water classifier.

Evaluate coincident optical labels independently. For each accepted optical acquisition use the nearest dual radar scene, and check all candidates within 12 h descriptively. Count optical open-water and confidently observed non-water cells separately on the identical radar grid. A primary stand-alone interpretation requires independent optical acquisitions within three hours, with at least 30 common water and 30 common non-water cells on each of at least two passes, sensitivity and specificity at least 0.8 per pass, and opening distance agreement within 500 m. If these conditions cannot be met, radar data can quantify which opportunity windows have coverage but cannot give entry-model water distances. Neither optical censored distances nor thresholded radar brightness alone provide an observed entry.

## Results

The catalogue contained 27 GRD products, including 25 EW dual-polarization observations on 20 UTC dates and two IW HH-only products. All 25 EW images supplied HH and HV measurement pixels plus geolocation, calibration and range/azimuth noise vectors. Both polarizations required thermal-noise correction. Pixel spacing was 40 m; the reported resolutions were 93 m in range and 87 m in azimuth. We interpolated native line and range indices on the geolocation grid and evaluated calibrated sigma-zero backscatter. Of 2,718 eligible marine cells inside the disk, 2,214–2,718 had resolved signals in both channels. The main dark-patch threshold detected patches in 21/25 scenes, at distances of 0.60–4.48 km. The looser thresholds yielded 25 detections and the stricter pair 20. Grid medians smooth over 300 m and small leads can be unresolved. [Sentinel-1 GRD archive](https://planetarycomputer.microsoft.com/dataset/sentinel-1-grd) · [ESA processing specifications](https://sentiwiki.copernicus.eu/web/s1-processing) · [Scene measurements](radar_scenes.csv)

**Optical validation.** The smallest time gap between a dual-radar overpass and any catalogued Crozier Landsat/Sentinel-2 scene, before any quality cuts, was 8.69 h. None of the 42 optical scenes passed the primary disk-scale quality and geolocation screen. Without a full-disk comparison we evaluated the remaining clear pixels separately as an exploratory diagnostic. We sampled each eligible optical tile's coherent-water versus clear-other labels at identical 100 m radar centres, taking the nearest scene to each representative optical pass within 12 h. All alternative matches and thresholds are recorded in [optical_comparison.csv](optical_comparison.csv).

| Optical date (UTC) | Hours apart | Optical-water cells flagged dark | Other clear cells flagged dark |
|---|---:|---:|---:|
| 24 Dec 2018 | 9.44 | 0 of 0 | 0 of 1 |
| 25 Dec 2018 | 9.07 | 0 of 238 | 0 of 18 |
| 29 Dec 2018 | 9.28 | 6 of 1,405 | 0 of 61 |
| 8 Jan 2019 | 9.01 | 173 of 935 | 27 of 149 |

For the two closest passes with at least 30 cells of both classes, sensitivity was 0.4% and 18.5%, and specificity 100% and 81.9%. On 29 December, in just the area jointly observed, the nearest optical water candidate was at 0.41 km and nearest radar-dark patch at 2.76 km. The analogous distances on 8 January were 0.41 km and 1.20 km. The comparison spans almost nine hours, a period in which water can open or close. The optical classifier can also err, and backscatter responds to roughness, incidence, wetness and ice state. The sampled cells are spatially correlated. Thus the observed disagreements limit use of these thresholds without isolating the cause of the discrepancy. [Antarctic polynya field interpretation using SAR](https://tc.copernicus.org/articles/17/457/2023/tc-17-457-2023.html)

## Confirmed chick rearing across three seasons

Under the UTC+13 gate-clock convention, the corrected individual linkage in 2018/19 yielded 30 confirmed 2 dbar onsets from 11 chick-rearing birds. Of these, 19 departures from 10 birds had a qualifying dual-polarization scene ending within the preceding 24 h. These involved 11 distinct latest scenes. For reference the mixed-stage archive had coverage for 33/51 directed departures, and 24/38 departures with a detected 2 dbar onset. The other two field-clock assumptions each had one chick-supported onset. [2018/19 gate timings](gate_radar_opportunities.csv)

We extended the same polarizations, geometry, calibration, thresholds and coverage rules to earlier seasons. Earlier-season scenes were processed only when the acquisition ended within 24 h before a chick-supported onset under UTC+13. The 2018/19 processing originally covered the whole fixed window, so the number of images processed (25) exceeds those eligible for the corrected chick sample (14). The original optical validation result above concerns the original 2018/19 optical set. The observation windows and inventories were computed from the cutoffs and final pressure records. [Seasonal acquisition counts](seasonal_radar_coverage.csv)

| Season | Chick-supported onsets (birds) | Date-eligible EW HH/HV scenes | Onsets with preceding dual measurements | Distinct birds / departure dates / latest scenes |
|---|---:|---:|---:|---:|
| 2016/17 | 16 (6) | 0 | 0 | 0 / 0 / 0 |
| 2017/18 | 63 (17) | 12 | 27 | 12 / 13 / 10 |
| 2018/19 | 30 (11) | 14 | 19 | 10 / 14 / 11 |

In 2016/17 the source had 21 time-eligible EW scenes, all single HH. In 2017/18 all 12 eligible dual scenes contained a coherent dark patch, at 0.60–4.22 km. The two closest passes with clear optical pixels on 8 and 14 January 2018 were 8.32 and 8.66 h apart. They provided respectively 154 and 1 clear non-water cells, with zero optical-water cells at common radar-grid centres; sensitivity could not be calculated. Overall 46/109 chick-supported onsets had prior dual-radar measurements, but their darkness still lacks validated discrimination of open water. [2017/18 calibrated measurements](radar_scenes_1718.csv) · [2017/18 common-view pixel counts](optical_comparison_1718.csv) · [2017/18 gate timings](gate_radar_opportunities_1718.csv) · [2016/17 gate timings](gate_radar_opportunities_1617.csv)

## Replay

From this directory run the following after the adjacent optical pipeline. OPTICAL_CACHE contains its Crozier STAC items and native optical windows; SAR_CACHE stores the XML annotations and radar windows. Per-scene SHA-256 digests refer to the raw cropped measurement arrays.

```text
python radar.py SAR_CACHE radar_scenes.csv
python compare_optical.py ../imagery/crozier_local_scenes.csv radar_scenes.csv OPTICAL_CACHE SAR_CACHE optical_comparison.csv
python gate_overlap.py radar_scenes.csv ../external/crozier_pressure.csv gate_radar_opportunities.csv
python radar.py SAR_CACHE radar_scenes_1617.csv --eligible-gates ../external/crozier_pressure_1617.csv
python radar.py SAR_CACHE radar_scenes_1718.csv --eligible-gates ../external/crozier_pressure_1718.csv
python gate_overlap.py radar_scenes_1617.csv ../external/crozier_pressure_1617.csv gate_radar_opportunities_1617.csv --chick-onsets-only
python gate_overlap.py radar_scenes_1718.csv ../external/crozier_pressure_1718.csv gate_radar_opportunities_1718.csv --chick-onsets-only
python compare_optical.py ../imagery/crozier_local_scenes_2017.csv radar_scenes_1718.csv OPTICAL_CACHE SAR_CACHE optical_comparison_1718.csv --season 2017
python summarise_coverage.py
```
