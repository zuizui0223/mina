# What can be reproduced from this review package

This guide describes the delivered evidence, not a claim of complete public reconstruction from every ancestral source. Paths below are relative to the extracted review package.

## 1. Check the delivered files

Run `python verify_package.py` from the package root. It checks the manifest, primary manuscript/abstract, retained figures and numerical-file identities against the saved v0.17 receipt. The package contains no raw animal locations. `TABLE_INDEX.csv` maps the main design table and Tables S1-S11 to existing machine-readable files or their directories.

## 2. Redraw the figures from supplied derived data

`python replay_figures.py` uses the supplied derived outputs and temporary folders to regenerate ten figure pairs. This is rendering and reaggregation of saved outputs, not a fresh extraction or scoring of the source climate or animal data. The v0.17 receipt documents pixel-identical replay for all ten preceding PNGs. In v0.18, nine figure pairs are preserved, and Figure S1 changes only its panel-d legend position. `editorial/S1_LAYOUT_FIX_QA.json` shows unchanged S1/S2 derived tables and the before/after figure hashes. SVG bytes can contain non-scientific serialization metadata.

Use a disposable extracted copy for figure replay: some rendering scripts write equivalent derived CSV files alongside their outputs. Dependencies include Python, NumPy, pandas, matplotlib and pyproj; the density analysis additionally uses GSW. The actual environment versions used for the v0.18 document build are recorded in `editorial/RUNTIME_RECEIPT.json`.

## 3. Re-run the completed regional bridge from preserved inputs

Follow `replay/bridge_complete/README.md` and its frozen design. The separate preserved input companion is `mina_v011_climate_replay_inputs.zip`, 221,788,199 bytes, SHA256 `b3ad34be87450cafa8d925af7d8833441c9f7ca06748992cfcec5c54200f2876`. It contains the archived climate/geometry inputs used in the existing execution; it is not duplicated in this review ZIP. Supply the exact inputs at the locations required by that README before running the scorer, aggregator and audit.

The v0.17 bridge has complete four-tolerance, two-radius, two-reference-layer, two-scenario results. Its QA includes 15,808 tile rows, 416 model rows, 96 summaries and 31,956 selected matching-cell records. The independent source audit uses all saved event masses/support plus a fixed sample of 412 events; it is not an exhaustive source comparison of every selected event. This editorial version does not report a new climate-analysis execution.

## 4. Identify original sources and the remaining reconstruction boundaries

The formal bibliography and the saved source-version/citation crosswalk are the current source index. `citations/TableS6_CMIP6_source_versions.csv` identifies 321 actual stores; `citations/TableS7_CMIP6_experiment_citations.csv` identifies 81 verified experiment citations. A store version, DOI and extraction receipt do not by themselves supply a permanent fresh extraction environment. That broader original-store/geometry/census reconstruction is not certified complete here.

| Retained source | Where it is identified | Concrete boundary |
| --- | --- | --- |
| CMIP6 surface and regional depth fields | Tables S2, S6-S7; input manifests; replay designs | Preserved-field replay is supported. Availability of every original store and complete future public extraction environment are separate questions. |
| SCAR ADD coast/rock and OSI SAF mask | Main references; coastal-frame projection; figure-1 geometry receipts | The delivered projected frame preserves the frozen coordinates/roster and removes unused vegetation fields. It is not a newly reconstructed original geography archive. |
| MAPPPD breeding records | Main reference and Table S1 | Positive contemporary-record subset; constituent-source credit and final public redistribution scope remain source-specific. |
| BAS Signy GPS | Main references; `replay/fig3/REPLAY_README.md` | Current released input was reconstructed. Byte identity to the older ZIP wrapper is unestablished. |
| RAATD and NPDC tracks | Main references; figure-3 replay/source receipts | Original contributors retain credit. Raw tracks are not supplied in this review bundle. |
| BAS Signy TDR | Separate GPS/TDR references; figure-5 inputs and source pin | Derived deployment envelopes are used. Deployment counts do not establish unique-bird counts. |
| Figure 2e and older regional depth sensitivity | Archived rank table; Signy regional transfer pin | Earlier executions are retained, not presented as a fresh full-grid source replay. |

## 5. Attribution and public-deposit handoff

The manuscript preserves WCRP/CMIP6 acknowledgements, the experiment bibliography, original RAATD credit and the BAS Open Government Licence acknowledgement. This does not grant a blanket licence to every source, derived artifact or code file. The selected review bundle excludes the specific unresolved Palmer tag, LTER and acoustic inputs; their permissions are not new prerequisites for the retained core.

Before public deposit, the authors should settle the source-specific redistribution plan, exact code ownership/licence, final attribution notices and destination. The repository/DOI fields in the manuscript are explicitly unfilled. This package is the concrete review candidate and provenance record for that decision; no DOI, permission or public release is invented.

For the editable documents, `python editorial/build_editorial.py` reconstructs the text from the retained v0.17 source and `python editorial/build_documents.py` creates the DOCX files. LibreOffice can render them to PDF. The saved final PDFs and page-by-page layout receipts document the delivered rendering; alternate installations can paginate differently.
