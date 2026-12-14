# mina v0.18 - consolidated author-review package

The main claim is retained: projected climate change separates familiar surface temperature and salinity conditions, and some regional historical combinations have joint matches deeper. This version consolidates the text and produces editable Word and readable PDF documents; it adds no new scientific estimates.

## Read first

1. `documents/mina_v018_manuscript.pdf` or the corresponding DOCX: 23-page main manuscript, five main figures and a reference-population design table.
2. `documents/mina_v018_supporting_information.pdf` or DOCX: 23-page extended methods, sensitivity/contrary results, five supplementary figures and source/replay qualifications.
3. `SUPERVISOR_BRIEF_JA.md`: Japanese conclusion, work completed and remaining author fields.
4. `editorial/EVIDENCE_MAP.md` and `TABLE_INDEX.csv`: claims, denominators and exact derived files.
5. `editorial/COVER_NOTE_GCB.md`, `PREPARATION_NOTE.md`, `REPRODUCTION_AND_SOURCE_GUIDE.md` and `REMAINING_ITEMS.md`: concrete preparation materials and remaining scope.

## What changed

The title, 233-word abstract, main result values and five main figures are unchanged. The main prose drops from 7,722 to 5,609 words under the same convention; additional table/headings/acknowledgement/author-field counting gives 6,082 words. Detailed methods and displaced results remain in the separate Supporting Information; the unabridged v0.17 manuscript stays in `manuscript/` as provenance.

The revised text distinguishes shallow-reference joint recovery from the near-30-m adjacent-layer direction test, clarifies density comparison endpoints and conditional denominators, and retains four key contrary outcomes: no consistent used/available excess; incomplete local recovery; no consistent strengthening of the downward bias under higher emissions; and stage-dependent depth-envelope rank reversals. Figure S1's panel-d legend moves below the 180-degree label, with identical derived source tables. All other figure pairs and all ten captions are retained.

## Verification and reproduction

`python verify_package.py` checks the package manifest, scientific-file preservation, current manuscripts, ten figure pairs and the 81 experiment/321 source-version citation mappings. Final document renders were inspected page by page. The two reviewer records, document build metadata and the one-figure layout receipt are under `editorial/`.

The v0.17 numerical and figure-replay receipts remain in provenance. This edition verifies preserved numerical files and the corrected S1/S2 rendering; it does not present the old numerical analysis as a new run. `replay_figures.py` can redraw all ten figures from supplied derived outputs in a disposable extraction. See the reproduction/source guide before attempting source scoring. Exact archived climate inputs are a separately preserved companion; raw animal locations are not included.

This is an author-review draft. The word-length and main formatting fields were checked against current GCB guidance. Author declarations, final public source/code licensing, persistent deposit and submission remain unfinished. Earlier `CORE_SCOPE_AUDIT.md` and `REFERENCE_AND_OVERLAP_AUDIT.md` are historical audits, not an unchanged list of current blockers.
