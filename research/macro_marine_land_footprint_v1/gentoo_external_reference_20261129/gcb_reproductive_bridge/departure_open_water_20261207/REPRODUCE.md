# Sources and reproduction

Python 3.10.11 was used with pandas 2.3.3, NumPy 2.2.6, SciPy 1.15.3, NetworkX 3.4.2, pyproj 3.7.1, rasterio 1.4.4 and xlrd 2.0.2. The acquisition script also uses requests, and the figure uses Matplotlib. Place the three public source files in a private working directory. Only derived daily and paired results, the source audit and data provenance are included here.

| Input | Location, credit and checked content |
|---|---|
| Ross Island gate data | Point Blue Conservation Science, H.T. Harvey & Associates, Oregon State University and PenguinScience partners. In the [PenguinScience archive](https://data.pointblue.org/apps/penguin_science/), select `AllData/PhenotypicPlasticity2012/all_croz_ono_0910_CPUE_2112-0701_br.xls`. The catalogue also serves a [public file listing](https://xa1dj38zu1.execute-api.us-east-2.amazonaws.com/?path=AllData%2FPhenotypicPlasticity2012%2F) containing temporary download URLs. Workbook SHA-256 `baee469e20b41cde8d396a0f3788b99b788f1b07e556208c9a756668b87adbe9`. Cite [Lescroël et al. (2014)](https://doi.org/10.1371/journal.pone.0085291). The archive's Point Blue Data Sharing Policy asks substantial users to communicate with investigators before publication. |
| Signy GPS | Ratcliffe, Manco & Manthorpe (2025), British Antarctic Survey, funded by NERC, Open Government Licence v3. [Dataset and citation](https://doi.org/10.5285/55b4d36f-c5e1-4d64-bb14-0b832dcd4b88) · [BAS archive download](https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=55b4d36f-c5e1-4d64-bb14-0b832dcd4b88&output=zip.tree). SHA-256 of the Adélie archive used `f326570ec4925ab427e26e68ae275182f455966b70fcf3cb7159c2a36fbd6801`. Retrieved from the mina archive of the publisher's ZIP. Deployment IDs match the GPS tracks. The data include 51 metadata rows and 41 GPS files. |
| Copacabana Argos | US Antarctic Marine Living Resources Program and collaborators. [NOAA NCEI accession 0244399](https://doi.org/10.25921/vdt2-vr91) · [Version 1.1 CSV](https://www.ncei.noaa.gov/data/oceans/archive/arc0193/0244399/1.1/data/0-data/copa_adpe_ncei.csv). SHA-256 `465fccbc25412b5b529dffa409fd62e13fe2a707f1a51fc0b870a45ffc94a020`. Used the Admiralty Bay tracking colony (−58.446°, −62.176°) in the original [colony coordinate table](https://doi.org/10.1002/ecs2.4083). Apply the common 1-km crossing, at least two offshore fixes, 2-km minimum excursion and 2-h continuity checks to quality classes 2 and 3. |
| Satellite images | University of Bremen ASI AMSR-E and AMSR2, Southern Hemisphere standard land-masked daily GeoTIFF, v5.4, 6.25 km polar stereographic grid (EPSG:3412). [Product archive](https://seaice.uni-bremen.de/sea-ice-today/data-archive/) · [Algorithm](https://doi.org/10.1029/2005JC003384). The inventory in [satellite_manifest.csv](satellite_manifest.csv) identifies each primary-input date, URL and SHA-256. |

The documented Crozier colony centre is (169.2°, −77.45°). Individual Signy excursion boundaries use the recorded nest coordinate when available. In its absence we require the first and last fixes to agree within 1 km and the first fix to lie within 1 km of the Gourlay field nests (rounded centre −45.5875°, −60.73055°). The fixed Gourlay centre is used for the satellite distance. Both GPS boundaries must be observed and bracketed. Crozier uses field dates from the workbook and the common 21 December to 7 January provisioning window, including birds with one or two chicks recorded in the chick or crèche field. These fields document reproduction and do not assign a finer chick-rearing stage to a specific excursion. Dates use the season's December year, so January 2014 belongs to 2013/14.

The satellite denominator is the number of cells in the regional annulus with a valid 0–100 value on at least one available image for that site. Both days need at least 80% of those cells for the two-day opening, with no imputation. Water beyond the land mask and a persistently low-ice cell are operational descriptions. A cell unavailable on either day cannot establish a persistent opening. The finite search radius, pixel spacing and land can hide closer water. Each variant rematches dates using maximum cardinality, then minimises total absolute regional concentration difference (rounded to 0.001 percentage point), then total calendar gap. Ties use sorted input dates with the listed NetworkX version.

## Replay

From this analysis directory, substitute the local paths for WORKBOOK, BAS_ZIP, NOAA_CSV and WORK. Create the work and results directories before running. Individual-level files stay in WORK.

```text
python derive_trips.py WORKBOOK BAS_ZIP WORK/trips.csv WORK/results/trip_audit.csv
python fetch_ice.py WORK/ice WORK/results/satellite_manifest.csv --trip-dates WORK/trips.csv
python compare.py WORK/trips.csv WORK/ice WORK/results
python check_individuals.py WORK/trips.csv WORK/results/matched_pairs.csv WORK/results/shared_bird_pairs.csv
python audit_copacabana.py NOAA_CSV WORK/results/copacabana_audit.csv WORK/copa_trips.csv
```

For the workbook-duration sensitivity, repeat the first three commands in a separate results directory, adding `--reported-duration` to the first command and using its trip file in the other two. The output `contrast_summary.csv` is archived here as `source_duration_sensitivity.csv`. The figure can be reproduced by running `python plot_seasons.py` alongside the archived aggregate tables.

## Other public records screened

- Hukuro Cove. The original study reports 175 birds and 507 trips over four seasons. We verified the seasonal evidence and the cited ADS record. An input linking individual departures, returns and field dates from that record was not verified for this analysis. [Watanabe et al. (2020)](https://doi.org/10.1126/sciadv.aba4828)
- Île des Pétrels. The chick-rearing study includes trip durations, but its published individual table summarises multiple trips between a first departure and last return. Individual mean duration cannot be assigned to each departure date. [Michelot et al. (2021), supplement](https://doi.org/10.1371/journal.pone.0244298.s002)
- Inexpressible Island. A chick-guarding GPS and dive dataset for December 2018 is catalogued. The provider marks the data file as request-required. [Korea Polar Data Center catalogue](https://kpdc.kopri.re.kr/search/a7c9ac4e-4a32-4229-a135-b40d9459c8e9)
