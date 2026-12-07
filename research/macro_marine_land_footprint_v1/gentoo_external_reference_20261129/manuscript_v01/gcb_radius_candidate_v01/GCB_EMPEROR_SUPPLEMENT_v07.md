# Supplement: prespecified emperor penguin adult-attendance check (v0.7)

**Purpose.** This historical association analysis asks whether temperature and salinity carry information about the next annual change in emperor penguin adult attendance conditional on ice-related covariates. It is neither a validation of the CMIP6 analogue estimator nor a test of breeding success, survival, recruitment, causal effects or future abundance. Emperor penguins are ice-breeding; the projected coastal anchor cohort is rock-breeding Pygoscelis. The response, species and exposure estimands differ.

## Methods

The original adult-count and satellite-area workbooks and observation-model code were pinned to LaRue et al. (2024), source repository davidiles/EMPE_Global commit 13f71112da43c1fd082273677757b41c550457ed. The executable response calendar is 2009–2018. Inclusion rules retained the original roster, fixed day-of-year window and source exclusions. Eligibility was fixed before inspecting outcome magnitudes: 27 of 50 original colonies in eight ice regions with complete predeclared physical and fast-ice support and at least eight observed years. There were 111 aerial counts and 272 satellite-area observations; 189 of the 243 potential annual transitions had an observation in both adjacent years. Eighty-three aerial records came from Pointe Géologie.

Calendar-year exposure (2009–2017) predicts positive latent log-attendance growth to the following year. Covariates were ordinary sea-ice concentration (OSI SAF; linear and raw-square terms), near-surface potential temperature and salinity (GLORYS) over the fixed 2–100 km common marine support, and a duration-weighted local 3 km fast-ice fraction from the original native mosaics. The latter is a coarse proxy, not the actual breeding platform or breakup date. Each raw covariate was centered within colony and divided by its pooled within-colony SD; region deletions retained full-cohort scaling. Temperature and salinity SDs were 0.14776 °C and 0.19671 in source salinity units. These annual covariates are not the future DJF analogue metrics. Original environmental support and file hashes were verified, and the rebuilt matrix agreed exactly with the frozen matrix.

The source joint observation likelihood was retained (aerial Poisson–lognormal and satellite Normal with image-quality-specific slope/CV and observation-day adjustment, including source occupancy). The positive log-attendance transition included colony-specific mean growth, centered common-year effects and all fixed covariates. Environmental coefficients had independent Normal(0, SD 0.5) priors. The primary full model, ice-only reference and eight full-model region deletions were fixed before outcome access. Response-blind Gaussian sensitivity and synthetic full-likelihood feasibility checks informed only MCMC length, not model or support. Two longer synthetic checks passed; four original single-axis synthetic fits failed joint numerical criteria, and a high-error synthetic case generated negative Normal satellite areas and was held. These are not estimates of power or error rates. All empirical fits used three chains, 10,000 adaptation steps, 30,000 burn-in steps, 200,000 sampling steps, thinning 20, yielding 30,000 retained draws. Joint numerical criteria were Rhat ≤1.05 for all nonconstant monitored nodes and key ESS ≥400, with successful adaptation and finite draws. See the frozen protocol and empirical execution record for full specifications. No further model search or biological projection was performed.

## Results

All ten fits passed (maximum Rhat across fits 1.01046; minimum key ESS 1512.56). Primary temperature was −0.01602 [−0.15798, 0.12414], Pr(β<0)=0.5875; salinity was −0.05394 [−0.14333, 0.03599], Pr(β<0)=0.8812. Exponentiating the coefficient mean and interval endpoints gives −1.59% [−14.61%, +13.22%] and −5.25% [−13.35%, +3.66%] multiplicative growth effects per within-colony SD; these are not the posterior mean percentage effects or total population changes.

| Omitted region | Temperature mean [95% CrI] | Salinity mean [95% CrI] | Pr(salinity < 0) |
|---|---:|---:|---:|
| None (primary) | -0.016 [-0.158, 0.124] | -0.054 [-0.143, 0.036] | 0.881 |
| Amundsen Sea | 0.020 [-0.121, 0.157] | -0.050 [-0.142, 0.038] | 0.861 |
| Australia | -0.016 [-0.158, 0.123] | -0.031 [-0.119, 0.054] | 0.764 |
| Bellingshausen Sea | -0.082 [-0.241, 0.073] | -0.005 [-0.119, 0.109] | 0.538 |
| Dronning Maud Land | 0.017 [-0.141, 0.174] | -0.068 [-0.167, 0.032] | 0.910 |
| East Indian Ocean | 0.001 [-0.150, 0.151] | -0.048 [-0.141, 0.045] | 0.842 |
| Victoria Oates Land | -0.013 [-0.173, 0.145] | -0.072 [-0.174, 0.029] | 0.919 |
| Weddell Sea | -0.052 [-0.198, 0.094] | -0.079 [-0.177, 0.020] | 0.944 |
| West Indian Ocean | 0.036 [-0.118, 0.183] | -0.050 [-0.144, 0.040] | 0.858 |

The negative salinity tendency persisted in all eight deletions; none of their intervals excluded zero. Deletions share observations and are not independent replicates. Temperature means were negative in four and positive in four deletions. All five marginal primary intervals included zero; high collinearity of the two SIC terms precludes interpreting their separate intervals as evidence of no nonlinear ice effect. Full and ice-only model posterior median observed-discrepancy RMSEs were 2110.49 vs 2097.69 (aerial counts) and 3186.62 vs 3205.54 (satellite area), with replicated-discrepancy tail probabilities 0.675 vs 0.686 and 0.649 vs 0.634. These are in-sample posterior predictive checks, not held-out predictive performance or a test of equivalence. See the complete coefficient table and archived fit summaries. Process SD readback is separately supplied only if verified from the saved summaries; no rerun or reconstructed posterior is implied.

## Interpretation and source controls

This test did not establish a lagged biological association with non-ice covariates beyond the specified ice model; it did not establish absence of biological effects either. Short time series, small within-colony thermal variation, uneven aerial calibration, uncertain reanalysis covariates, annual exposure aggregation, and attendance versus vital rates limit inference. The biological data and model source are distinct from the projected physical analysis. All previous negative ancillary tracking and reproductive findings remain. No new fitted endpoint, alternative season, lag, subset or one-sided significance claim is introduced.

Primary source: LaRue et al. (2024). Advances in remote sensing of emperor penguins: first multi-year time series documenting trends in the global population. Proceedings of the Royal Society B. https://doi.org/10.1098/rspb.2023.2067. Pinned model and data source: https://github.com/davidiles/EMPE_Global/tree/13f71112da43c1fd082273677757b41c550457ed. Source-specific credit and redistribution permissions must be verified before external review or release.

Frozen analysis and receipts: https://github.com/zuizui0223/mina/tree/analysis/emperor-environment-support-20261206/research/emperor_environment_support_20261206/model ; empirical run https://github.com/zuizui0223/mina/actions/runs/47729767048 ; longer synthetic check https://github.com/zuizui0223/mina/actions/runs/47709836553 . Raw observations and fitted latent states are not included in this supplement.
