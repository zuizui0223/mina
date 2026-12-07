# Replaying the at-sea comparison

The GitHub directory is `departure_open_water_20261207/at_sea`. The preceding study's code sits in its parent, and its first-submergence records are in the sibling directory `../first_entry`. These are all in the same PR. The outputs below use the bird's UTC date, including for the alternate Crozier gate clock translated to UTC+13 local field time. The Signy tables describe the sensitivity of relative GPS and pressure clocks and local day conventions.

## From the deposited observations

Use Python 3 with pandas, NumPy, networkx and matplotlib. From this folder run in order:

```text
python match_days.py
python paired_checks.py
python hindcast.py
python later_season.py
python petrels/optical_join.py
python figure.py
python verify.py
```

`coarse_days.csv` contains environmental dates including days without trips. `coarse_support.csv` gives the bird, trip and date denominators for each stage/season and image definition. `coarse_pairs.csv` reports individual date means and includes multiple endpoint and sensitivity rows for the same pair. `coarse_effects.csv` gives one equal-season estimate for each endpoint. A sign flip enumerates the two-sided null distribution of the mean of whole-season differences; its calibration requires independent, sign-exchangeable season effects. Overlapping dates, birds, correlated ice days or different sensors do not create additional season replicates. Only five date pairs in the three original Crozier seasons were usable for the coarse primary test. Some pairs share a prior-day chart despite distinct departure dates. Analyses using the same bird or named subcolony on both dates keep the originally selected pairs.

`hindcast.py` predicts each held-out season without its data. The baseline is ordinary least squares on an intercept, departure day relative to 1 December, and departure-day regional SIC. The extended model adds log(1 + distance in km to the persistent low-ice cell). For each observation the prediction is produced only from different seasons at that site. Each eligible date is weighted equally for fitting; dates are averaged within seasons and seasons receive equal weight for scoring. The second set of scores retains dates inside the training minimum/maximum for **each** predictor; this is a marginal range check, not proof of a joint climate analogue. These are observed-climate hindcasts. Neither SSP changes in openings nor future movements were simulated.

The later-season analysis refits the baseline and extended model to the 47 Crozier days, using the first-to-last **published dive** span for both sources. The 2022/23 test uses ten independent dates from the seasonal cohort whose outward GPS bounds share a UTC date. The strict-onset sensitivity requires evidence of a preceding dive or the first sequence identifier. All dates are scored without refitting. There were no test dates inside the old marginal ranges of all predictors.

## From public inputs

- For season-specific foraging-dive classes, continuous pressure and winter geolocation at Cape Crozier see [the gate-cohort analysis](crozier/README.md). The matched raw source uses corrected RFID identities when necessary. The two time axes use the same dives. The optical focal departure days are in [the earlier extraction](../first_entry/README.md).
- For source-time and spatial support on Cape Crozier's 2022/23 GPS–dive deployments see [the separate spatial analysis](spatial/README.md). Signy's multi-season travel and effort endpoints are described in [the Signy methods](signy/README.md). For Pétrels see [the original trip table and satellite methods](petrels/README.md).
- Retrieve the original daily georeferenced ASI AMSR-E/2 v5.4 charts with `python coarse_ice.py .. CACHE .` after creating the Pétrels trip table. This calls the existing PR's `fetch_ice.py` and `compare.py`. File dates, public TIFF URLs, retrieval status and SHA-256 digests are in [the manifest](coarse_sources.csv). The nearest eligible ocean cell lies inside 100 km, the land mask and the 6.25 km grid can hide coastal leads. The same geographic annulus is sampled in each file's recorded coordinate system; the grid definition changes between 2022/23 and 2023/24. The two prior UTC days and departure day must have sufficient coverage for the primary match. [University of Bremen archive](https://seaice.uni-bremen.de/sea-ice-today/data-archive/) · [ASI method](https://doi.org/10.1029/2005JC003384)
- Optical cloud, location and duration filters operate before comparing behavioural measurements. Each independent dataset measures a specific feeding proxy. For samples lacking GPS, dive shape gives a time but no feeding-ground location. For GPS deployments, centroid displacement from a colony or a model-interpolated fix cannot establish observed travel duration by itself.
