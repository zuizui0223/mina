# Complete warming analysis — 39/39 cases

The two exact-source SSP126 repairs succeeded in [run 51754374692](https://github.com/zuizui0223/mina/actions/runs/51754374692). SHA256 of the original aggregate and each retry verified, as were the retry per-file checksums. All 39 cases score on the same original 38 tiles (39,976 scored tile-method-window rows; 1,862 warming-not-reached rows, not scored as zero). No support holds.

| SSP | 2081–2100 global warming | Near-30-m loss | Residual at 100 m | Fraction of loss recovered |
|---|---:|---:|---:|---:|
| SSP126 | 2.186°C | 29.48% | 8.97% | 69.58% |
| SSP245 | 3.244°C | 44.81% | 14.20% | 68.31% |
| SSP585 | 5.363°C | 71.17% | 29.53% | 58.51% |

All 13 models, original 38 tiles, 100-km radius, SD1. This supersedes the previous 11-model calendar estimates but not the 10-model all-warming-level contrast (unchanged: 6.29% and 16.40% residual at 3°C and 4°C, recovery fractions 82.02% and 70.80%). At 3°C → 4°C residual also increases with half tolerance (22.17→33.81%), double tolerance (0→0.92%) and absolute T/S tolerance (49.09→55.61%).

Observations: WOA23 evaluation used a 37-tile subset of the 38-tile projection domain, with model T/S interpolated to WOA standard depths (not the reverse); 4,747 model-cell–depth pairs and all 13 models. Earlier wording in WARMING_LEVEL_RESULTS regarding interpolation direction is corrected here. Low-error five-model sensitivity remains descriptive, not a prespecified exclusion.

The regional fair cap extension sensitivity at late century (depth +25% vs radius +25%, all 13 models) is 1.16 vs 4.12 pp in SSP126; 1.48 vs 3.90 in SSP245; 2.37 vs 4.14 in SSP585. It is distinct from deployment-specific limits and time-normalised recovery; vertical superiority is conditional on geometry.

Complete derived summary CSVs are in warming_review/complete; reproduction script and GCB-08r10 manuscript build are on [review/gcb-08-r10-warming](https://github.com/zuizui0223/mina/tree/review/gcb-08-r10-warming). No r9 source package was overwritten.
