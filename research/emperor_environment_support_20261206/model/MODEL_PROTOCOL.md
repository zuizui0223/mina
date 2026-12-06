# Frozen biological model contract: emperor penguin adult attendance

Contract: `emperor_lagged_attendance_v1`. Fixed on 2026-12-06 before colony-level
count/area magnitudes or fitted environmental associations are opened for this
analysis. This contract follows the environmental and source-observation support
audits; it does not reopen their thresholds, spatial domains, years or roster.

## 1. Estimand and interpretation

The primary question is whether previous-calendar-year temperature and salinity
are associated with the next annual change in the **positive latent adult
attendance index**, conditional on ordinary sea-ice concentration, its quadratic
term, a local fast-ice proxy, colony-specific mean growth, and common year effects.
The primary parameters are the temperature and salinity coefficients in the full
joint state-space model. Report their complete posterior intervals, sign
probabilities, numerical diagnostics and all predeclared region deletions.

For colony `s`, exposure calendar year `t = 2009,...,2017` predicts the transition
from `log_X[s,t]` to `log_X[s,t+1]`. The source's structural occupancy variable is
retained, `N[s,t] = exp(log_X[s,t]) * z_occ[s,t]`. The estimand is **not** a log
ratio of possibly zero `N`, and no pseudocount is introduced. Independent
Bernoulli occupancy with a single probability is inherited from the author
model; this extension does not estimate environmental effects on occupancy.

Adult attendance can change through survival, skipped breeding, movement,
observation timing and other processes. It is not breeding success, chick
production or a direct measure of recruitment, and a one-year lag does not
identify any of those mechanisms. These data contain one species and cannot
test an Adélie-versus-emperor or rock-versus-ice interaction. Conditional
association is not causal attribution: shared physical drivers, environmental
measurement error and unmeasured food-web conditions remain possible.

## 2. Frozen sources, support and transformations

### Biological measurements and uncertainty

Use `davidiles/EMPE_Global` commit
`13f71112da43c1fd082273677757b41c550457ed`, the original two Excel workbooks,
and the source-exact retained rows already recorded by
`observation_support/record_inclusion_audit.csv`. Raw workbook Git blob hashes:

| Input | Git blob SHA-1 |
|---|---|
| `empe_aerial_2023-05-25.xlsx` | `9458734d11a6e289a2bbecd423f5aba8b2d96bae` |
| `empe_satellite_2023-05-25.xlsx` | `a964360e2cc9bc6303199e0971a4e7d40f793752` |
| Original preparation script | `38ab4815b6a33931fa92d4c88d9c4789f41e8994` |

The original executable period is **2009–2018**, despite the source README's
2008–2018 description. Retain adult aerial counts and numeric satellite areas
according to the original rules: original roster, dates with fixed day-of-year
244–334 inclusive, no flagged satellite removals, and no satellite zero recorded
on day-of-year 305 or later. Aerial accuracy/vantage are not exclusion criteria
in the source. Preserve the original leap-year convention and
`day_of_season = actual day_of_year - 289`. Missing observations remain missing;
latent-filled annual values are not counted as measurements. Image quality
categories 1–3, observation dates, observation type and occupancy remain in the
likelihood. A retained zero is a value, not a missing observation.

Do not use published posterior medians as independently observed counts.
Refitting the joint model from the measurements propagates the original
observation model's uncertainty together with latent annual dependence. The
public repository does not include the fitted joint posterior expected by its
plotting script, so this runner actually fits the likelihood rather than
executing that plotting script.

### Eligibility fixed without response magnitudes

Start from the 30 sites that pass the existing 100 km physical support screen
and have at least eight actual retained observation years. Retain a site only
if all nine exposure calendar years have the source-defined complete fast-ice
support below. This is a support intersection, not an effect, variability or
sign screen. Maintain the original minimum five represented regions. The final
roster, exclusions, source record counts and adjacent observed-year counts are
written by metadata-only preparation before response access.

