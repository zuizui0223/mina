# Palmer Deep Canyon | krill swarm depth and historical profile matches

Run the workflow on a push that changes this directory or its workflow on the analysis branch. The manual button becomes available once the workflow exists on the default branch. The workflow needs read-only repository access, no secrets and no previous artifacts. It retrieves two public files via HTTPS, checks SHA-256, recomputes the analysis, tests the results against expected.json, reruns offline and compares outputs before uploading the five derived tables/files for 30 days.

Local replay from the repository root with Python 3.12 and curl:

    python -m pip install --only-binary=:all: -r research/palmer_swarm_replay/requirements.txt
    python research/palmer_swarm_replay/replay.py
    python research/palmer_swarm_replay/verify.py results
    python research/palmer_swarm_replay/replay.py --offline --output repeat
    diff -ru results repeat

For offline use place the exact public CSV and NetCDF in inputs/ as krill.csv and acrobat.nc. Failures on changed source hashes require inspection before updating the pins. The expected values are regression checks and are never read by replay.py.

## Data attribution

Bernard, Hann & Veatch (2025), EK80 detections in Palmer Deep Canyon, BCO-DMO [949922 v1](https://doi.org/10.26008/1912/bco-dmo.949922.1). Statscewich, Veatch, Kohut & Oliver (2024), Acrobat profiles at Palmer, BCO-DMO [916046 v1](https://doi.org/10.26008/1912/bco-dmo.916046.1). See source metadata for terms. This analysis filters, matches and aggregates detections and transforms nominal pressure to approximate depth. Neither original file is redistributed.

## Interpretation

See design.md. The vertical coordinate is reconstructed from column numbers because the file lacks an explicit z variable. Sensitivity offsets of ±1 dbar change this origin. The reference profile comes from an earlier day in the same season. This is not a future climate projection. For each deeper-only target profile, compare detected swarm depths with matching layers. Expected uses the empirical pool of all eligible detected centroids on that day, conditional uses only the deeper-only subset. Each mean weights dates equally, profiles equally per date and detections equally per profile. No acoustic non-detection frame, individual feeding data or population outcomes are used. This workflow covers the Palmer analysis only. The separate Signy and CMIP6 analyses require their own inputs.

## Influence check
After inspecting the initial daily table, we added influence.csv with every leave-one-day-out difference and a separate diagnostic excluding dates with only one eligible deeper-only profile. These diagnostics show that the sign of the contrast depends on the reference pool and thinly sampled dates. No enrichment claim is warranted.
