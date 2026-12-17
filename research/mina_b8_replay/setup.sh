set -euo pipefail
BG=research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/depth_geography_20261216
mkdir -p test8/{B/input,bio/work,joint,reach,effort,trips,raw/sic}
cp "$BG/run.py" test8/B/
cp "$BG/biology/"{tracks,chinstrap}.py test8/bio/
cp "$BG/biology/work/fetch.py" test8/bio/work/
cp "$BG/biology/reach/"{peaks,project}.py test8/reach/
cp "$BG/biology/effort/"{series,weights,analyze}.py test8/effort/
cp "$BG/biology/trips/"{segment,analyze,restrict,check}.py test8/trips/
cp research/mina_b8_replay/constants.json test8/B/input/
cp research/mina_b8_replay/sources.csv test8/bio/
