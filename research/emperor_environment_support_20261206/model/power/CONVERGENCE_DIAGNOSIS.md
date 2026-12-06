# Blinded convergence diagnosis and bounded retry

2026-12-07. Source pilot run 47654864239; saved-artifact diagnostic readback
run 47709643979. No empirical counts or satellite areas read.

All six runnable synthetic fits produced draws but failed the frozen joint
numerical criteria. The stress case remains held for nine negative synthetic
Normal satellite draws. There is no change to that hold.

| Case | Temperature mean [95% interval] | Salinity mean [95% interval] | Min key ESS |
|---|---|---|---:|
| null | 0.02268 [-0.03440, 0.08135] | 0.02087 [-0.01959, 0.06079] | 112.1 |
| temperature +0.10 | 0.04170 [-0.01832, 0.10043] | -0.03965 [-0.08044, 0.00011] | 121.3 |
| temperature -0.10 | -0.05507 [-0.11777, 0.00779] | 0.00217 [-0.04067, 0.04559] | 111.8 |
| salinity +0.10 | 0.00952 [-0.04886, 0.06676] | 0.07942 [0.03975, 0.11810] | 133.3 |
| salinity -0.10 | -0.02700 [-0.09776, 0.04533] | -0.04699 [-0.09487, 0.00195] | 154.4 |
| joint +0.20/-0.20 | 0.22665 [0.16111, 0.29211] | -0.22265 [-0.26813, -0.17658] | 138.0 |

The primary temperature and salinity coefficients have good marginal Rhat/ESS
in all six fits, but this does not override joint failure. The common problems
are low ESS for beta[1:2] (raw SIC and its square are highly collinear) and
rare binary occupancy nodes near 1 whose coda Rhat is unstable. A satellite
calibration slope also has ESS below 400 in two cases. The temperature-negative
case has satellite RMSE PPC tail probabilities 0.024 overall and 0.016 in
quality 3; this is descriptive and is retained, not treated as convergence.

The joint case had one nonconstant binary occupancy node with nonfinite Rhat.
The first readback reported 11 because jsonlite auto-unboxed the one node name
to a string and the Python reader measured its character count. The corrected
readback counts actual nonconstant CSV rows. The initial retry condition was
false and no second fit was run.

Pre-response computational decision: permit one bounded longer retry on the
same null and joint synthetic cases, now that the nonfinite Rhat is localized
to a rare binary occupancy node, not a broken diagnostic or a nonfinite target
coefficient. Require finite draws, successful adaptation, no diagnostic errors,
and that any nonfinite Rhat nodes belong to z_occ only. Increase adaptation to
10000, burn-in to 30000, sampling iterations to 200000, thinning to 20, retaining
10000 per chain (30000 total). The original chain seed, observations, model,
priors, posterior diagnostics and strict Rhat/ESS thresholds are unchanged.
This is a computational retry permission, not an inferential exemption. Keep
all failures. If the retry still fails, diagnose further rather than repeatedly
lengthening or weakening the criterion. No empirical fit is triggered by this
workflow. These one-replicate scenarios do not estimate power.
