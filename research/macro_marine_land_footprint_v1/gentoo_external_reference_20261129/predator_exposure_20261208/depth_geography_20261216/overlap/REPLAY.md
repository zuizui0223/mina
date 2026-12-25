# Local archive overlap check

Use the original author package B, including out/roster.csv and out/scores_model.csv, and the unmodified mina_v011_climate_replay_inputs.zip. The author inputs are separate from this code. Use Python 3.12, NumPy, SciPy, pandas and pyproj or libproj. Run from this directory with assertions enabled.

```sh
python3 extend.py "$B" "$CLIMATE"
python3 compare.py "$B"
python3 recheck.py "$B" "$CLIMATE"
```

The first script audits missing 100-km windows against the union of the two archived depth frames. It distinguishes raw coverage from identical native model columns. Scores for partial model rosters are kept in scores.csv for audit. The comparison uses only the three models with larger local archives. Each of those must cover every raw sample directly. recheck.py independently scores the larger archive using a KD tree on uncollapsed sample rows and a first-match depth check for all included tiles. It reuses the same geodesic distances and thresholds. The study sites are clustered. Counts are descriptive.

The thermohaline and deployment data retain the attribution in the original review. Contains public sector information licensed under the Open Government Licence v3.0. See https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/ .