Fit only this final roster. Do not use excluded sites as background biological
processes or shared observation calibration. Before local fast-ice intersection,
the 30 sites have 111 aerial measurements from nine colonies and 312 satellite
measurements. Aerial calibration is geographically uneven and dominated by
Pointe Géologie; record the corresponding final-roster distribution. This is a
real limitation of the source likelihood's shared calibration, not a reason to
quietly use excluded biological measurements. Region deletion also removes the
held-out region's observation calibration.

### Calendar environmental features

Use only `environment_diagnostics/annual_environment.csv` rows with
`aggregation = calendar_year`, all 12 months, and years 2009–2017. These are the
already-fixed environmental averages over each colony's common marine support
within the primary 2–100 km domain. Temperature and salinity come from GLORYS;
ordinary SIC comes from OSI SAF. Thus they are regional reanalysis/satellite
proxies, not in-situ coastal measurements, tracked foraging exposure or
independent hydrographic observations. Retain the existing native mapping and
equal-OSI-centre weighting. Do not switch to the April–November diagnostic,
another radius, depth, product or lag after seeing biological results.

Use annual `fastice_fraction` from
`fastice_source/colony_calendar_fastice_features.csv`, exactly as frozen in
`fastice_source/calendar_metric_protocol.json`: within the fixed 3 km WGS84
geodesic buffer around the source approximate colony coordinates, calculate
each native time window's fraction of marine cells labelled 4, 5 or 6 among
cells labelled 0, 4, 5 or 6. Average these fractions using the duration from each
native mosaic start to the next, closing the last interval at next January 1.
Weights are 23 intervals of 15 days plus the final 20 or 21 days. Native cells
are weighted equally; this is not an exact Earth-area fraction.

Code 0 is an observed absence of fast ice (ocean/pack ice), not missing data.
Codes 1–3 are land/island/ice shelf. A window containing only land/shelf has no
marine denominator and must not become numeric zero. Source-defined
`support_complete = 1` requires all 24 native windows, all local cells
recognized as classes 0–6, at least one marine cell in every window, and verified
geometry. All nine years must satisfy this condition. No fitted coverage
threshold or alternative-buffer rescue is allowed.

The 3 km annual metric is this study's fixed adaptation of the source maps,
published persistence definition and habitat-buffer precedent; it is not a
published ready-made annual covariate. Source manual-edge location uncertainty
(approximately 5.48 source pixels in Fraser et al. 2020) can exceed the buffer
radius. Static approximate coordinates also omit colony relocation, and some
maps use adjacent periods under cloud. Describe the term as a **coarse local
fast-ice proxy**, not observed breeding-platform failure or exact breakup date.
Core-only and manual/automatic-edge fractions are QA outputs only. There is no
calibrated colony-year measurement-error distribution to insert; uncertainty
from these environmental products is not fully propagated by the biological
state-space model.

The five raw columns, in this fixed order, are:

1. SIC fraction.
2. SIC fraction squared **in original units**, before centring.
3. Local annual fast-ice fraction.
4. Near-surface potential temperature in degrees C.
5. Salinity in the source `1e-3` units.

For each raw column, subtract each colony's nine-year mean, then divide by the
pooled sample SD (`ddof = 1`) over the complete final colony-year panel. This
keeps coefficients on within-colony variation while giving common, documented
units across colonies. Save every mean and scale. A standardized SIC squared
term is not the square of standardized SIC. In region deletions retain the
original full-roster transformation, so coefficient units do not change.

Before opening outcomes, report the full five-column rank, correlation matrix,
singular values, condition number and VIF, both after colony centring and after
removing colony and common-year means. Full rank is necessary for the fixed
five coefficients; zero variance or exact rank deficiency yields HOLD. Large
VIFs are reported, not used to select variables or tune a threshold. Report
regional-deletion rank and calibration support as well. Strong correlation of
SIC and SIC squared is plausible and does not by itself justify dropping the
predeclared quadratic term.

## 3. Joint state-space model and priors

Preserve the author model's observation likelihood and nuisance priors. In JAGS
Normal specifications below the second parameter is **precision**, not SD.
The original hierarchical positive-abundance process is extended only by the
fixed environmental terms and common-year effects:

