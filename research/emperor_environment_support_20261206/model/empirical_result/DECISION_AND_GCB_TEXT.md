# Final empirical decision — emperor attendance, 7 December 2026

**Complete; inconclusive non-ice biological association.** Source run [47729767048](https://github.com/zuizui0223/mina/actions/runs/47729767048), frozen execution commit e3c3c7793ec7d11e360c9439298594ecb6d77f15. Original matrix reproduced exactly (maximum absolute difference 0.0); 27 colonies in 8 regions, 111 aerial and 272 satellite records, response years 2009–2018. All ten prespecified fits and the aggregate succeeded. Across all fits maximum Rhat = 1.010459, minimum key ESS = 1512.56. No model/selection changes after unblinding.

## Primary inference

| Term | Posterior mean | 95% credible interval | Pr(beta < 0) |
|---|---:|---:|---:|
| Temperature | -0.01602 | [-0.15798, 0.12414] | 0.5875 |
| Salinity | -0.05394 | [-0.14333, 0.03599] | 0.8812 |

Per within-colony SD (temperature 0.14776 deg C; salinity 0.19671 in source units), exp(beta)-1 corresponds to changes in the positive latent attendance transition of -1.59% [-14.61%, +13.22%] and -5.25% [-13.35%, +3.66%], respectively. These are conditional multiplicative effects, not absolute population changes, breeding success or causal effects. Exponentiated posterior mean is not the posterior mean of the percentage effect.

All eight leave-one-region-out salinity means are negative (range -0.07867 to -0.00513), but all eight intervals overlap zero; the temperature mean is negative in four and positive in four, with all intervals overlapping zero. Deletions share most observations, so eight signs are not eight independent tests. The full model's probability of a negative salinity coefficient is 0.8812, insufficient for a decisive association; no new directional threshold or post-hoc one-sided test.

The in-sample posterior-predictive discrepancy medians and tail probabilities are similar in the full and ice-only models. The observed-discrepancy median aerial RMSE is 2110.49 vs 2097.69, satellite RMSE 3186.62 vs 3205.54; posterior predictive tail probabilities 0.675 vs 0.686 and 0.649 vs 0.634, respectively. These do not establish predictive skill or equivalence; process-variance summaries remain in the original fit artifacts and were not read back in this report. Separate SIC and SIC-squared coefficients have broad overlapping-zero intervals; because they are strongly collinear, these marginal intervals cannot establish absence of a nonlinear ice effect.

## GCB manuscript decision

No biological validation of projected climate novelty or displacement has been established. Keep the physical exposure analysis as its own inference, retain the emperor test as a transparent supplementary empirical check, and do not present the salinity tendency as a supported result or extrapolate it to the rock-breeding species. The existing Adélie public-source search is closed. Do not add new seasons, lags, subsets or response definitions to rescue this result. No new empirical fitting is warranted by this decision.

### Suggested Results text (supplement)

In a prespecified independent check using emperor penguin adult attendance, we estimated associations between previous-calendar-year marine conditions and annual changes in a positive latent attendance index at 27 colonies across eight regions (2009–2018; 111 aerial and 272 satellite observations). Conditional on linear and quadratic sea-ice concentration, a local fast-ice proxy, colony-specific mean growth and shared year effects, neither temperature (posterior mean −0.016, 95% credible interval −0.158 to 0.124) nor salinity (−0.054, −0.143 to 0.036) had an interval excluding zero. All eight leave-one-region-out salinity means were negative, whereas temperature means changed sign, but every regional interval for both predictors included zero. All ten fits passed the fixed numerical criteria. Posterior predictive discrepancies were similar between the full and ice-only reference models.

### Suggested Discussion text

Our projections describe changes in the accessibility of marine environmental conditions, not changes in penguin abundance or reproductive performance. A separate emperor penguin state-space analysis did not establish additional lagged attendance associations with temperature or salinity beyond the ice covariates. The consistently negative but uncertain salinity estimates are hypothesis-generating, not evidence of a demographic response. Short series, small within-colony thermal variation, geographically concentrated aerial calibration, environmental measurement uncertainty and the distinction between attendance and vital rates limit interpretation. Because emperor penguins breed on sea ice, this analysis is not a direct biological validation of exposure projections for rock-breeding species.

### Scope and placement

Keep in supplementary methods/results plus a concise main-text limitation. No new figure required in the main text. Preserve all model coefficients and posterior predictive summaries in fit_readbacks.json and coefficients.csv. Raw source workbooks and fitted latent states are not committed here; original posterior artifacts have finite retention. The proposed manuscript paragraphs are not represented as edits to an unidentified canonical manuscript.
