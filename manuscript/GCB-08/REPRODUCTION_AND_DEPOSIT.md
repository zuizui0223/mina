# Reproduction details retained from r5

The source inventory and experiment citations are in Tables S6–S7. GitHub Actions run 50015625209 in zuizui0223/mina (commit 483a50fa016a5312ad8c93d6c1d944bed2938ffe) reproduced the standardised dive and excursion comparisons from verified climate extracts and British Antarctic Survey records. Archive availability limits replay after artifact expiry. Details of the extraction and original analyses accompany the physical supplement. A permanent deposit remains pending. The Crozier Ross Sea replay in the same repository starts from aggregate depth counts and archived climate fields (research/crozier_ross_20261218/replay). The Palmer Deep analysis uses BCO-DMO datasets 949922 and 916046 (version 1, CC BY 4.0). Code and verification checks are in research/palmer_vertical. The Signy depth-band workflow and aggregate counts are in research/signy_band and research/signy_band_results.

Video annotations and depth records (Oosthuizen et al., 2025) came from github.com/ChrisOosthuizen/PenguinWiggles, revision 54d3372. The reanalysis uses orkney.R and effort.R in research/signy_camera.

Daily mixed-layer thickness came from the Copernicus Marine Global Ocean Physics Reanalysis (GLOBAL_MULTIYEAR_PHY_001_030), distributed by NSF NCAR GDEX (https://doi.org/10.5065/3NSD-QP06). The Signy analysis code and aggregate results are in research/signy_b2 at revision 6456804 in zuizui0223/mina (GitHub Actions run 50589081610).

The native-grid comparison uses GDEX datasets d651007, d651043 and d651009 (Castruccio et al., 2024a, 2024b, 2025). The extraction, time-budget code and aggregate calculations are archived in research/signy_highres and research/signy_time_cost; independent GitHub Actions runs 50605501898 and 50606121918 yielded identical aggregate results. Same-field coarsening was reproduced in Actions run 50627859936; the code, anonymised excursion inputs, aggregate results and trip-level estimates accompany the supplement.

The current released BAS GPS input was used for the numerical reconstruction; its byte identity to the old ZIP wrapper is not established. Figure E3e retains its archived rank summary, and the original 96-setting depth-envelope transfer is not newly replayed in full. These boundaries are described in ST1 and SR6. The final public data/code location and persistent identifier, source-specific redistribution plan and code licence remain author decisions. Existing source DOIs and attribution are retained below and in Tables S6-S7.

## Deposit decision before publication
- Confirm redistribution rights for each source; link original third-party datasets rather than re-upload where not permitted.
- Archive author-generated code, permitted derived data, environment/dependencies, checksums, and source inventory in a persistent repository after author approval.
- Confirm code licence and DOI; do not claim an unissued identifier.
