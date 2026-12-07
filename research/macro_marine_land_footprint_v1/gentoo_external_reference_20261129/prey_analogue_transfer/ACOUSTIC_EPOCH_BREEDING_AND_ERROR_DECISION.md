# Acoustic survey epochs: breeding coverage and redistribution sensitivity
2026-12-07. Final disposition of the bounded exact-epoch audit and a separate deterministic sensitivity of the already archived acoustic estimates. No previous biological fit rerun; GCB and earlier manuscripts unchanged.

## Direct regional breeding support: HOLD
Frozen protocol ACOUSTIC_EPOCH_BREEDING_SUPPORT_PROTOCOL.md, successful run 47829734147/job 146665167742. Original MAPPPD sites and observation blobs verified at 88c73a507e0921b2541c218c71eaf16721bc6502. All 729 sites south of 60S; South Shetland 144, South Orkney 96; South Georgia and South Sandwich outside source domain. Among matched site/species units in Nov–Dec 1999 vs Nov–Dec 2018, requiring one quantitative nonnegative nest record per endpoint, same known vantage and calendar month, accuracy 1–2: ADPE 0/0, CHPE 0/0, GEPE 1/0 (Shetland/Orkney). Jan–Feb 2000 vs Jan–Feb 2019: zero for all six species/region combinations. Broader annual records alone cannot establish stage or measurement comparability. No counts summarized, no fit, no inference of prey-driven redistribution. Even adequate named-region counts would not identify actual colony foraging domains. Bird Island BAS records extend coverage locally beyond 60S but not complete matched regional censuses; no substitute endpoint or additional geographic rescue attempted.

## Deterministic sensitivity of seven-stratum biomass accounting
ACOUSTIC_REGIONAL_ERROR_BOUNDS_READBACK.json and acoustic_regional_error_bounds.mjs use exact previously archived table-arithmetic blob e3b7223970a2890033064dd5b43d9f0bdd13d7f1, without re-estimating biomass or selecting strata. Day-only estimates (2000 vs 2018–19) primary; all-hour 2019 estimates same previous sensitivity. Let each endpoint estimate independently vary by a hypothetical relative bound epsilon, with nonnegative values. For each stratum difference d=b−a, the exact interval is [d−epsilon(a+b),d+epsilon(a+b)]. Thus |d|/(a+b) is the critical relative error for losing a strict sign. This is deterministic stress testing of rounded published point estimates, not a probabilistic measurement model, confidence interval, or empirically calibrated bound. No assumption that 20% is the actual observation error.

| Quantity | Day-only | All-hour sensitivity |
|---|---:|---:|
| Aggregate change point estimate | +9.96% | +3.84% |
| Critical bound losing aggregate positive sign | 4.74% | 1.89% |
| Four island-labelled strata sum change | −52.06% | −54.61% |
| Critical bound losing four-stratum negative sign | 35.19% | 37.56% |
| Strict signs surviving 20% error box | 3 increases / 3 decreases | 3 / 3 |
| Critical bound losing guaranteed coexistence of an increase and decrease | 68.02% | 60.81% |
| Original replacement share C/BC | 81.05% | 93.26% |
| Critical bound losing guaranteed C/BC > 0.5 | 7.70% | 10.56% |
| Worst-case replacement share at 20% | 25.26% | 29.77% |

Exact lower bound on C/BC: G=sum positive differences, L=sum absolute negative differences. For a box of differences, G/L is monotone in each difference (when defined). The minimum of 2min(G,L)/(G+L) lies at one of the all-lower/all-upper difference corners, which attain min G/max L or max G/min L respectively. The numerical threshold is found by monotone bisection of this lower bound. No independence of observed survey errors or statistical significance asserted.

Interpretation amendment: the point estimates indicate strong spatial heterogeneity. The sign heterogeneity is more resistant to bounded perturbations than aggregate increase. The previous 81% replacement share is NOT a robust estimate of dominance under sizeable uncalibrated error; qualify it explicitly as point-estimate arithmetic. This sensitivity supports reporting redistribution separately from quantity; does not establish physical movements, true population trends or demographic mechanisms. Survey-specific uncertainty, including stratum covariance, remains necessary for probabilistic inference.

## Ecological integration and stopping rule
Krafft et al. (2025) DOI 10.1093/icesjms/fsaf158 already compared contemporaneous South Orkney krill and whale surveys: spatial association near shelf break, no clear annual abundance association, increasing fin whale density despite no monotonic krill biomass trend. This is relevant prior art, not a new analysis or a penguin result. Current evidence therefore distinguishes observed resource quantity, resource spatial distribution and realized predator use. The missing predator/colony link cannot be repaired by a region label or relaxed dates. Keep previous source holds; the next genuinely informative empirical input is original spatially resolved repeated nearshore prey surveys plus corresponding colony/stage predator observations. No further retrospective correlation search on the same incomplete source, no email submitted, no manuscript merge.
