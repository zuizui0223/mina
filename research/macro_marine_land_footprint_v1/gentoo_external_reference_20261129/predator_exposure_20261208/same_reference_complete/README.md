# v0.17 same-reference bridge completion

This diagnostic completes the connection between fixed-layer T/S separation and a deeper joint match for identical regional historical references. It extends the v0.11 reviewer bridge to all four existing tolerance settings and adds a deterministic matching-cell account. Its scope and interpretation are fixed in `DESIGN.md` (commit `1ffc423eda14234a6aee3e2d25992bbcbdf5bd64`). The regional references remain distinct from the 27-model circumpolar surface queries.

## What is included

1. Original-weight tile and model results for 13 models, 38 tiles, two radii, two reference layers, two scenarios and four tolerances.
2. Equal-model, equal-institution and omit-MRI summaries; all conditional values are ratios of aggregated weighted masses.
3. An auditable table of the selected deeper match for every split-to-deeper-only historical query/month, including the identical future cell's reference-layer and deeper T/S values.
4. The frozen design, executable scoring, aggregation, independent audit and rendering code; input pins and output verification receipts.
5. A result note and Figure S5. No raw animal locations are present.

## Reproduction

Use Python with NumPy, pandas, SciPy, pyproj and Matplotlib; exact executed versions are recorded in the QA files. The original preserved climate/geometry input collection is required separately (`mina_v011_climate_replay_inputs.zip`). Required internal archives are the original surface geometry, regional frame and the 13 model-specific depth archives. Each is verified in the scorer before use; the latter selects the regional archive for FGOALS-g3, MPI-ESM1-2-LR and CIESM, and the local archive for the other ten models.

The exact consolidated input ZIP SHA256 is `b3ad34be87450cafa8d925af7d8833441c9f7ca06748992cfcec5c54200f2876`.

From a complete review bundle, run the commands below after replacing `/absolute/path/to/climate` with the extracted climate directory. `baseline/bridge` contains the unchanged v0.11 mass tables used for the regression checks.

```bash
python score_bridge_complete.py --inputs /absolute/path/to/climate --prior baseline/bridge/bridge_tile.csv
python aggregate_bridge_complete.py --baseline baseline/bridge
python audit_bridge_complete.py --inputs /absolute/path/to/climate
python render_bridge_complete.py
```

`--models` can restrict a scoring/audit run to a model list for resource management. Every model must finish before aggregate or manuscript results are generated. Independent model batches write distinct checkpoint files. The scorer verifies the exact design SHA256 before running. Archive inputs are immutable; no download, wet-cell rescue, tolerance tuning or outcome-based model selection occurs.

## Table interpretation

Bridge endpoints are fractions of all historical reference mass unless their name ends in `_fraction`. The `paired_disjoint_fraction` and `paired_split_deep_fraction` use the same paired denominator between scenarios within a given tolerance/radius/reference-layer setting. In contrast, `paired_split_recovery_fraction` conditions additionally on split within that paired subset, so its split denominator can change between scenarios. Paired populations also change across settings. NaN is an undefined conditional quantity, not zero.

Every `witness_*_mass` field is an unconditional numerator, except `witness_mass` itself, which equals `split_deep_only`. Corresponding `_conditional` columns divide the aggregated numerator by aggregated `witness_mass`. Thus a conditional depth is weighted by recovered historical reference mass, rather than an unweighted mean of model conditional depths. The selected depth is the first matching archived native level, with minimum standardized T/S Chebyshev distance and lowest native index resolving within-depth choices.

T/S sign names use `neg`, `zero`, `pos`. In `witness_ref_T*_S*`, the sign class is relative to the historical tolerance: temperature colder/within/warmer; salinity fresher/within/saltier. In `witness_g_T*_S*`, the sign is the deeper-minus-reference future-cell difference, with absolute tie tolerance 1e-8. T/S residuals obey `reference residual + vertical difference = deeper residual` at exactly the same future horizontal cell. This identity and the successful match are descriptive consequences of the selected reference/candidate pair; they do not establish a causal physical process.

The shallowest-layer bridge cannot test directional preference because it has no shallower candidates. The separate near-30-m equal-adjacent-layer analysis remains the directional control. Search radius is an anchor-centered spatial domain, not animal travel or habitat access. Monthly model climatologies and matching tolerances do not estimate biological use, physiological limits, water-parcel movement or population consequences.
