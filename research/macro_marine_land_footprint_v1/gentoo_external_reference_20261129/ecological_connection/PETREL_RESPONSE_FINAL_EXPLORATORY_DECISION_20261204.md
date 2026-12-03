# Petrel radial-response exploratory decision — 2026-12-04
The original three-axis observation-supported analysis remains FIXED_ENV_SUPPORT_HOLD for both products (runs 47143314419, 47144055342). The support decomposition (47193178878; serialization failure only, then successful 47193704790) isolated historical salinity observation weight as the limiting mask. At 100/300 km OSI ice-only, all-valid EN4 and temperature-observed common cells were 24/218; both-observed and salinity-observed were 0/16. NSIDC corresponding counts 22/219 and 0/21. Temperature-observed EN4 remains objective-analysis estimates, not direct measurements at each cell.

## Successful secondary results
Sources: [47193704790](https://github.com/zuizui0223/mina/actions/runs/47193704790), jobs 144565858175 (NSIDC), 144565858711 (OSI); [47193945561](https://github.com/zuizui0223/mina/actions/runs/47193945561) both products. Exact 321-track roster; December F1 6, M1 7, CR 5 distinct eligible seasons, 9 years overall. Equal year; response median log(1+deployment offshore radial Q90 in km). Track identity not independently verified bird identity. Two ice products share GPS/EN4, not independent populations. Three-axis all-valid EN4 is background-dependent; two-axis selected on physical feasibility before response readback. All are exploratory.

| endpoint | F1 OSI / NSIDC | M1 OSI / NSIDC | CR OSI / NSIDC |
|---|---|---|---|
| 2-axis local mismatch Spearman rho | .771/.657 | .750/.464 | .500/.500 |
| 2-axis OLS slope | .3482/.1679 | .3603/.1437 | .1307/.0653 |
| 2-axis LOYO slope range OSI | .2616 to .4394 | .2776 to .4634 | .0443 to .1979 |
| 2-axis LOYO slope range NSIDC | .1072 to .4343 | .0785 to .1837 | .0035 to .0857 |
| 2-axis restricted-radius shift rho | .886/.886 | .714/.714 | .200/.200 |
| 2-axis restricted-radius shift LOYO positive | 6/6, 6/6 | 7/7, 7/7 | 4/5, 4/5 |
| 2-axis fixed-12-point local mismatch LOYO positive | 6/6, 6/6 | 7/7, 7/7 | 4/5, 4/5 |
| 3-axis all-valid local mismatch slope | .1565/.1401 | .2213/.1902 | .0865/.0753 |
| signed SIC slope (per pp) | .0019/.0020 | .0082/.0077 | .0016/.0015 |
| signed near-surface temperature slope (per C) | -.8164/-.8193 | -1.1733/-1.1560 | -.5185/-.5094 |
| signed temperature rho | -.657/-.657 | -.964/-.964 | -.600/-.600 |

All primary two-axis marginal LOYO slopes positive; fixed-12 and Q50 results robust only for incubation categories across products. Signed temperature slope negative in every year-deletion fit for all three categories and both products. Hourly offshore fix count is positively related to mismatch for all panels; fixed 12 points controls point count, not full trip duration, deployment duration or monthly composition. CR differs descriptively in annual Q90 (27.5–38.3 km vs F1 182.7–370.9, M1 91.9–264.3), but the same years shared by all three categories are only 2019, 2021, 2023. No formal stage interaction or evidence of constraint mechanism.

## Additional post-outcome diagnostic using exact aggregate log outputs
Read annual two-axis environmental summaries and annual behavior from the two successful jobs. For each stage/product and omitted year, fit an intercept and ridge regression on remaining years, center/scale covariates with training population SD, center response, penalty lambda=1 on sum of squared standardized coefficients (minimize SSE + lambda*sum(b^2)); no tuning. Report mean absolute error (MAE) on log(1+Q90) scale. These are small-sample internal year-deletion diagnostics, not a prospective prediction gate, p-values or a claim of unique causal mechanism. All models compared on same stage/year support.

| product/stage | intercept | year | signed T | SIC | mismatch | restricted shift | T+mismatch | T+shift | T+year | T+year+mismatch |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| OSI F1 | .2616 | .1856 | .1968 | .3281 | .1985 | .1372 | .2116 | .1612 | .1745 | .1791 |
| OSI M1 | .2902 | .2403 | .1313 | .3635 | .2329 | .2316 | .1492 | .1532 | .1742 | .1971 |
| OSI CR | .1242 | .1549 | .0812 | .1530 | .1340 | .1791 | .1009 | .1195 | .0753 | .0971 |
| NSIDC F1 | .2616 | .1856 | .1956 | .3293 | .3224 | .1464 | .2971 | .1690 | .1730 | .2454 |
| NSIDC M1 | .2902 | .2403 | .1339 | .3565 | .2905 | .2412 | .1728 | .1591 | .1771 | .2196 |
| NSIDC CR | .1242 | .1549 | .0805 | .1497 | .1447 | .1712 | .0826 | .1109 | .0771 | .1072 |

Adding local mismatch to signed temperature worsens held-year MAE in 6/6 comparisons, including after adding year to baseline and for fixed-12 response. Adding restricted shift improves signed T in F1 only (2/6, same birds and alternative ice source). The capped shift integrates distances and no-match fraction; not actual displacement or energetic cost. Temperature alone is a strong competing explanation; do not claim multi-variable index outperforms temperature or that historical climates are being tracked. All observed associations are concurrent, non-causal, and potentially confounded by year and tracking duration. No new thresholds or model search on these data.

## Decision
Close bounded Petrel exploration. Retain evidence of local radial-use association with signed temperature and two-axis mismatch, not proof of future climate-analogue impacts. Any manuscript mention must be ancillary, explicitly exploratory, alongside the failed primary environmental support, mixed earlier tracking and Humble reproduction results. No validated three-axis link; no GCB population, foraging success, movement cost or stage-specific mechanism claim. The female-incubation capped-distance result is hypothesis-generating only; independent regional validation must use different GPS population and a fixed prior analysis plan. Existing GCB/DDI drafts unchanged.
