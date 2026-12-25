# Ross Sea | Cape Crozier Adélie dive limits

Exploratory extension of GCB review 02, 18 December 2026. The original draft and B.8.2 are unchanged.

## What changes when dive limits come from the Ross Sea?

On the same 16 Ross Sea breeding tiles and three models, we replaced the Signy dive distribution with 39 Adélie deployment limits from Cape Crozier. The limit for each deployment was the 95th percentile of maximum depth per dive. The median limit was 49.59 m at Crozier and 59.71 m for 47 Signy records. We applied each distribution separately, holding radius at 100 km. Each cell below represents a percentage of all historical near-30-m summer references. The gain counts additional matches when the search extends to 100 m. The difference in gains is in percentage points.

| Depth distribution | Unmatched SSP2-4.5 | Unmatched SSP5-8.5 | Gain SSP2-4.5 | Gain SSP5-8.5 | Difference |
|---|---:|---:|---:|---:|---:|
| Crozier, dive maxima |3.50|23.78|3.34|13.92|10.58|
| Signy, dive maxima |1.21|17.61|1.05|7.75|6.70|
| Signy, time samples (original benchmark) |2.60|21.26|2.44|11.41|8.97|

All 48 paired tile–model differences in gains were positive for Crozier. The contrast exceeded the equivalent Signy dive-maxima contrast in all 48 pairs, by 3.88 points on average. The same upper 100 m left 0.16% and 9.85% unmatched under moderate and high emissions, respectively. A shallower starting limit leaves more room for additional matches. A larger gain does not imply greater behavioural capacity, a prey encounter or higher fitness.

Model contrasts for Crozier were 4.95 (CIESM), 6.30 (FGOALS-g3) and 20.50 (MPI-ESM1-2-LR) points. Omitting one model gave 5.62–13.40 points. The 16 tiles share ocean columns and occupy three 250-km blocks (12, 3, 1 tiles). Equal block weighting gave 8.98 points. These are descriptive sensitivities. Using only F-labelled dives gave 10.50 points. Using the 90th and 99th percentiles of all eligible dive maxima gave 11.57 and 8.55 points. Instrument processing, season, breeding stage and colony are not experimentally separated.

## Cape-centred coverage

Cape Crozier itself is outside the 16-tile set. At 77.4592° S, 169.2571° E (Strang et al., https://doi.org/10.1002/rse2.70040), the fixed frame has only one centre within 100 km, at 93.85 km. We required five or more wet centres, complete archived coverage and at least 80% wet support. No Cape estimate is reported at 100 km. Exploratory radii of 125, 150 and 200 km had 7, 17 and 48 centres. Both the reference and candidate domains change. Their corresponding contrasts were 6.11, 12.17 and 11.52 points, with positive signs in 2, 2 and 3 models. These radii are analytical domains, not observed foraging ranges.

## Data and replay

Ballard, G., Ainley, D. & Schmidt, A. (2025). P2P 2022–2023 Adelie Penguin Biologging Data. USAP-DC. https://doi.org/10.15784/601928. We reused the archived anonymous limits from the Lotek dive file, December 2022–January 2023. The previous extraction checked unique deployment/dive identifiers and selected finite maxima over 5 m in DJF, requiring at least 20 dives per deployment. All 39 deployments contributed 20,322 eligible dives and 15,219 F-labelled dives. The prior raw CSV SHA256 was 93de178735928fffc9f087ea3d4fc92bf61a0042a61fa29440f7dcdf131d96ab. This replay starts at derived limits, without reprocessing raw tags. Signy inputs and CMIP6 citations follow the regional B archive. See B/citations and the original manuscript for attribution. Contains public sector information licensed under the Open Government Licence v3.0.

Use Python 3.12 with numpy, pandas, scipy and pyproj. In this directory run:

    python run.py /path/to/mina_v011_climate_replay_inputs.zip
    python verify.py

The private review bundle contains four derived inputs identified by inputs.sha256. To reconstruct them, copy B/input/Signy_q95.csv and B/input/constants.json from mina_B_regional_depth_20261216.zip, B1/paired.csv from mina_B1_Ross_Sea_20261216.zip and crozier_anonymous_caps.csv from mina_external_depth_20261213.zip. The climate ZIP remains separate. SHA256 pins are enforced. The script uses the B.1 raw-centre KD tree method with same-month paired tolerances, 1995–2014 versus 2081–2100. It checks December against direct matching and all 192 original Signy benchmark values against B.1. Scores weight deployments, summer months, tiles and models equally at their respective levels. verify.py also works directly on the supplied scores and coverage files. No raw tracks or climate fields are redistributed.
