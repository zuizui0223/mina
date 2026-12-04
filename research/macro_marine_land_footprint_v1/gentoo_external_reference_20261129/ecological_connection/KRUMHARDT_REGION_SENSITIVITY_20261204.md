# Regional analogue comparison — full aggregate artifact sensitivity audit (2026-12-04)

Follow-up to KRUMHARDT_REGION_RESULT_20261204.md (4d161a5e50e4801640302d03990885f3997839f4). Downloaded artifact 15813123228 from [run 47275661300](https://github.com/zuizui0223/mina/actions/runs/47275661300); actual ZIP SHA256 matches 3403a3b594c998898f753d11206b588291eed1a93bd157c63fdc509305d8842f. All seven manifest-listed files pass SHA256SUMS. Inspected region_summary.csv (288 rows), region_scenario_contrasts.csv (144 rows), region_model.csv (2592 rows), support and receipt. The empty Ross–DML contrast CSV is confirmed. This is a readback of previously computed aggregate values, not an independent CMIP6 rerun. At summary level the five-state partition maximum error is 4.44e-16 at 1000 km and 5.55e-16 at 100 km; SIC-minus-joint gap equals SIC-match/no-T/S plus separate-no-joint to 3.09e-16.

## Prespecified sensitivity, all-coast cohort inside fixed boxes
Range over 3 matching multipliers (0.5/1/2) × 3 aggregate weighting schemes (tile_model/block_model/tile_institution). All values in percentage points except availability and conditional loss (percent). End-century 2081–2100.

| Region | SIC minus joint, SSP585 | Conditional fraction of SIC matches lost, SSP585 (%) | Joint SSP585 minus SSP245 | Compound unmatched SSP585 minus SSP245 | Minimal unique warm/fresh SSP585 minus SSP245 |
|---|---:|---:|---:|---:|---:|
| AP | 27.92–72.06 | 28.22–74.27 | −22.09 to −14.06 | +10.55 to +21.04 | +9.05 to +14.21 |
| Ross | 57.29–73.54 | 63.06–89.65 | −36.39 to −12.72 | +23.81 to +28.75 | +7.89 to +14.69 |
| Terre Adelie | 70.95–77.35 | 72.85–90.69 | −35.16 to −8.02 | +23.07 to +35.45 | +3.45 to +18.25 |
| AmBel | 64.54–75.44 | 68.63–89.11 | −35.95 to −19.94 | +23.96 to +32.63 | +9.86 to +15.10 |
| Prydz | 41.43–72.36 | 44.58–83.33 | −28.62 to −15.62 | +15.93 to +26.38 | +4.17 to +15.13 |

Conditional loss = (SIC-only availability − joint availability)/SIC-only availability, calculated on aggregate fractions, not a mean of individual conditional fractions. The lack of a T/S analogue (despite SIC match) accounts for a greater fraction than separate-but-not-joint matching in every one of the 45 settings. The three reported scenario contrast directions are invariant across these 45 summaries; these are correlated sensitivities, not 45 independent tests. The reported ranges are sensitivity envelopes, not confidence intervals.

## Ross in a breeding-relevant distance budget
Standard threshold, tile-model average, high emissions at century end:
| Cohort | Radius | SIC only (%) | SST+SSS (%) | Joint (%) |
|---|---:|---:|---:|---:|
| All 115 anchors | 100 km | 67.80 | 3.66 | 2.50 |
| All 115 anchors | 1000 km | 84.27 | 22.60 | 18.17 |
| 14 recorded anchors | 100 km | 71.97 | 4.12 | 2.78 |
| 14 recorded anchors | 1000 km | 86.04 | 21.34 | 16.42 |

Across the nine settings, Ross all-coast 100-km joint availability is 0.57–8.11%, compared to 8.42–33.55% at 1000 km. Recorded anchors: 0.72–9.39% at 100 km and 7.24–32.02% at 1000 km. All-coast SIC-minus-joint gap 57.29–73.54 pp at 1000 km; recorded 58.96–74.68 pp. Among the gap, absence of T/S despite a SIC match contributes 91.52–96.47% (all) and 91.21–96.68% (recorded) over the nine settings. This is a partition of the matching diagnostic, not causal attribution or a physiological tolerance estimate.

At standard threshold, equal-institution weight gives Ross all-coast joint SSP585 minus SSP245 −25.89 pp, negative in 15/16 institutions; compound unmatched +28.75 pp, positive in 16/16. This is an institutional weighting robustness diagnostic, not an independence correction. Recorded Ross has 14 anchors in three original blocks; AP has 52 in five blocks. Terre Adelie recorded only one anchor, and AmBel/Prydz none. DML and Weddell absent in these exact boxes. The frozen Ross–DML regional contrast is unevaluable and must not be silently replaced.

## Decision
The standard-threshold regional result is robust to the specified aggregate sensitivity checks and can enter the internal GCB review package as a physical-exposure result. Recommended focal comparison: Ross SIC-only versus joint at 100 and 1000 km, explicitly distinguishing the local geometric budget from actual penguin accessibility. Include five-region context and unsupported boxes. Do not treat nested matching decline as a discovery by itself: emphasize magnitude, dominant partition, emissions contrast, and distance dependence. The Krumhardt study includes ecosystem models, so frame as complementary, not an oversight or refutation. No biological refugium or population prediction. The phenology bridge remains held; no manuscript submission or frozen manuscript/main-branch changes.
