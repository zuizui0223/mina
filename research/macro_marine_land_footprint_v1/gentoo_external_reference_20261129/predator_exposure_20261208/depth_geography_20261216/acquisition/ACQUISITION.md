# Vertical CMIP6 coverage extension for the breeding-tile frame

## What the archive contains

The [pinned regional replay](https://github.com/zuizui0223/mina/blob/b10c7ee6a95c83966fb00319d2992180270f8d50/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/vertical_cmip6/regional_figure4_replay/REPRODUCE.md) covers 5,453 sampled centres per model, the union of the 2–1,000 km domains of 38 Palmer-area tiles. The [local extraction](https://github.com/zuizui0223/mina/blob/b10c7ee6a95c83966fb00319d2992180270f8d50/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/vertical_cmip6/LOCAL_REGION_RESULT.md) supplies a separate 8,970-centre frame for FGOALS-g3, MPI-ESM1-2-LR and CIESM. It includes Cape Crozier, where the common mask failed the 100 km support criterion. The three-model contrast reversed the 13-model Adélie contrast between Biscoe and Signy. A reduced-model pilot can test engineering and spatial support. Full-ensemble inference requires common verified coverage.

The archived seasonal surface fields cover the common 33,711-centre mask for all 13 depth models. The table of source versions lists 78 native vertical stores, corresponding to 13 models × two variables × three experiments. Their time chunks span the full horizontal and vertical grid. Expanding which cells the extractor retains does not change how many native vertical chunks it must read. Reusing the original months requires 310,774,976,000 bytes of cumulative decoded vertical data across 13 models, 8.10 to 32.43 GB for each model and at most 353,894,400 bytes in any single native chunk. These figures exclude surface replay, coordinate arrays, overhead, memory copies and software installation. They are neither download sizes nor peak memory. Dropping the horizontal search radius would not reduce native vertical reads.

## Offline gate verified

In the 16 December 2026 workspace the original [extractor](https://github.com/zuizui0223/mina/blob/b10c7ee6a95c83966fb00319d2992180270f8d50/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/vertical_cmip6/extract_stage1.py) matched the commit and pan108_acquire.py compiled a copy with the full common mask. The input check passed against mina_v011_climate_replay_inputs.zip (SHA-256 b3ad34be87450cafa8d925af7d8833441c9f7ca06748992cfcec5c54200f2876), including the original inventory, frame, 13 surface ZIPs and 13 earlier regional ZIPs. The new full-grid retrieval was not run. No climate result follows from the input checks.

Keep pan108_acquire.py and input_plan.csv together. From the root of the pinned repository checkout, set ADAPTER to the directory containing these two files. Set BUNDLE to the absolute path of the original private climate replay ZIP. Python and NumPy suffice for the offline gate.

```sh
python3 "$ADAPTER/pan108_acquire.py" "$BUNDLE"
```

## Retrieval when the native data stores are accessible

The adapter accepts the pinned extractor under the repository's original directory layout. It imports the existing ecological_connection and ensemble_expansion modules from that checkout. Use a compatible scientific environment as recorded in the [existing stage 2 workflow](https://github.com/zuizui0223/mina/blob/b10c7ee6a95c83966fb00319d2992180270f8d50/.github/workflows/gcb-vertical-cmip6-stage2.yml). This is a local command, not a workflow trigger. To test one model, point OUT at a new directory. FGOALS-g3 had the smallest decoded volume.

```sh
python3 "$ADAPTER/pan108_acquire.py" "$BUNDLE" --model FGOALS-g3 --out "$OUT" --extract
python3 "$ADAPTER/pan108_acquire.py" "$BUNDLE" --model FGOALS-g3 --out "$OUT" --check-existing
```

The first command retrieves native fields for the selected model. It retains the entire static common mask rather than trimming it to the 38-tile union. It then checks every archived regional centre against the new array, including raw indices, native mapping, coordinates, levels and temperatures and salinities for all three periods. A failed comparison leaves a diagnostic run, even if an upstream receipt says EXTRACTED. Require the adapter's own successful overlap check before scoring. Use separate output directories for the remaining 12 models in input_plan.csv. The source ZIPs and model fields are intermediate inputs and require no publication or Git upload.

## From full grid to supported results

Use 5-km coastal-band tiles with modern penguin records and the original surface eligibility flag. Of 114 recorded tiles, 108 qualify across 13 spatial blocks. Their overlapping records cover 31 Adélie, 62 chinstrap and 37 gentoo tiles. Four contain records of all three. The roster is geographically uneven, with 91 tiles west of Greenwich, 16 near 164–170°E and one near 140°E. A transfer to all tiles holds depth use constant and does not show species occupancy at every site.

For each anchor, compare original 2–100 km centre IDs with those stored before removing dry levels. Hold any missing part of the required source geometry. Then require common wet support at the shallow and near-30 m levels across the three periods and DJF months. Follow the [existing anchor protocol](https://github.com/zuizui0223/mina/blob/b10c7ee6a95c83966fb00319d2992180270f8d50/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/vertical_cmip6/LOCAL_REGION_DESIGN.md) for candidate counts and support. A missing archive or unsupported tile is never a failed climate match. Report native-cell counts, paired support and geographic blocks separately. Realized foraging range and depth require their own evidence.
