# Offline author-review replay bundle (v0.5)

**Scope:** This bundle provides the physical/geographic derived-data replay of the integrated manuscript v0.4, with Supporting Information v0.5. It is not a complete reproduction of native satellite extraction, an independent ecological validation, a public DOI deposition, or authorization to redistribute the included inputs.

## Run locally

Extract the delivered ZIP into a new directory. Use Python 3.12 in a clean environment, install the packages listed in requirements.txt, and run from the extracted directory:

```sh
python -m venv .venv
# activate the environment using the appropriate OS command
python -m pip install -r requirements.txt
python replay_bundle.py . replay_check
```

The output directory must be new or empty. No provider/API credentials or network access are needed after installing dependencies. Each included input ZIP must match the original SHA256 in source_manifest.json and pass CRC. Original archives are read-only. The runner uses original pinned scripts, replays the historical common-month polynya atlas, terrain matching and residual fits, conditional CMIP6 fields from extracted native model monthly samples, joint novelty, recorded-range exposure, both polynya and land overlap diagnostics, independent derived-data audit, and renders four figures. Numerical comparisons use explicit tolerances and compare counts and category labels. Source inputs remain pinned; the runner checks upstream results against the exact archived downstream inputs rather than silently repackaging a new ZIP under an old digest. Review the generated replay_receipt.json and stage logs. The figure 2 coefficient plots regenerate from three pinned tables, not from new fits. Any failed check stops with an error; no threshold or cohort is changed to make a test pass.

The figure scripts use a non-interactive matplotlib backend; visual output can vary with font/runtime version. Projected stock areas are original EPSG:3031 planar quantities, with approximate scale correction in the audit. Maps display centres using EPSG:6932.

## Files and sources
- source_manifest.json: exact artifact IDs, roles, SHA256 pins.
- inputs/: 18 archived input/reference ZIPs, including the extracted native monthly fields and derived comparison tables. No full satellite image archives or original ocean-model grids are included.
- code/physical and code/diagnostics: exact analysis scripts at the archived repository revision; provenance/ includes original contracts, decisions and source/extraction scripts for inspection.
- code/figures: original audit, figure generation, and frozen V37–V39 summary tables.
- code/foodweb: V37–V39 decision files and readback scripts from pinned 63e53748a7db8b5dbae3f7789d6dd4f836288d69. These are not invoked in the offline physical replay.
- SUPPORTING_INFORMATION_v05.md: methods, estimands, support and rejected extensions; MANUSCRIPT_INTEGRATED_v04.md remains the draft for review.
- verification/: fresh numerical replay receipt, logs and regenerated figures from the bundle build, if the build passed.

## Biological refitting is still conditional on missing inputs
The three earlier conversation-delivered replay archives are not present in the currently accessible working files. Their expected original SHA256s are in source_manifest.json. Obtain the original ZIPs from the author/local archive and verify the exact digests; do not recreate plausible data from coefficient summaries.

V37 polynya_npp_v37_replay.zip: extract to a directory containing ice/ever_panel.csv, dbpm/panel.csv and inputs/primary_all_tile_years.csv; run code/foodweb/npp/replay_panel.py with that directory. V38 polynya_foodweb_v38_replay.zip: recover the original 439-row joined panel containing the optical response, colony, region, season, p10, ow10, log_gap_all and original covariates; run code/foodweb/npp/foodweb/replay_derived.py with the exact file. V39 polynya_krill_v39_replay.zip: recover the original combined derived cohort table with cohort, tile, block, year, density, p100, sic_pp, sss and sst_C; run code/foodweb/krill/replay_derived.py with that file. Original ZIPs also contain the source extraction and additional diagnostic scripts. Their path and member inventory must be checked against their own manifest before running. No automatic biological refit is claimed by this package.

## Before submission
Author decision on integrated vs separate optical manuscript, complete exact dataset citations, check licenses/redistribution rights, exact equal-area polygon integration if required, resolve outstanding biological replay dependencies, archive the distributable approved subset with persistent identifier, and review journal requirements. The GitHub Actions artifact has finite retention; download and retain the ZIP locally. No automatic release, deposit, merge, or submission.
