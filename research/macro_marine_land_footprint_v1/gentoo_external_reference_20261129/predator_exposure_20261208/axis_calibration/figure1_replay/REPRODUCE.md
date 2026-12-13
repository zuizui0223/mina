# Figure 1: three-axis surface analogue loss replay (13 December 2026)

Scope: archived-input replay, no new ecological estimand. The original 1,346 coastal tiles, 33,711 common marine centres, 27 CMIP6 models from 16 institutions, original equal tile/model and centre/month weights, same-month historical DJF reference and 1,000-km target radius are unchanged. The historical split compares 1995–2004 against 2005–2014 (10-year averages), not an independent equal-duration validation of the future 20-year comparisons. Future mid/late periods are 2041–2060 and 2081–2100; historical reference for future comparisons is 1995–2014. Tolerance is 0.5, 1 or 2 times the original model-specific pooled historical annual SD.

## Inputs and execution

Use the 54 hash-pinned model archives in `input_manifest.csv` (same as `thermohaline_geometry/figure2_replay/input_manifest.csv`), plus `regional_frame.zip` (artifact 15169338322, SHA256 13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060). Name the FGOALS-g3 surface ZIP `original_surface_geometry.zip`, all other surface ZIPs `surface-MODEL.zip`, and all historical variance ZIPs `annual-MODEL.zip`. Download only with repository access: `gh api repos/zuizui0223/mina/actions/artifacts/ARTIFACT_ID/zip > FILE.zip`. Do not substitute other members or bypass access controls. Artifacts are temporary; if expired, reconstruct from the pinned source workflow and verify exact values before use. No raw climate inputs redistributed here.

Actual environment: Python 3.13.5; numpy 2.3.5; pandas 2.2.3; scipy 1.17.0; pyproj 3.7.2; numba 0.65.1; matplotlib 3.10.8. Copy the committed Figure 1 scripts/manifest to a writable `mina_v08_fig1` directory; place the independently replayed Figure 2 `figure2_tile.csv.gz` in a sibling `mina_v08_fig2` directory (the aggregator intentionally checks this original overlap). From `mina_v08_fig1`:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python score_fig1.py /absolute/path/to/archives geometry
# Geometry must exist before launching parallel workers.
tail -n +2 input_manifest.csv | cut -d, -f1 | xargs -P 4 -n 1 python score_fig1.py /absolute/path/to/archives
python aggregate_fig1.py
python render_fig1.py
```

Each model writes its own checkpoint. An initial short timeout and unavailable streaming invocation were addressed by using compiled exact distance minima and bounded parallel model checkpoints. The compiled loop was compared to the original vectorized NumPy scorer for all 20,190 FGOALS-g3 rows, exactly equal. No fastmath or changed tolerances. The NumPy baseline checkpoint (`FGOALS_reference.csv.gz`) is provided in the companion; the aggregator checks it if present, otherwise reports that comparison as null. To independently rerun the NumPy baseline, replace the line `dm=minima(x,y,tol);mins=dm[:,:3];jm=dm[:,3]` in a separate copy with `dif=np.abs(x[:,None,:]-y[None,:,:])/tol; mins=dif.min(axis=1); jm=dif.max(axis=2).min(axis=1)` and run FGOALS-g3 only. The compiled scorer checks 402,680 direct raw-centre minima at block-representative tiles for each period; these include scalar and joint minima, not independent climate observations.

## Result checks

545,130 tile-model-period-scale rows, 405 model means, 15 equal-model ensemble rows. All 55 distinct archive ZIP pins checked; 243 model archive internal-member checks (shared geometry checks not included). Figure 2 overlap: 218,052 values across both late scenarios (scalar union, joint-only and total joint loss), maximum absolute error 9.992007221626409e-16 in fractions. Twelve rounded original summary values replayed within 0.004206 percentage points. Late joint loss increased in 27/27 models; joint-only in 23/27. All partition and tolerance nesting checks passed. Figure panels: (a) full unconditional partition with total loss labels, (b) mid/late joint-loss tolerance sensitivity, (c) paired model contrasts of total versus joint-only loss, dashed equal-model means. PNG 450 dpi and SVG visually inspected. No claim of independent biological response, altered covariance or physiological tolerance. Same models used by Figure 2, so the agreement is numerical replay, not independent replication.

Output SHA256 (actual environment; exact serialization may vary by version):
2f73868865f3d8ba98fa1eb45c5d703ac0ea0a0f0dda4771223688ed5b02fe13  figure1_ensemble.csv
08b5530c185f617de6d9dd0b44b42fceffd61601937bb4dabafab7e48bdb8325  figure1_model.csv
9f8ded3fef353a1b878b302f08b49f2ed530238fc804def102a2f1cff0c65e0e  figure1_tile.csv.gz
b806fe8954cf826411565239d416c72d0d437c70cec3301f9ccb33235917eae1  qa.json
