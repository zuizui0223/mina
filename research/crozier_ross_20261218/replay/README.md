# Cape Crozier replay

Run from research/crozier_ross_20261218. Use a fresh work directory. Python versions and the online run are in .github/workflows/crozier-ross.yml.

    mkdir work
    cp replay/{constants.json,archives.csv,limits.csv,benchmark.csv} work/
    cd work
    python ../replay/fetch.py /path/to/mina_v011_climate_replay_inputs.zip
    python ../replay/replay.py
    python ../verify.py
    python ../replay/compare.py

Without the ZIP argument fetch.py uses GH_TOKEN with Actions read access while the original four artifacts remain available. The workflow also accepts the optional MINA_B8_ARCHIVE_URL secret used by the B8 workflow. All four input hashes are checked.

The calculation starts with CMIP6 extracts and grouped dive limits. For each native level, below counts deployment limits strictly shallower than that level. Dividing by n gives the exact fraction missing a match whose shallowest occurrence is at that level. If no match exists all limits miss. Averaging these fractions reproduces the deployment mean without exposing individual records. The median column is descriptive. The workflow does not reconstruct individual dive events, extract original CMIP6 fields or test prey use.

For author-side regeneration of the aggregate tables run prepare.py from an empty directory with the path to the private derived inputs and inputs.sha256 as first argument and the preservation ZIP as second. Source information is in the parent README. benchmark.csv supplies the original 16-tile frame and Signy checks. Expected gains never enter the search. Direct and tree-based matches are compared in all months. Outputs are tested against all rows in seven reference tables at absolute tolerance 1e-8.
