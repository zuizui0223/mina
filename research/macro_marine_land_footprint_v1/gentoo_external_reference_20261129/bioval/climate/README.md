# Block-held-out physical analogue scores

The primary predictor uses 1995–2014 August–November baseline climate. A larger score means that the observed physical profile of a tile is closer to a climate associated with documented gentoo reproduction. The score is the negative nearest standardized Euclidean distance, either for sea-ice concentration alone or jointly for sea-ice concentration, sea-surface salinity and sea-surface temperature. Distinct reference vectors have equal status. Distances use standard deviations from the 1,401-tile physical frame weighted by mapped rock-hit pixels. No biological outcomes enter the standardization.

Each of the 56 250-km blocks is held out in turn. The reference set omits all sites within the evaluated block, every reference sharing a GLORYS native wet cell with any evaluated tile in that block, and every reference with an identical three-variable climate vector. Geographic exclusion does not guarantee independent 100-km-radius OSI satellite footprints at block edges. All training memberships can be checked in `fold_members.csv`.

| Reference column | Permitted evaluation seasons | Source |
|---|---|---|
| pre2015_expanded | 2015 onward | 45 Antarctic tiles with uniquely documented positive nests during 1995–2014, plus 69 external breeding records dated 2005–2013. The 69 external records supply 59 distinct three-variable profiles in four regions. |
| pre2015_antarctic | 2015 onward | The same Antarctic training tiles. |
| pre2015_ssi | 2015 onward | The same Antarctic tiles plus six dated 2011 South Sandwich breeding localities, represented by four native GLORYS wet cells. |
| modern_antarctic | 2024 onward | The 37 frozen original Antarctic 2017–2023 reference tiles. |
| modern_expanded | 2024 onward | The 37 Antarctic references plus the 44 dated modern external source records at colony coordinates. |

These are retrospective time splits by observation season. The historical records and source products were assembled and published at different times. Historical coincidence in climate space cannot identify future abundance, latent habitat quality, or the cause of colony change.

The script reads a training file containing only site identifier, tile, geographic block and season and rejects any row outside the training period. Its output includes the first permissible evaluation season for every score. The script reads historical fields from the frozen scenario archive, verifies that all 12 copies of each historical field agree, and uses no scenario climate to compute the score.

Run from the analysis folder containing `inputs/`, `global/` and `bioval/`. Native hydrography can be downloaded from zuizui0223/mina, GitHub Actions artifact 15170756736. The archived 10-km rock frame is artifact 15169338322, and the frozen scenario table is artifact 15249889624. The three original archive SHA-256 values are embedded in the script and checked on input.

```bash
python bioval/climate/score_tiles.py \
  --frame inputs/frame.zip --future inputs/future.zip --hydro bioval/climate/hydro.zip \
  --training bioval/counts/training_reference_pre2015.csv \
  --ssi global/ssi2011_audit.csv --external-pre2015 bioval/climate/external_pre2015.csv \
  --modern-roster global/roster.csv --modern-climate global/final_env/reference_climate.csv \
  --output bioval/climate
```