```
log_X[s,t+1] ~ Normal(log_X[s,t] + r_mean[s]
                     + year_effect[t] + sum_p beta[p] * E[s,t,p], r_tau)
r_mean[s] ~ Normal(r_mean_grandmean_mu, r_mean_grandmean_tau)
year_raw[t] ~ Normal(0, 1 / sigma_year^2)
year_effect[t] = year_raw[t] - mean(year_raw)
```

The centred common-year effect is an explicit extension to the author model;
it reduces the risk of interpreting a common annual shock as a local
environmental effect. With nine transitions it remains weakly estimated, and
posterior uncertainty must be retained.

| Parameter | Fixed prior |
|---|---|
| Each environmental `beta[p]` | Normal(0, precision 4), SD 0.5 |
| `sigma_year` | Half-Normal(0, SD 0.3) |
| `X1_mean` | Uniform(0, 50000), then `logX1_mean = log(X1_mean)` |
| `logX1_tau` | Gamma(0.001, 0.001) |
| `r_mean_grandmean_mu` | Normal(0, precision 25), SD 0.2 |
| `r_mean_grandmean_tau` | Gamma(0.001, 0.001) |
| `r_tau` | Gamma(0.001, 0.001) |
| `prob_occ` | Uniform(0, 1) |
| `DoS_slope` | Normal(0, precision 25) |
| `aerial_tau` | Gamma(0.001, 0.001) |
| Each satellite quality slope | Normal(1, precision 25) |
| Each satellite quality CV | Uniform(0, 2) |

The new coefficient prior allows broad annual multiplicative changes per
within-colony SD while discouraging extreme coefficients from weak information.
The original diffuse Gamma priors are preserved for likelihood comparability;
they are not claimed to be invariant or ideal weak-information priors. Report
weak identification or prior sensitivity as a limitation rather than changing
priors to obtain a desired result. Report temperature/salinity effects per the
observed within-colony SD; a 1 C extrapolation can greatly exceed available
temperature variation and is not a primary result.

The aerial likelihood is the source Poisson-lognormal model with independent
observation-level lognormal error, source day-of-season adjustment and occupancy.
The satellite likelihood is the source Normal area likelihood with image-quality
slope and CV, source day adjustment, and SD `expected_area * CV + 0.00001`.
These likelihoods are not replaced with an ordinary regression on annual
medians. Do not remove a zero, outlier or quality class because it is awkward to
fit; preserve failed diagnostics if the source model is inadequate.

## 4. Predeclared fits and model comparison

Perform these fixed fits, with no specification search:

1. **Primary full model:** all five environmental terms.
2. **Ice reference model:** SIC, SIC squared and local fast ice, with otherwise
   identical data, likelihood, priors and site/year structure.
3. **Eight full-model region deletions:** separately omit each source-defined
   `ice_reg` block; remove its sites, counts, areas and calibration records
   entirely. Retain the other seven blocks and the frozen transformation.

The primary biological evidence is the full model's temperature and salinity
posterior distributions, including both results even if one is weak or changes
sign. The ice reference model supplies an explicitly **in-sample** comparison
of observation-model fit, posterior predictive checks and process variation.
Do not interpret its fit/PPC differences as held-out predictive skill, a
likelihood-ratio test or a causal effect. A credible interval is not itself
evidence of useful prediction. Region deletions assess geographic dependence of
the association, not forecast skill or independent populations. Report every
omitted region's sign, interval, sign probabilities and diagnostic status;
retain failures and reversals rather than selecting stable regions.

This contract does not include a held-out forecast experiment or many additional
CV fits. Therefore no claim of validated predictive improvement is authorized
by these fits. CMIP6-driven biological projections remain outside this analysis
and are not generated. Missing calibrated environmental uncertainty and the
attendance-versus-demography distinction independently limit such projections.

## 5. Computation, outputs and numerical failures

Use minimal R dependencies `rjags`, `coda`, and `jsonlite`; `readxl` is optional
because Python preparation reads the pinned Excel files with `openpyxl`.
Python preparation requires `numpy`; no outcome workbook is opened in its
default metadata mode. R consumes the prepared JSON only, with explicit array
dimensions and one-based site/year indices.

