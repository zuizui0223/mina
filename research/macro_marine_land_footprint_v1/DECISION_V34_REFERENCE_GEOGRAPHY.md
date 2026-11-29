# V34 · External gentoo breeding records change the amount of Antarctic climate analogy

## Result

On the original 1,401 Antarctic coastal tiles (56 spatial blocks, 3,082.84505 km² of fixed mapped rock), extending the 37 Antarctic reference tiles with 24 modern northern breeding sites increases historical analogue area from 40.270% to 40.596%. For 2081–2100 the three-member arithmetic mean increases from 14.502% to 21.027% under SSP2-4.5 and from 2.800% to 3.675% under SSP5-8.5. Relative to each reference's own historical coverage, the SSP5-8.5 mean change moves from −37.469 to −36.921 percentage points. Modern external reference scope therefore matters substantially in some scenario/model combinations, while a large late high-emissions decline remains on this fixed target.

Each value is the percentage of fixed Antarctic mapped-rock area whose adjacent three-variable, August–November marine climate matches at least one reference vector. Baseline uses 1995–2014 climatologies. Future fields add each model's own anomaly. Modern refers to documented breeding during 2017–2023. Each model gets one vote in the arithmetic summary. There is no population or occupancy forecast.

| 2081–2100 | SSP2-4.5 Antarctic only | SSP2-4.5 expanded | SSP5-8.5 Antarctic only | SSP5-8.5 expanded |
|---|---:|---:|---:|---:|
| ACCESS-CM2 | 13.857% | 20.684% | 1.428% | 3.449% |
| BCC-CSM2-MR | 18.799% | 20.640% | 6.038% | 6.639% |
| CESM2 | 10.850% | 21.757% | 0.936% | 0.939% |

## Where the new matches originate

At the primary Q90 criterion, South Georgia and South Sandwich Islands account for all additional classifications across the historical and twelve future fields. Each comparison adds actual three-variable reference vectors, without filling environmental gaps between them. Ashen Hills, Saunders Island, has 970 species-labeled nesting coordinates in the 2019–20 UAV survey. Its climatology is 53.69% SIC, 34.109 salinity and −1.677 °C potential temperature. It adds the nine historical tiles (10.075 km²). The four modern South Georgia sites have 0–0.101% SIC and +0.282 to +0.553 °C. For late SSP2-4.5, adding South Georgia alone contributes 208.52, 0 and 336.24 km² across ACCESS, BCC and CESM2. Adding Ashen Hills alone contributes 1.95, 56.75 and 0 km². These areas refer to Antarctic target rock. For late SSP5-8.5 the combined additions are 62.32, 18.52 and 0.103 km². The five added CESM2 tiles carry very little mapped rock.

None of the sampled Falklands, Tierra del Fuego or Kerguelen sites matches any of the 13 target fields under Q90. Their minimum standardized distances are 12.842, 9.162 and 0.911 respectively, compared with Q90 0.672579. The first two regional minima include the older sensitivity records when available. The distance requires agreement of SIC, salinity and temperature together.

## Source and robustness checks

