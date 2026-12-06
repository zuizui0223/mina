# Next biological model: scoped contract review

Reviewed on 6 December 2026. This is a code/methods review; no biological model was fitted and no abundance or colony-area magnitudes were inspected.

## Decision

**Missing archived joint posterior draws do not require stopping the project or contacting the authors before proceeding.** The public observation inputs and the original likelihood are available. The defensible next action is a minimal executable runner that jointly refits the observation and population-state model with a small, prespecified environmental extension. This is a new model fit, not reproduction of the authors' already fitted posterior. Regressing published annual medians as independent observed counts is not a substitute.

The reported 30-colony, eight-region physical/actual-observation panel and 206 directly observed adjacent-year pairs are structural support counts. They are not 206 independent demographic population-growth measurements. The supplied environmental full-rank/low-VIF diagnostic establishes useful design support but does not establish that biological effect sizes will be identifiable.

## Exact original model components to retain

Pinned author revision: [`13f71112da43c1fd082273677757b41c550457ed`](https://github.com/davidiles/EMPE_Global/tree/13f71112da43c1fd082273677757b41c550457ed).

| Component | Original implementation | Consequence for the extension |
|---|---|---|
| Calendar and selection | `script1_PrepareData.R`: 2009–2018; source DOY 244–334; adults only for aerial observations; nonmissing values; source roster; satellite `remove` exclusion and late apparent-absence exclusion | Reuse the audited selection and identifiers. Do not replace missing years with observed values. Retain the recorded calendar sensitivity rather than silently changing original rules. |
| Positive latent trajectory | `log_X[s,t+1] ~ Normal(log_X[s,t] + r_mean[s], process variance)` with hierarchical colony-specific average growth | Add the fixed exposure covariates inside this transition, preserving temporal uncertainty and colony differences. |
| Occupancy | `z_occ[s,t] ~ Bernoulli(prob_occ)` independently across site-years; `N[s,t] = exp(log_X[s,t]) * z_occ[s,t]` | Zero occupancy is distinct from low positive abundance. `log(N[t+1]/N[t])` is undefined at zero and cannot be repaired by an arbitrary pseudocount. |
| Aerial observation | Poisson counts with lognormal observation variation and shared day-of-season adjustment | Retain both stochastic levels and the survey-date offset. Aerial counts are not exact seasonal indices. |
| Satellite observation | Normal likelihood for colony area, with image-quality-specific proportional slope and CV, and the shared day-of-season effect | Keep the area-to-index calibration and image-quality uncertainty. Colony area is not a direct adult count. |

The original fitting call and `save(out, ...)` in `script2_FitModel.R` are commented out. Normal execution proceeds to `load("output/fitted_model.RData")`, while that file is absent from the pinned, untruncated repository tree. The runner therefore needs to call the fitting engine explicitly. It should reuse the audited preparation/likelihood, not execute the plotting-heavy author script unchanged. No additional external permission is required for this ordinary analysis of public data.

## Minimal environmental extension to freeze before fitting

A suitable primary estimand is **the association of a colony's prior-season marine conditions with the following year's positive latent adult attendance index**, conditional on the observation model. For example:

\[
\log X_{s,t+1}\sim\mathrm{Normal}\!\left(\log X_{s,t}+\mu_s+\gamma_t+\beta_I I'_{s,t}+\beta_F F'_{s,t}+\beta_T T'_{s,t}+\beta_S S'_{s,t},\sigma^2\right).
\]

This is an illustrative contract skeleton, not an already selected/fitted result. Before execution, record the final seasonal window, annual fast-ice metric, within-colony centering/scaling, fixed exposure year `t`, and exact nuisance structure. Retain colony average-growth effects; account for common annual/regional shocks with one specified structure and use the already planned region-exclusion verification. Do not launch a search across windows, nonlinear forms, lag lengths or temperature/salinity subsets after seeing abundance coefficients. If common-year controls are included, check rank against that actual design rather than only the environmental columns in isolation.

- **Calendar:** use 2009–2017 exposure years for transitions ending in 2010–2018. This matches the original model period and avoids fabricating 2018 breeding-season fast ice after the public original fast-ice series ends in February 2018.
- **Two nested models are sufficient:** an ice baseline with the chosen fast-ice and ordinary-sea-ice terms, and the same model plus the prespecified temperature and salinity terms. Report all fitted coefficients and uncertainty, not only variables that pass a significance criterion. Added predictive value and an estimated association answer different questions and should be reported separately if both are assessed.
- **Temporal uncertainty:** jointly estimate latent states and observation parameters; retain joint posterior draws of the states and environmental coefficients. All observed records in eligible colonies may inform the measurement model, including years without an immediately adjacent observed year. Mark such states as model inferred; they do not increase the count of directly observed annual pairs. Any secondary restriction to directly observed transitions must be declared in advance.
- **Priors and computation:** retain the author's nuisance priors for a faithful baseline or explicitly document a fixed regularization change; choose proper environmental priors before fitting. Implement initialization and sampling explicitly. Check chain convergence, effective samples, and predictive discrepancies separately for aerial and satellite observations. These are the necessary fit checks, not a new long sequence of source-access gates.
- **Small SST variation:** the supplied April–November within-colony SST SD of about 0.037°C is a narrow observed range. A coefficient per standardized SD can be estimated in principle, but it does not authorize an effect per 1°C extrapolated far beyond the design or a future warming projection. Low VIF does not remove this range limitation.

If the final fast-ice feature has little temporal variation or is redundant with the selected SIC/year structure, report the resulting weak identification. Do not replace it with a more favorable season or radius after looking at biological results. There is no need for an arbitrary additional “number of zeros” gate before an otherwise valid primary attendance model.

## Occupancy and the breeding-substrate claim

An environmental term in `log_X` tests variation in the positive latent attendance trajectory. It does **not** by itself test the mechanism in which fast-ice loss makes a colony temporarily unoccupied. The original model treats that occupancy process separately and has a single shared occupancy probability.

For the immediate authorized question, retaining the original occupancy model and explicitly limiting the claim to attendance variation is sufficient. A claim specifically about same-season breeding-substrate loss would require a prespecified contemporaneous fast-ice term in the occupancy process, with its uncertainty carried forward; sparse events may make that coefficient uninformative. That is a distinct endpoint, not a reason to relabel a positive-index growth slope as a substrate-failure effect. Do not attach 2018 fast-ice covariates that the source does not contain.

The original measurement model adjusts for a shared within-season date effect, but it does not identify survival, immigration/emigration, breeding propensity, foraging absences and breeding failure separately. Environmental effects on the timing of attendance can still contribute to an estimated index association. The interpretation must remain **an association with the seasonal adult attendance index**.

## Biological claims that this panel cannot establish

- An effect on the following year's adult attendance is not an effect on fledging success, chick production or per-pair reproduction. New fledglings do not become adult breeders in the immediately following year; emperor recruitment is age structured. A one-year association cannot be described as a direct reproduction-to-recruitment pathway.
- Local changes may reflect survival, temporary nonbreeding/foraging absence or redistribution among colonies. These mechanisms are not separated by this count-and-area panel.
- The emperor panel alone does not test a species-by-breeding-substrate interaction. Adding a noncomparable single-site Adélie reproductive series does not identify a substrate effect: species, geography, breeding season and response definition would be confounded. The broader substrate contrast remains a hypothesis motivating the study.
- Neither a supported association nor a successful region-exclusion check alone justifies causal climate attribution or CMIP6 forecasts of population size. The present analysis can answer whether within-colony marine conditions provide an association beyond the specified ice baseline.

## Sources actually inspected

- [Author preprocessing](https://github.com/davidiles/EMPE_Global/blob/13f71112da43c1fd082273677757b41c550457ed/analysis/script1_PrepareData.R), SHA256 `59e60a195b81e9efd28e44222fd37bb426d4389ecf158633eefaa6450231b661`.
- [Author JAGS likelihood and process](https://github.com/davidiles/EMPE_Global/blob/13f71112da43c1fd082273677757b41c550457ed/analysis/EMPE_model_empirical.jags), SHA256 `07e4ca1428ffd1f925f90016b6c4ee0308e69f6019a13a445413e65aab1b5939`.
- [Author fit runner](https://github.com/davidiles/EMPE_Global/blob/13f71112da43c1fd082273677757b41c550457ed/analysis/script2_FitModel.R), SHA256 `d83a981228ec9e38198301e74f9cf850f8f88a1a27638552a0d17a1ae476b532`.
- [LaRue et al. 2024 methods and interpretation](https://pmc.ncbi.nlm.nih.gov/articles/PMC10932703/): seasonal adult presence and temporary occupancy are distinct from breeding success.
- [Jenouvrier et al. 2022, demographic-stage formulation](https://pmc.ncbi.nlm.nih.gov/articles/PMC9303565/): prebreeders, breeders and nonbreeders, survival, reproduction and return/mating are separate demographic transitions. This supports the interpretation limit; no new demographic parameter is estimated here.

Public source abstracts contain existing published aggregate results; these were not used to choose the proposed model or eligibility. No new focal abundance values or associations were opened in this review.
