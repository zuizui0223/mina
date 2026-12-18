# GCB 04 Figure 2 reproduction

[Workflow](../../.github/workflows/gcb04-vertical.yml) · [Manuscript](../../manuscript/GCB-04/)

This diagnostic uses 38 regional tiles and 13 models. It is separate from the 90-tile dive-limit analysis and the Ross Sea comparison. It estimates physical matches, with no inference about prey or changes in diving.

## Reproduce locally

From this directory with Python 3.12 and an authorized copy of the climate input archive, run

```sh
python -m pip install numpy==2.3.5 pandas==2.2.3 scipy==1.17.0 pyproj==3.7.2
python fetch.py /path/to/mina_v011_climate_replay_inputs.zip
python replay.py
python verify.py
```

The workflow checks the draft checksums and uses the repository secret MINA_B8_ARCHIVE_URL when configured. Otherwise it requests time-limited Actions artifacts by ID. Each nested ZIP must match archives.csv by size and SHA-256. Expired inputs require the preserved archive. The replay starts from extracted fields, the fixed mask, tolerances and tile centres. Raw climate archives are excluded from the output.

## Interpretation

For each summer month, match historical temperature and salinity at the model level closest to 30 m to the same future month. Keep the reference footprint at 2–100 km (excluding 2 km). Vary the outer search radius from 100 to 1,000 km. Count a match only when both variables meet their own tolerance at one candidate. Average references within tile, then tiles within model, then models equally.

The archived Figure 4 table now underlies main Figure 2. verify.py hashes its nine metrics in the listed order after sorting by the four keys, scaling by 1e8, rounding to integers and encoding missing entries as -1. This checks all 3,952 rows. Additional checks cover the weighted depth offset and adjacent-layer temperature and salinity signs at 100 km under SSP5-8.5.

* Divide deeper-only mass and minimum absolute offset mass by total recovered mass after averaging.
* For the adjacent control at 100 and 1,000 km, use candidates valid at all three levels. Report lower-only and upper-only shares across all references. Compare the best lower-only candidate with the future reference level in the same cell for the cooler and saltier fraction.
* Undefined ratios and untested adjacent controls remain blank.

The artifact includes tile, model and ensemble CSV files, a receipt, input manifest, package versions and commit ID.
