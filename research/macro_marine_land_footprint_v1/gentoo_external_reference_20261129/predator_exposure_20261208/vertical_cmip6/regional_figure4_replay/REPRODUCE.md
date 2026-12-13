# Figure 4: verified archived-input regional replay (13 December 2026)

The fixed 38-tile / four-block Palmer-area roster, all 13 previously supported CMIP6 models, historical reference depth nearest 30 m, 1995–2014 / 2081–2100 DJF, original common geometry and annual SD1 tolerances are unchanged from REGIONAL_DEPTH_RADIUS_DESIGN.md and EQUAL_DEPTH_DIRECTION_DESIGN.md. Figure 4 is a regional physical diagnostic, not a circumpolar result or a prediction of animal movement. Repeated models across figures are not independent samples. Only the primary SD1 plotted estimands were replayed; other tolerance and weighting sensitivities remain in STAGE2_RESULT.md.

## Input archive IDs

All are exact archived GitHub Actions ZIPs in zuizui0223/mina (authenticated access required). File names are local aliases; retain them as specified below. Hashes are pinned in score_fig4.py and written to qa.json. If artifacts expire or access fails, stop and reconstruct from the original pinned source workflow; no substitute models or members. No raw climate data redistributed here.

| Local filename | Artifact ID |
|---|---:|
| original_surface_geometry.zip | 15691847824 |
| regional_frame.zip | 15169338322 |
| vertical-regional-FGOALS-g3.zip | 16609438599 |
| vertical-regional-MPI-ESM1-2-LR.zip | 16610418474 |
| vertical-regional-CIESM.zip | 16610283648 |
| vertical-local-BCC-CSM2-MR.zip | 16610557409 |
| vertical-local-CESM2.zip | 16610329323 |
| vertical-local-EC-Earth3.zip | 16610164219 |
| vertical-local-EC-Earth3-Veg-LR.zip | 16610462532 |
| vertical-local-MRI-ESM2-0.zip | 16610448887 |
| vertical-local-CanESM5.zip | 16633211685 |
| vertical-local-CanESM5-CanOE.zip | 16633076967 |
| vertical-local-CESM2-WACCM.zip | 16632867151 |
| vertical-local-CMCC-CM2-SR5.zip | 16633407283 |
| vertical-local-HadGEM3-GC31-LL.zip | 16633592075 |

The vertical-local- prefix on the last ten files is a legacy local alias; they are the original regional archives, not the three new local-anchor extractions. The FGOALS pilot and regional frame do not contain an internal SHA256SUMS file; their complete ZIP hashes and ZIP integrity are verified. Internal member checks are applied where the manifest exists. Two shared input ZIPs are checked repeatedly in checkpoint execution.

## Execution

Actual environment: Python 3.13.5, numpy 2.3.5, pandas 2.2.3, scipy 1.17.0, pyproj 3.7.2, matplotlib 3.10.8. In a writable copy of the script directory:

```sh
python -m pip install numpy==2.3.5 pandas==2.2.3 scipy==1.17.0 pyproj==3.7.2 matplotlib==3.10.8
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for m in FGOALS-g3 MPI-ESM1-2-LR CIESM BCC-CSM2-MR CESM2 EC-Earth3 EC-Earth3-Veg-LR MRI-ESM2-0 CanESM5 CanESM5-CanOE CESM2-WACCM CMCC-CM2-SR5 HadGEM3-GC31-LL; do
  python score_fig4.py /absolute/path/to/archives "$m" || exit 1
done
python aggregate_fig4.py
python render_fig4.py
```

The all-model execution was interrupted by the environment's time limit after five models; the second attempt also timed out. Streaming invocation unsupported. Per-model checkpoints solved the runtime limitation; a grouped batch also timed out after writing three completed checkpoints, and the remaining model was rerun alone. All 13 checkpoints completed; no support, estimand, threshold or model changes. Exact original common-frame completeness, wetness, duplicate native mapping and support gates checked. Independent direct Chebyshev distances checked on block-representative tiles and first month for both scenarios at 100 and 1000 km. Figure-ready rows: 3,952 tile-scenario-radius, 1,976 support, 104 model, eight ensemble. 34,824 independent distance comparisons; 1,140 direct stage-2 archived tile score comparisons (max error 9.37e-17 in fractions); 24 rounded published radius/depth values replay within 0.00004661 pp, and four adjacent recovery values within 0.000001 pp. All 15 ZIP hashes verified; 207 internal member hash checks including repeated shared inputs. This is archived-input replay, not permanent public raw-source reproduction.

## Figure and interpretation

Panel a equal-model means, same historical query set; b unconditional historical-reference partition with fixed-depth matches, recovery categories and residual failure; c individual model lower-only minus upper-only contrasts, dashed scenario mean, outline for six exact equal-offset models. All 13 models pass original 100/1000 km adjacent support. Adjacent contrast positive in 11 models and tied in two at high emissions; both scenarios shown, no claim of a stronger asymmetry under higher emissions. PNG at 450 dpi (3262 × 3420), editable SVG; preview visually inspected. Figure 5 stays distinct (local anchors and empirical depth envelopes). No new ecological inference.

## Serialized numeric output SHA256 (checkpoint mode, above environment)

```
bc707dd9f73da8e4f4dbca314ba25c1a45ed20027c3bf1335016d6215489e252  figure4_tile.csv
975a09f6af4479e0dd50e2b95aeae75265c222af1579fadb6c01b93a6c6f5a2d  figure4_support.csv
240d6df642ff69f9dfcaa38f30cb9c3e07997aa7c26d70f6089e62b0c7971572  figure4_model.csv
edcb563bfae9ace66bf64ba4fd012c1e880dc408cc77be0818182f2254c0d619  figure4_ensemble.csv
b051504f7e769710840cc50c3228e0ef215d855c6e95b008840e9ecf821b2fa2  qa.json
```

All three scripts were verified byte-for-byte against the locally executed versions via Git blob hashes. Local companion mina_v08_figure4_replay.zip (SHA256 eb3707b22cec35ba003f31632203a4b01bd1a10dad3a99c5cce6ba67c18a231f; 11 members, ZIP integrity passed) contains figures, executed scripts, numeric tables and QA. Binary figures and derived outputs are supplied separately rather than committed. Numerically equivalent files may serialize differently with other versions; SVG metadata/IDs and PNG rendering may vary. No merge or submission; remaining figures 1–3, supplements, permanent source retrieval and licenses, overlap and author approval open.
