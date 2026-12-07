# Historical climate-analogue transfer to observed krill density — pre-fit contract
2026-12-07. Separate exploratory lane; GCB v0.7 and emperor results unchanged.
No re-extraction or recomputation of future climate results. This is a new
historical spatial test, NOT a repetition of V39 winter-polynya lag or of the
failed GPS transfer, and NOT an independent replication of earlier KRILLBASE use.

## Question
Do marine cells with the same summer historical climate (as defined in the
GCB physical analysis) also convey transferable information about measured
postlarval Antarctic krill numerical density, beyond geographical proximity
or ordinary sea ice alone? Positive results can establish relevance of the
physical match criterion to a prey-density index on historical support.
They cannot establish prey biomass, actual penguin access, population change,
within-site temporal response or validity of future projections.

## Fixed inputs, screening and units
- Original KRILLBASE public net-haul archive, Atkinson et al. 2017
  https://doi.org/10.5194/essd-9-193-2017 ; dataset
  https://doi.org/10.5285/8b00a915-94e3-4a04-a903-dd4956346439 .
  Reuse the verified source artifact 15329887962, SHA256
  5d4e74bc6e360249caca257b4a3fa6f1191f994cf0dd347e3b01885544351876;
  inner krillbase_original.zip SHA256
  2c3f2c7838c91408fbe69ee7a79a964694def0305464e706b1370d1cd94063c6.
  Verified version 14,543 unique STATION records (not the paper's haul count).
- All 27 archived expanded CMIP6 model field artifacts pinned by the original
  full-coast paired workflow. Only historical 1995–2014 same-calendar-month
  climatology (array past, Jan/Feb/Dec) is used. 34,135 frozen marine centres,
  33,711 common valid centres at primary <=100 km native mapping cutoff.
  First assign nearest *original* sample centre by WGS84 geodesic distance,
  require <=25 km, then common-support mask. No nearest-valid substitution.
  The 25 km haul-to-centre limit is a new conservative metadata mapping gate,
  not a fitted biological threshold.
- Retain exact-day DJF hauls or stratified pooled hauls, 1995–2014 calendar
  years, valid geographic coordinates, top sampling depth 0–20 m, bottom
  >=50 m, nonmissing finite nonnegative standardized density (zero retained).
  Do not include component stratified hauls or survey means. Programme is
  first three STATION characters, net type is exact original NET_TYPE.
  Missing net/programme/dates are excluded. Check year/day parsing and
  published schema rather than infer an ambiguous date convention.
- Group by sample centre, calendar month, source programme, original net
  type and calendar year. Within each group average log(1 + standardized
  krill individuals per m2); average years with equal weight for each
  centre-month-programme-net query. This gives a transformed historical
  density index, not an arithmetic mean biomass. Count sampling years,
  effort, programmes and sectors; no time-series/causal interpretation.
- No outcome-derived threshold, feature weighting or site selection.

## Prespecified transfer comparisons
Spatial blocks: fixed EPSG:3031 250-km projected grid, floor(x/250000),
floor(y/250000), aligned to CRS origin. Assign the whole block by its projected
centroid longitude (no split blocks). Six longitude sectors with boundaries
-180,-120,-60,0,60,120,180. For a held-out query, training candidates must have
identical calendar month, programme and net; different block, >=100 km and
<=1000 km exact geodesic separation. Require >=3 such centres.
Training and test values come from different cells and different blocks,
but data are not independent within programmes, years, or sectors.

Predict held-out log-density by mean of three geographically nearest
eligible training-centre outcomes. Compare:
1) geography-only (nearest three)
2) same-month SIC analogue (|SIC difference| <=10 percentage points)
3) same-month three-axis analogue (all absolute differences <=
   [10 percentage points, 0.25 deg C, 0.1 salinity units], exactly the
   primary GCB componentwise scale)
For 2/3, choose the three geographically nearest qualifying centres.
If fewer than three qualifying centres, use the unchanged geography-only
prediction. Thus all three methods are assessed on identical geographical
queries; no selection by analogue coverage or biological outcome. Report
match availability, fallback rate, training distances as descriptive. No extrapolating or fitting a new tolerance.

Primary contrast: block-equal paired held-out MAE(ice-only)-MAE(three-axis)
on identical queries. Also geography MAE minus each analogue method MAE.
Aggregate first query means within each block, then block means equally,
then models equally; report equal-institution means and all model and block
results. Report geographic omission diagnostics, not independent 27 model
tests. Block deletion signs and sector-deletion means are descriptive.
No model/institution can be selected based on biological outcomes.
A positive contrast means smaller held-out absolute error.

## Support / interpretation gate
Primary circumpolar scope requires >=50 geographic eligible queries,
>=10 distinct test blocks and >=3 distinct 60-degree sectors with >=2 blocks
each, >=2 programmes. Record the exact support before opening outcome
magnitudes for fit. If the circumpolar gate fails but >=30 queries and >=5
blocks survive, execute the identical comparisons as a separately labelled
regional exploratory pilot, not general Antarctic evidence. Otherwise HOLD
without fitting. Further coverage limit: report actual analogue coverage;
if full matching covers <25% of queries averaged over models, do not claim
general ecological validity even if fallback-based MAE improves.

A positive primary mean, majority of model means positive, majority of
block means positive, and same positive sign after each informative sector
deletion are required even to describe geographically stable incremental
historical transfer; these are not significance criteria. A failed gate or
unstable contrast is inconclusive, not proof that climate does not matter.
No outcome-based widening of years, distance, matching thresholds, number
of neighbors, nets, outcomes, grid or species. This test reuses KRILLBASE,
not independent validation of V39. The model climatologies are not the
actual observed contemporaneous fields; no temporal or causal validation.
No future prey or penguin abundance model authorized. No raw haul-level
magnitudes redistributed; keep only grouped performance and provenance.
