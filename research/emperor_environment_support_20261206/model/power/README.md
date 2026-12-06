# Blinded design sensitivity before emperor response fitting

2026-12-06. The existing emperor_lagged_attendance_v1 model, design lock,
roster, covariate transforms and data-access rules remain unchanged. This is an
additional interpretive diagnostic, not a selection or stopping rule.

## Completed: actual-design Gaussian sensitivity

Use design_sensitivity.cjs and its saved design_sensitivity.json. They use the
frozen 27-site x 9-transition environmental matrix and the source-exact retained
observation metadata only (111 aerial, 272 satellite; 189 adjacent observed
pairs, 210 observed intervals including gaps). No response workbook or fitted
biological result was accessed. GLS uses fixed colony growth and common year
effects, cumulative exposure through gaps, and covariance of differences with
shared noisy endpoints. The oracle scenario removes missingness and observation
error; it is an idealized benchmark, not a mathematical bound for JAGS.

Low/mid/high assumed log-scale SD triplets (annual process, per-record aerial,
per-record satellite) are (0.10,0.10,0.20), (0.20,0.20,0.40), (0.35,0.35,0.70).
These values are illustrative, not estimated from source responses. Independent
within-year measurements combine by inverse variance. Calibration, occupancy
and image-quality effects are simplified; regional residual dependence and
environmental error are omitted. Report both non-ice coefficients for every
scenario and all eight regional deletions. The nominal marginal 5% two-sided
Gaussian test and 80% detectable effects are a sensitivity metric only; they do
not redefine the frozen Bayesian inference or establish its actual power.

## Remaining: optional full-likelihood simulation before empirical unblinding

For a full-model operating-characteristic check, use the same design matrix,
retained site/year/date/type record schedule, and the untouched JAGS likelihood
and runner. Satellite quality is not present in the retained-row metadata CSV.
Obtain it only from a response-blind metadata extract, or explicitly use a
hypothetical quality allocation and label the scenario; do not treat such an
allocation as observed. Do not open counts or areas to choose nuisance values.

Simulate positive latent attendance with the original transition equation,
colony growth, centred year shocks, and independently generated process noise.
Generate independent occupancy and the source Poisson-lognormal aerial and
Normal satellite observations at those retained records. Choose nuisance
parameters before simulation, document all assumed values (including occupancy,
initial attendance, seasonal adjustment, calibration and quality CVs), and use
low/mid/high error scenarios motivated by but not identical to the Gaussian
surrogate. Preserve the frozen design rather than rerunning outcome-dependent
source filtering on artificial measurements. If synthetic retained zeros would
violate the source observation-selection mechanism, disclose that difference.

Include null and both signs of each target coefficient, with the other target
zero; target absolute log coefficients 0.025, 0.05, 0.10, 0.20, 0.30. An
initial feasibility pilot may use a smaller explicitly labelled subset; do not
call a smoke test a power estimate. For a formal simulation estimate, fix the
replication count and seed schedule in advance, report binomial Monte Carlo
intervals, and count nonconverged fits separately and in the unconditional
detection denominator. A detection is a 95% marginal posterior interval
excluding zero in the true direction; under the null, record exclusion in
either direction. Also report bias, coverage, interval width, and convergence
rate. Do not tune the model or data selection based on these results. If
computational resources preclude the full exercise, disclose that only the
Gaussian sensitivity was performed.

The empirical primary full model, ice reference and eight full-model region
deletions remain exactly those in MODEL_PROTOCOL.md. No significance,
direction, effect-size or power threshold is a reason to suppress the primary
empirical fits. Adult attendance is not breeding success, and a temperature
or salinity association in emperor penguins is not direct validation of
rock-breeding Pygoscelis habitat forecasts. No biological CMIP6 projection is
authorized by this diagnostic.
