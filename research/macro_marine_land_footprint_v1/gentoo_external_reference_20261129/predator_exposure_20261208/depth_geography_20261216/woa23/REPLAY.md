# Seasonal historical comparison in WOA23

Exploratory analysis for the Adélie depth-transfer project. The 0.25-degree fields are seasonal (January–March). Use the original 108-row roster and 176-row Signy_q95.csv from the author package. Only the 47 Adélie records enter here. Keep the two input tables next to the scripts. No sea-ice field is used. WOA23 temperature convention, calendar, period lengths and tolerances differ from the model comparison.

Data: NOAA NCEI, World Ocean Atlas 2023, accession 0270533. [Temperature](https://doi.org/10.25923/54bh-1613), [salinity](https://doi.org/10.25923/70qt-9574), [data access](https://www.ncei.noaa.gov/access/world-ocean-atlas-2023/). File codes an, mn and dd denote objectively analysed climatological means, statistical means and data counts. The manifest includes source URLs and compressed-file SHA-256 hashes. Original BAS attribution applies to the Signy summaries (Ratcliffe et al., 2025, https://doi.org/10.5285/bf62d713-93e5-487f-acba-1ec2da35c7e1). Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

Python 3.12, numpy, pandas, scipy and pyproj or system libproj. Run with assertions enabled. To rebuild in a new directory copy the scripts, manifest.csv and the two author input CSVs into that directory. From it run:

```sh
python3 season.py
python3 -c 'import csv,hashlib,pathlib; assert all(hashlib.sha256((pathlib.Path("dat")/r["name"]).read_bytes()).hexdigest()==r["sha256"] for r in csv.DictReader(open("manifest.csv")))'
python3 extract.py
python3 analyze.py
python3 test_surface.py
python3 common.py
```

The author copy includes regional.npz, so the first three commands can be skipped. Calculations cover the tile windows only. Distances use the WGS84 ellipsoid, weights use cosine of latitude. The primary estimates pool weighted numerators and denominators. Regional.npz is ordered period, cell, depth, variable. Periods are 1995–2004, 2005–2014, 2015–2022. Depths are 0–100 m in 5 m steps. Variables are temperature and salinity. xy contains latitude then longitude. All fields are from the same WOA product. Neither observed-cell counts nor gridded statistical means establish paired observations from the same cast.

The full surface result uses common references across the two periods within each method. In surface_summary.csv, same_tiles keeps geographic units fixed but allows reference support to differ by method. common_summary.csv additionally fixes reference values and support across all three methods. The common-coverage filter is stringent and selects a different estimand. The tile IDs of the 38 sampled areas are defined by current coverage and do not refer to the earlier Palmer-area selection. Sampling restrictions in analyze.py apply to reference cells at 30 m only. The 5-cell gate is never relaxed. Sensitivities after initial inspection are listed in diagnostics.md.