Default computation: three chains, 2,000 adaptation iterations, 5,000 discarded
burn-in iterations, 20,000 sampling iterations and thinning 10: 2,000 retained
draws per chain and 6,000 joint draws per fit. Fixed seed is 20261206 plus chain
number. Record R/JAGS/package versions, wall time, input/runner/model hashes,
actual iterations, and adaptation status. Preserve simultaneous labelled
`log_X`, `N`, occupancy and coefficient draws in compressed RDS; do not save
only marginal medians. Computational iteration changes may address convergence
only, must be recorded, and cannot change the model, feature design or sign
reporting. Short synthetic compilation checks are not empirical fits.

Report ordinary coda Gelman–Rubin Rhat (not label it modern rank-normalized
split-Rhat) and ESS for every nonconstant monitored node. The predeclared
numerical screen requires successful adaptation, finite draws, every
nonconstant node with finite Rhat <= 1.05, and ESS >= 400 for all environmental
coefficients and key process/measurement parameters. Identically constant
nodes across all chains, such as occupancy fixed by positive measurements,
have Rhat undefined and are explicitly labelled; different constants in
different chains do not count as a harmless constant node. Save outputs even
if criteria fail and mark inference not ready. Numerical convergence is not
model adequacy or ecological validation.

PPC outputs: aerial RMSE and zero-count discrepancy, satellite RMSE overall
and by each image-quality class. Generate new observation-level aerial
lognormal effects for replicated measurements instead of reusing fitted
observation residuals. Satellite likelihoods are continuous, so an exact-zero
satellite count PPC is inappropriate; report occupancy-implied zero counts as
a structural-state check labelled separately. PPC tail probabilities are
descriptive model checks, not p-values for the environmental hypothesis.

Each fit saves `joint_posterior.rds`, `summary.csv`, `coefficients.csv`, `ppc.csv`,
`fit_status.json` and `session_info.txt`. Report failed sampling, adaptation,
Rhat/ESS or region-deletion execution explicitly. Never substitute a favorable
baseline, changed season, alternate radius or a regression on posterior
medians when the fixed model does not identify the desired association.

## 6. Execution and provenance freeze

`prepare_inputs.py` first writes a metadata-only design, its diagnostic tables
and `design_lock.json`. The lock hashes the full protocol, Python preparation,
R runner, JAGS model, environmental inputs, source row flags and source filter
code. `--allow-response-read` then requires this exact saved lock before reading
values, verifies raw workbook pins and reproduces all source inclusion flags,
and writes a separate ready input JSON without printing response magnitudes.
Any necessary correction before first response access must be recorded and the
metadata lock regenerated. After that point an amendment must be labelled as
such rather than backdated as an untouched protocol.

No user confirmation is required for this authorized sequence. The explicit
software flags prevent accidental outcome inspection or fitting during the
environment audit; they are not an additional approval workflow.

### Primary source references

- Author repository and pinned preprocessing:
  https://github.com/davidiles/EMPE_Global/tree/13f71112da43c1fd082273677757b41c550457ed
- Author joint observation/process model:
  https://github.com/davidiles/EMPE_Global/blob/13f71112da43c1fd082273677757b41c550457ed/analysis/EMPE_model_empirical.jags
- LaRue et al. 2024 source study and observation-model context:
  https://pmc.ncbi.nlm.nih.gov/articles/PMC10932703/
- Fraser et al. 2020 native fast-ice maps and mapping limitations:
  https://essd.copernicus.org/articles/12/2987/2020/
- Fraser et al. 2021 persistence definition:
  https://tc.copernicus.org/articles/15/5061/2021/
- AAD reader class definitions and `>= 4` fast-ice example:
  https://australianantarcticdivision.github.io/raadtools/reference/readfastice.html
- 3 km habitat-buffer precedent, distinct from this annual adaptation:
  https://datadryad.org/dataset/doi:10.5061/dryad.tmpg4f547

