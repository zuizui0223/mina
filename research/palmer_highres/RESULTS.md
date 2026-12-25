# Palmer native CESM-HR same-trip recovery — completed (2026-12-25)

## Source and replay
- [Climate run 51737638692](https://github.com/zuizui0223/mina/actions/runs/51737638692) success. All 18 files (3 experiments × 2 variables × 3 segments), 60 DJF months per variable/experiment, exact crop; native KMT wet range violations and missing wet SALT values were 0. The −1000 dry sentinel (720 entries/month) was excluded uniformly using KMT, not an outcome-based filter. Artifact 17828988592 independently verified SHA256 0c8075a840b1be39df5725d5b99f0b30a1aeaa54c9d48ba7af4ea679b37da6f3; climate NPZ SHA256 2bb1b13ea68d68478e49f5054a933b9a7455c38301bb4526e0087c5e243eafd0.
- [Scoring run 51737661095](https://github.com/zuizui0223/mina/actions/runs/51737661095) success. Artifact 17830380909 independently verified SHA256 05226dacb86cf1a8a2f574e88869b829524a73f98ac557bd593df83792c80e4f. Independent local replay of the downloaded climate source and same inputs yielded exactly identical parsed summary JSON and byte-identical 220-row CSV. Summary SHA256 da4debee300074b7aa2c405f819cacb24f11edf8a15694440a127cc14182b119.
- Full output in Actions artifact; exact trip-level score CSV, source/scoring code and protocol committed. No timing, tolerance or support threshold changed after seeing outcomes.

## Native cell support
| Site | Reference wet cells | Within 10/20 km | Input trips | >=5 baseline columns |
|---|---:|---:|---:|---:|
| BIS | 678 | 8/28 | 11 | 6 |
| HUM | 797 | 12/39 | 6 | 2 |
| TOR | 787 | 12/40 | 5 | 3 |

All 11 supported excursions opened additional native cells when radius grew. At min 2/5/10 cells, retained trips: ADPE 13/6/2, GEPE 8/5/2. Primary 11 (11 deployments), not all 22. Biscoe within-colony contrast is only 1 Adélie vs 5 gentoo eligible trips, so no species-effect claim.

## Primary local q90, >=5 native cells, deployment medians
Estimates of conditional recovery (percent of initially lost mass) differ from unconditional advantage (percentage points of ALL historical references per extra hour; includes supported zero losses). Ten deeper cycles primary; all cycles secondary.

| Loss class | Species | Loss trips / eligible | Depth recovery % | Radius recovery % | Unconditional depth minus radius pp/h (10 cycles) | All cycles pp/h |
|---|---|---:|---:|---:|---:|---:|
| High only | ADPE | 5/6 | 48.23 | 2.18 | +158.26 [0, 320.81] | +12.95 |
| High only | GEPE | 5/5 | 48.23 | 0.00 | +53.27 [19.56, 53.27] | +5.92 |
| Shared | ADPE | 6/6 | 0.00 | 1.31 | -0.019 [-1.59, 530.88] | -0.019 |
| Shared | GEPE | 5/5 | 0.00 | 2.76 | -0.966 [-1.33, -0.19] | -0.966 |

Intervals are exploratory season-stratified deployment bootstrap, conditional on sampled seasons. High-only direction: ADPE 4 depth wins, 1 radius win, 1 tie; GEPE 5/5 depth wins. Shared: ADPE 2/3/1; GEPE 0/5/0. Median high-only initial loss (all references) ADPE 15.60%, GEPE 11.14%; shared 41.46%, 33.68%. These pooled differences cannot isolate species effects. At BIS both species have median high-only initial loss 11.14%, and median conditional depth recovery 48.23%, with only one supported Adélie excursion. This does not support a species difference in environmental buffering. 
The local half/common q90/common half/1.5× sensitivities keep positive high-only median advantage in both species, as do min-cell thresholds 2 and 10. Leaving out 2024 leaves one Adélie excursion and reverses its high-only direction; no generalizable species ranking is inferred. For gentoo shared loss, common q90 and 1.5× retain negative median advantage, but half-tolerance gives a small positive ten-cycle median, while all-cycle median remains negative. The contrast is tolerance-dependent, not a permanent inability to recover shared losses.

## Ecological advance
The time-cost asymmetry transfers from Signy chinstrap to two Palmer species. Crucially, the realized environmental advantage is conditional on **the kind of displaced conditions**: conditions missing only under high forcing are often accessible at depth, whereas conditions missing under both forcings offer little median vertical recovery and a small horizontal option in this local model. A cheap dive is not automatically profitable — the direction of available opportunity matters. The result connects central-place foraging and optimal diving to climate exposure without assuming prey or energetic gain. GCB-08r9 manuscript remains unchanged; a compact proposed SI/main addition accompanies this result so authors can decide on r10. No unverified claim of a gentoo species advantage.