- Four original MAPPPD v5 inputs, 729 sites, 5,487 census records. All sites are south of 60°S, including all 120 sites with positive GEPE nest records. Among 59 sites with positive modern nests, 57 pass the original site-season uniqueness rule. Those source counts precede tiling and climate support. The prior reference uses 37 supported Antarctic tiles.
- The frozen external panel has 27 sites across five regions, including 24 modern (15 Falklands, four South Georgia, three Kerguelen, one Tierra del Fuego and one South Sandwich Islands) and three older sites. It is a documented selection of northern populations bearing the source label gentoo sensu lato. Geographic regions are not genetic assignments. The manifest includes dated evidence, coordinate provenance and precision, original attribution, source digest and exclusions.
- Each of 27 reported sites, 27 alternative 10-km projected grid centers and three historical Antarctic controls has all 80 matched months. The original 80 OSI-450-a1 monthly files passed their previous SHA-256 pins. The 327 native GLORYS12 archive objects used in this run have individual digests. At three original controls, 240 historical sea-ice and 480 hydrographic monthly values match the prior archives exactly. One external grid-center sensitivity tests positional precision; an external mapped rock centroid is unavailable.
- Replaying the Q90 rule independently reproduced 22,416 stored V32 classifications, 390 aggregate comparisons and 351 minimum-distance comparisons (maximum numerical difference 2.85e-14 across area/distance comparisons). All monthly climatologies and all 18,213 primary target rows were checked. These are computational consistency tests.
- For the three late SSP5-8.5 members in the table order, expanded area at Q80 is 1.917%, 5.651%, 0.890%; Q95 gives 9.631%, 8.853%, 1.151%. At Q90 the alternative grid center gives 3.449%, 7.260%, 0.951%. Adding three older sites gives 3.449%, 6.647%, 0.939%. Falklands and Kerguelen sea-ice zeroes come from OSI's maximum-ice climatology mask in all accepted pixel-months. At Martillo its mean share is 83.3%. Excluding sites with at least half their accepted ice pixels flagged on average preserves the modern primary areas. Salinity and surface potential temperature are native GLORYS12 reanalysis values.
- In the V33 factorial replay, the expanded primary reference gives late SSP5-8.5 mean Shapley contributions of −1.506 (SIC), −8.772 (salinity) and −26.642 (temperature) percentage points. Temperature contributes the largest negative term for each model. This is a decomposition of fixed distance classifications under hybrid anomaly fields.

## Data and replay

The contract and biological panel were frozen in commit 673b677abe0cd9dfb88a7defef2c8da178d6e339 before the final expanded comparison. The research branch contains:

- `v34/sites.csv`, `v34/breeding_sources.json`, and the MAPPPD geography audit.
- `v34/primary_summary.json`, `v34/site_support.csv`, `v34/factorial_contributions.csv`, and the full scenario, site and monthly data in `v34/computed_tables.zip`.
- `v34/primary_tiles.csv.gz` holds one row for every target tile and field with original reference membership, mapped rock area, marine triplet, nearest external site, old/new distances and flags. This and the saved external climatologies permit a direct area replay without the older workflow artifacts.
- `v34/environment_v34.py`, `v34/reference_expansion_v34.py`, `v34/reference_factorial_v34.py` and two independent checking scripts. For a full extraction use Python 3.12, numpy <2.1, scipy, pyproj 3.7.1, xarray 2024, zarr 2, fsspec 2024, dask, pandas, aiohttp and netCDF4. Original GitHub Actions artifact IDs for future, frame, analogue, ice pins, V26d and V27 are 15249889624, 15169338322, 15249988185, 13671496095, 15171205908 and 15170756736 respectively. Scripts verify the corresponding hashes.

The standalone check `python replay_primary_v34.py` recomputes all 36,426 original/expanded classifications from the two durable bundles. From the `v34` directory, with the first three historical workflow archives named `inputs/{future,frame,analogue}.zip`, run the following:

```sh
python reference_expansion_v34.py geometry sites.csv inputs points.csv
python environment_v34.py points.csv ice_pins.zip v26d.zip env
python reference_expansion_v34.py analyze sites.csv inputs analysis --climate env/reference_climate.csv
python reference_factorial_v34.py sites.csv env/reference_climate.csv inputs analysis
python qa_reference_v34.py inputs sites.csv env/reference_climate.csv qa.json --analysis analysis/summary.json
python bridge_qa_v34.py v26d.zip v27.zip env bridge.json
```

These analyses do not independently validate the expanded reference against colonization outcomes. A biological test would require repeat-surveyed Antarctic locations, documented earlier survey effort and independently timed breeding evidence at the gained locations. Main and the manuscripts were outside this update.
