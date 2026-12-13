# Supplementary figures and selected evidence tables, v0.9

Scope: presentation and reaggregation of prior executed results, not new hypothesis tests. Four figures (PNG 450 dpi and editable SVG) rendered and visually inspected. Companion `mina_v09_supplement.zip` (25 files, SHA256 `628f8041e123b0557910a59df370cad7af1a8ef7622effc7096ae4f56c27a57f`) contains figures, actual plotted values, code, QA and selected tables. No raw fields or tracks redistributed. The full original sensitivity grids and permanent public raw-source replay remain open.

## Reproduction

`render_supplement.py` has Git blob SHA1 `57f5821425978701586367787d255648eb8d4b91`, identical to the executed local script. With numpy, pandas, matplotlib and pyproj, run `python render_supplement.py /path/to/archives` in a writable copy of this directory. The four rounded input receipt CSV files must be present next to the script. Archive paths are relative to the archive directory, with the original SHA256 pins in the script:

- `mina_v08_fig1/mina_v08_figure1_replay.zip`: a1e391fad9de5e0fb5ac733c6dd10da32addebd69148fab7a4297e265bff655c
- `mina_v08_figure3_full_replay.zip`: 5553f9b36006a42f81fe356dba93a266c6e6935f4fd022738192a55c2d428220
- `regional_frame.zip`: 13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060 (artifact 15169338322).

All three archives passed SHA256 and ZIP integrity checks. These are saved derived replay inputs, not a fresh download of raw CMIP6 fields.

## Figures and evidence boundaries

- S1: reaggregate 1,346 eligible coastal tiles in the 1,722-tile opportunity frame, equal means of 27 models, annual SD1, late-century scenarios. Actual polar-stereographic tile coordinates, no spatial interpolation or basemap. Gray points are excluded opportunity tiles, not zero loss. The 108 modern recorded penguin tiles are not an effort-standardized presence/absence survey. Three geographic cohort values and direction counts were independently reaggregated; the 32-tile snow-petrel cohort retains the archived rounded summary, because that exact roster was not recovered here.
- S2: reaggregate all 594 model/panel/cohort records (22 panel-cohort means) from the Figure 3 primary replay. Unconditional three-axis loss partition; the denominator is not the paired T/S subset in Fig. 3. Dark upper bar = used; lighter lower bar = matched available. No consistent excess at used locations or demonstrated biological response.
- S3: observed held-profile comparison (3,448 swarms, 1,024 profiles, 15 dates; absolute diagnostic tolerances) and historical model climate at observed swarm location and depth (8-model and 13-model rosters, annual SD1, high emissions). These are distinct query definitions. Both climatology rosters occupy only three raw horizontal cells. Original complete recovery at 1,000 km in the eight-model sample did not generalize to all 13. Source receipts: acoustic_depth_bridge/LOCAL_ANALOGUE_AND_DIVE_RESULT.md; vertical_cmip6/SWARM_REFERENCE_RESULT.md and SWARM_REFERENCE_13_RESULT.md. S3 is archival-summary rendering, not a new raw-source replay.
- S4: original Palmer depth envelopes on identical regional near-30-m references across four radii versus separate observed-location/depth-conditioned reference sensitivity. Four raw horizontal cells in the latter, not an independent geographic replication. Shared 100-m cap contrast is not proof of equivalence or causal mediation. Source: vertical_cmip6/PENGUIN_DEPTH_ENVELOPE_RESULT.md. S4 is archival-summary rendering.

## Selected supplementary tables

The companion contains TableS1 geographic cohorts (all coast, East, modern recorded penguin reaggregated; snow petrel archival), TableS2 exact 27-model surface/annual source pins and scales, TableS3 previously replayed Signy/Biscoe physical (208), species/cohort (1,872), support (26) and cap-curve (2,944) records from the signy_direction13_20261213.zip companion (SHA256 a9a8481763b09a69fc3c604b2a6e7160bd356630bfe3ec07e29dbddb2c823042), and TableS4 selected sensitivity and contrary or unsupported outcomes. The TableS4 CSV and the four S3/S4 receipt inputs are also committed in this directory. The complete sensitivity grids are not claimed to be in this selected package.

Keep explicit: no evidence that greater physiological depth capacity translates into a demographic response; no stronger high-emissions directional bias established; stage-matched species rankings can reverse; Crozier primary geometry is unsupported, and its separate two-model pilot must not be pooled; no co-located dive/prey matches; krill and production relationships do not establish the proposed biological mediation. Unsupported is not zero effect or zero loss.

Title revision: separation and reappearance refer to projected physical matches, not literal sinking of tracked water parcels. Distinct historical surface and regional near-30-m reference sets. Earlier v0.8 preserved. Remaining gates: exhaustive supplementary evidence tables, permanent raw-source climate replay, source licensing, manuscript overlap and author review. No merge or submission.
