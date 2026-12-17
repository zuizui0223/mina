# B.8 climate and dive replay

The Mina B8 workflow runs on matching pushes. For a local replay in a clean checkout,
install the Python 3.12 dependencies from the workflow and run from repository root:

```bash
bash research/mina_b8_replay/setup.sh
cd test8
D=../research/mina_b8_replay
python "$D/climate.py" /path/to/mina_v011_climate_replay_inputs.zip
python "$D/bas.py" --collections
python ../research/mina_b8_replay/pressure.py
python "$D/bas.py" --offline
python bio/tracks.py a g
python bio/chinstrap.py
OPENBLAS_NUM_THREADS=1 bash "$D/run.sh"
```

Without a local ZIP, climate.py requires GH_TOKEN with Actions read access
to the original repository while artifacts remain available. Each nested ZIP
is checked against the preservation manifest. For offline BAS replay put the
five ZIPs and sic directory under test8/raw and skip both fetch commands, retaining the --offline verification.
Metadata are read from GPS collections. The TDR collections include different
same-named metadata that tracks.py does not use.

The runner stages copies of the original scripts. stage.py replaces their
archive and roster setup only. Frozen model tolerances and spatial mask are in
constants.json. support.py recomputes the 100 km coverage screen and track
eligibility. verify.py checks the standardized dive results, main excursions
and the common-support radius sensitivity to 1e-7 percentage points.
Only aggregate tables and provenance are uploaded. The climate inputs start
at archived CMIP6 extracts. This does not rebuild the upstream global fields
or the paper's separate surface analysis.

The main table uses chinstrap return excursions. onlyH denotes a miss under
SSP5-8.5 alone and shared a miss under both scenarios at baseline depth.
The trip column measures the fraction of that weighted mismatch recoverable
at the excursion's tenth-deepest dive, keeping deployment radius fixed.
The restricted table also limits radius to that excursion's observed extent.
Excursions do not establish prey capture or breeding success.

## Archive recovery and paired radius comparison

For recovery after upstream artifact expiry, the optional repository secret
MINA_B8_ARCHIVE_URL selects an HTTPS download of the preserved ZIP instead
of artifact IDs. Supply a direct, short-lived read URL from trusted private
storage only on a trusted branch. No storage is provisioned here. If unset,
the existing artifact route is used. The workflow verifies all 15 member
sizes and SHA-256 digests and repacks the verified subset a second time
without network access, requiring byte identity. It never uploads climate
inputs. The BAS download remains independent. For local recovery use the
file argument documented above.

Compare the two columns in paired_radius.csv for the effect of narrowing
the radius at the same dive threshold. This holds 1,205 eligible tile-trip
pairs fixed across 13 models (21 excursions from 14 deployments, with
coverage varying by tile). The full 33-excursion result in main.csv uses
a different sample. Their difference conflates the radius restriction and
the change in coverage. Neither sample identifies breeding outcomes.
