# Palmer Deep vertical prey overlap

Exploratory check separate from GCB 04. [Acoustic swarms](https://doi.org/10.26008/1912/bco-dmo.949922.1) and [ACROBAT profiles](https://doi.org/10.26008/1912/bco-dmo.916046.1) from the SWARM 2020 campaign, BCO-DMO, CC BY 4.0. Derived summaries use January and February only. See source.py for file hashes and workflow palmer-prey.yml for reproduction. Run source.py, stage the GCB 04 climate inputs as in the workflow, then run levels.py, compare.py and ctd.py in order.

## Observed depth and model projections

Among 4,007 unique acoustic records after one exact duplicate was removed, 650 had centres at 40 to <50 m across all 12 sampling days. Of 647 with mixed-layer depth information, 514 were below the mixed layer. The mean daily share of records at 40 to <50 m was 16.65%. Nine dates have no centres at or below 50 m in depth, so comparisons beyond that depth lack reliable coverage. Daily counts vary greatly. These are detections, with no biomass or sampling effort correction.

Using the Figure 2 algorithm, retain 24 tiles within 100 km of the published survey bounding-box midpoint, 13 models and both months. For references unmatched at the original level within 100 km but recovered by 100 m, find the closest level by absolute vertical offset and split ties. Sum recovery fractions over equally weighted tile–model–months before normalising. Under SSP5-8.5 the mean nearest level was 48.38 m and 36.71% of recovery mass fell at 40 to <50 m. This compares depth ranges across periods. Model matches can be elsewhere in the region. The two percentages have different denominators.

## Vertical structure and background

The 40 to <50 m band was singled out after inspecting coverage. Match each centre to the closest same-day profile within 500 m and 300 s using Euclidean distance scaled by these bounds. No replacement of missing depth pairs with farther profiles. Compare the nearest bin to the centre against the nearest bin to 30 m. The file lacks numeric z values. Assume nominal 0–65 dbar indices with UNESCO conversion and test a one-bin shift either way. Retain temperatures from −2.5 to 10 °C and practical salinity between 25 and 38.

Of 569 paired records across 239 profiles, 487 were colder and saltier at swarm depth. Averaging first within profile and then equally across profiles within day and across days gave 90.25%. For each pair use the same two bins across all valid profiles that day in the acoustic survey bounds, including matched profiles. Apply identical weighting. Background frequency was 90.14%. The difference ranged from −0.92 to +3.49 percentage points when omitting one day. This descriptive background includes potential swarm locations. It cannot establish selection or absence.

The 100 m row in profile.csv pools centres at 100 m and deeper. The paired_days.csv sensitivity rows use distance in metres and time in seconds at 0.6 times the distance threshold. Only the primary comparison uses the background control. Vertical contrasts do not establish a future prey response or actual feeding.
