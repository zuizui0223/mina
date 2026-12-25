# Colony distance, dive depth and joint temperature–salinity matches

Exploratory code accompanying the v0.23 review branch at b10c7ee6a95c83966fb00319d2992180270f8d50. The versioned source for the original analysis lies in the sibling directory [synthesis_v23](../synthesis_v23/README.md). The regional extension uses existing historical and projected fields. This folder contains no raw telemetry, manuscript draft or climate archive.

[Jorda et al. (2020)](https://doi.org/10.1038/s41559-019-1058-0) examined vertical redistribution of isotherms and limits imposed by the seabed and light. Here we ask how often a historical pair of temperature and salinity values recurs near a breeding location when search distance and the depths admitted by a dive record are both specified. This is a physical exposure calculation.

## Reproduce with the archived inputs

Use Python 3.12 with NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0, Matplotlib 3.10.8 and either pyproj or the PROJ shared library with the geodesic interface. Keep Python assertions enabled. Use a working copy of this directory. Full climate replay requires author-held inputs. No network calls are made by the scoring scripts.

1. REVIEW is the unpacked review23 directory from mina_v023_author_review.zip. GPS is DDI_tracking_bridge_20261202.zip. The staging script checks source hashes, copies five derived tables and derives aggregated GPS distances from the archived audit. No individual GPS locations are written. Skip staging when using the complete author package with the input tables already present.
2. CLIMATE is mina_v011_climate_replay_inputs.zip (SHA-256 b3ad34be87450cafa8d925af7d8833441c9f7ca06748992cfcec5c54200f2876). Its original regional fields are separate from the review package. The input check validates the archive, grid, raw-centre mapping, model receipts and original estimates.
3. Run from this directory. Choose a fresh working copy to preserve earlier outputs.

```sh
python3 stage.py "$REVIEW" "$GPS"
OPENBLAS_NUM_THREADS=1 python3 run.py "$CLIMATE"
python3 aggregate.py
python3 spatial.py
python3 scenarios.py
python3 check.py
python3 figures.py
```

See DESIGN.md and GPS_NOTE.md for initial choices. The count-matched control and emissions comparison were added after inspecting the first results. The latter compares the between-limit difference under the two scenarios, including all available Signy season and stage groups. These comparisons are exploratory. Temporal labels identify sources of dive data, not climate model years.

The 108 eligible breeding tiles and the original two point anchors are different units. Check coverage_by_tile.csv for all-model support before using scores_model.csv. A missing climate field is never counted as a failure to match. Near-30-m local temperature and salinity references have equal sampled-centre and month weights. Repeated mappings to a native cell preserve their original weights. Candidate counts for the thinning control use distinct columns. Each comparison uses both scenarios, an upper bound of 100 m and thresholds fixed at the original historical SD1. All rates use the full reference mass for that search as denominator. Additional matches equal the unmatched fraction under the deployment-specific limits minus that under 100 m. This nonnegative difference follows from nesting. Its change between emissions scenarios has no fixed sign.

The three GPS distance scenarios use an earlier Signy audit, separate from the pressure data. They use the median across deployments of the maximum distance among first hourly fixes beyond 2 km. Distances are computed before limiting the older climate overlay to 100 km. The audit and the manuscript tracking panel have different eligibility criteria. The GPS and pressure records are unpaired and no trip limits are inferred.

## Other checks

- acquisition/ACQUISITION.md describes an offline source gate and an optional retrieval adapter. To use expanded fields, each model must be checked in its own directory at ROOT/MODEL/vertical_pilot. Pass ROOT as the second argument to run.py and expanded as the first argument to aggregate.py, spatial.py, scenarios.py and check.py. These outputs are separate from out. The figure script is specific to the original regional support.
- history/README.md documents a separate GLORYS pilot. The synthetic tests run without downloaded fields using `cd history && python3 -B test_history.py -v`. They do not evaluate a historical tendency.
- BAS data attribution and DOIs are in the [original Signy documentation](../synthesis_v23/replay/signy/README.md) and [main references](../synthesis_v23/manuscript/MANUSCRIPT_V0_23_CORE.md). Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). See the [CMIP6 bibliography](../synthesis_v23/citations/CMIP6_DATA_REFERENCES.md) for experiment citations. Other data retain their respective terms.
