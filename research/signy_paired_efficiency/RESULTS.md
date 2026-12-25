# Paired recovery per extra hour in the same Signy excursions

[Protocol](PROTOCOL.md) · [Regional successful workflow 50599835913](https://github.com/zuizui0223/mina/actions/runs/50599835913) · [Signy anchor successful workflow 50600243736](https://github.com/zuizui0223/mina/actions/runs/50600243736) · [Regional full results](results/region_all.json) · [Local full results](results/anchor_all.json) · [Raw support diagnostic](results/raw_support.json)

## Outcome and interpretation

Both Actions jobs verified 325 BAS inputs and replayed the original 23 chinstrap excursions from 19 deployments and 3 seasons (same exact 10-cycle and radius cost medians). They evaluated the original 13 CMIP6 models with the same 25% increments in the measured tenth-deepest cycle depth and trip radius. Climate opportunity used the fixed 100 km historical reference at each site, same reference mass and scenario mismatch group for both alternatives. No individual identifiers or locations are archived.

**Support gate failed for population-level inference.** Only 2 of 23 primary chinstrap excursions (2 deployments, one season) had eligible climate geometry in the regional comparison, and only 2 at the actual Signy Gourlay Point anchor. The single Adélie excursion supported 2 regional tiles, but no local anchor comparison. A ≥3-native-column rule retained 2 regional and 1 local chinstrap excursions; the secondary ≥1-native-column rule did not add primary trips. The median number of regional supported tiles was 58.5 across the two. We did not use confidence intervals or a significance test on two deployments (minimum 6 and 2 seasons frozen before analysis). The descriptive results must not be extrapolated to all 23 excursions.

## Same-trip descriptive results

Conditional recovery percent of that baseline missing group, and recovery percentage points / additional hour, estimated independently for each trip and then summarized as deployment medians. The primary time denominator for depth is 10 changed dive cycles, including post-dive recovery; radius uses same-trip radial movement speed.

| Domain | Baseline missing group | Depth recovery (%) | Radius recovery (%) | Depth (pp/h) | Radius (pp/h) | Paired difference (pp/h) |
|---|---|---:|---:|---:|---:|---:|
| 90 regional breeding tiles, common support | High only | 33.51 | 8.80 | 413.45 | 1.60 | 411.84 |
| 90 regional breeding tiles, common support | Both scenarios | 2.85 | 2.86 | 38.18 | 0.49 | 37.69 |
| Gourlay Point, actual Signy site | High only | 35.26 | 7.10 | 459.69 | 1.11 | 458.57 |
| Gourlay Point, actual Signy site | Both scenarios | 1.39 | 0.00 | 19.15 | 0.00 | 19.15 |

A quotient can exceed 100 pp/h because a one-off increment takes only minutes; this is not a prediction that recovery grows linearly through an hour or that >100% can be recovered. The estimates concern physical analogue access and do not incorporate food availability or ingestion.

For regional high-only loss both deployments had greater efficiency for depth; for shared loss both also favored depth for 10 cycles. At the anchor both favored depth for high-only loss; shared loss had one depth win and one tie. If all eligible cycles incur the extra depth cost, the regional high-only difference is 4.90 pp/h, shared difference +0.051 pp/h (one win, one loss). At the anchor high-only difference 5.63 pp/h, shared +0.261 pp/h (one win, one tie). These illustrate how repeated descents accumulate costs. Primary regional leave-one-model-out difference high-only 391.78–451.91 pp/h; shared 12.35–55.66 pp/h. Leave-one-season-out cannot establish replication because primary supported trips come from only one season. Across timing/surface/GPS sensitivity analyses, regional and local support was at most four chinstrap excursions. The outcome therefore remains descriptive.

## Why only two trips?

Outcome-free geometry audit, using both independently checksum-verified archive files and the preserved mask, considered all 108 original candidate tiles (an upper bound on the 90 after the model gate). The minimum radius containing five eligible archived raw columns anywhere in these 108 tiles is 27.32 km; median threshold 34.27 km, maximum 64.28 km. At Gourlay Point the threshold is 29.68 km. The actual 23-excursion deployment-weighted median radius was 14.31 km (IQR 11.25–19.89 km). No candidate tile has five raw columns at 14.31 or 19.89 km; at Gourlay Point there is exactly one raw column at each of these radii. Even before native-grid and wetness checks, the evidence cannot resolve typical short-trip horizontal expansion with adequate support. A cell counted at multiple raw sample centres is not an independent native cell. Using fewer cells would artificially conflate lack of spatial resolution with zero recovery in the horizontal strategy.

## Provenance and consequence for GCB

Region artifact sha256 7a8f37f4adfa5430cad4ee414f52b4ea3c6f3c0660ed521e0653ca6873359466; anchor artifact sha256 e1d5f0401c10f47c3365380897ca580d754f7cb8896affd15f617d005114e8c0; both ZIPs independently verified after download. First local run 50599974114 failed because three separate local ZIPs were absent from the preserved B.8 manifest. The second used the same checked regional fields for FGOALS-g3, MPI-ESM1-2-LR and CIESM after confirming exact 100 km raw-column coverage and wet coverage at the actual anchor, and completed. This does not alter the scoring rules. The raw-support diagnostic was replayed locally against the checksummed archive files, with script [raw_support.py](raw_support.py).

The time-budget evidence from 23 excursions remains valuable in its own right. Same-trip physical opportunity per time is calculable for two excursions and favors depth descriptively, but the regional and local analyses do not meet the frozen sample-size gate. Keep GCB-08r3 unchanged until deciding how to present the limited support and time-budget result. A finer-grid future-state ocean product or rigorously validated downscaling capable of resolving approximately 10–20 km foraging radii would be necessary to test this comparison across typical short excursions. Do not relax the gate or treat genuinely unresolved radius gains as zero. No additional raw animal data are archived.
