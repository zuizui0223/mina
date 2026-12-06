# Three environmental axes: conditioning diagnostic completed

**The three measured/modelled environmental axes are not numerically redundant
in the eligible 30-colony panel.** This is an environmental preparation result,
not evidence that any axis explains penguin abundance. Annual fast ice is still
absent, so separation after adjusting for breeding-substrate conditions remains
unresolved.

## Inputs and supported panel

- 50 source colonies; 6,600 monthly environmental rows for 2008–2018.
- The original common fixed support in each 2–100-km domain, with equal weights
  for the OSI 25-km equal-area centres. Original GLORYS cells are assigned through
  the verified <=25-km mapping. No interpolation or alternate mask is used.
- 30 colonies pass both the physical screen and >=8 actual observation years
  during 2009–2018. They represent all eight source `ice_reg` labels. The 2008-
  and 2009-start physical-screen results agree.
- Diagnostics use all nine environmental years 2009–2017 at every eligible
  colony: 270 colony-years in a complete balanced panel. These are not 270
  independent biological observations.
- SIC is a fraction; temperature is near-surface potential temperature in
  degrees C; salinity retains GLORYS `1e-3` source units. Depth is 0.494025 m.

All source bytes came from the already completed audit cache. Checksums matched
the parent source receipts for all 930 cache records used. No additional network
request or biological-response read was made.

## All prespecified diagnostics

The within-colony transformation removes each colony's nine-year mean. The
colony-and-year transformation additionally removes the common calendar-year
mean. Condition numbers refer to the standardized three-column design matrix;
VIFs are the diagonal entries of its inverse correlation matrix. No cutoff is
used to select a season or transformation.

| Aggregation | Transformation | r(T,S) | r(T,SIC) | r(S,SIC) | VIF T | VIF S | VIF SIC | Condition number |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| January–December | Within colony | 0.04796 | -0.67395 | -0.24021 | 1.87965 | 1.08872 | 1.99017 | 2.40855 |
| January–December | Colony and year | 0.36600 | -0.67933 | -0.38200 | 1.90390 | 1.20046 | 1.93059 | 2.47853 |
| April–November | Within colony | -0.17810 | -0.21405 | -0.17892 | 1.10399 | 1.08824 | 1.10432 | 1.40072 |
| April–November | Colony and year | -0.17280 | -0.21148 | -0.18708 | 1.10067 | 1.08957 | 1.10653 | 1.40037 |

All four matrices have full rank (3). Salinity retains variation apart from
ordinary sea-ice concentration and temperature under these particular
transformations. This statement concerns the feature matrix only; shared
forcing and assimilation, observation error, and annual fast ice could change
the biological interpretation.

## Variation in original units

| Aggregation | Transformation | Temperature SD (C) | Salinity SD (`1e-3`) | SIC SD (fraction) |
|---|---|---:|---:|---:|
| January–December | Within colony | 0.146330 | 0.208899 | 0.059339 |
| January–December | Colony and year | 0.118654 | 0.178723 | 0.056273 |
| April–November | Within colony | 0.036897 | 0.206644 | 0.039043 |
| April–November | Colony and year | 0.033478 | 0.178510 | 0.037559 |

In particular, April–November temperature variation is small. A low condition
number does not establish adequate ecological signal, adequate measurement
precision, or power to estimate a biological temperature response.

## Interpretation and remaining requirement

The present panel avoids an algebraic collinearity failure for ordinary SIC,
temperature and salinity, while retaining both declared seasonal aggregations.
There are no significance tests, penguin-response coefficients, selection of a
favorable endpoint, or future projections. The complete environmental panel is
not a complete observed-abundance panel. Geographic classification does not
establish independence among colonies or seas. A subsequent response model must
include annual fast-ice information appropriate to the substrate question and
handle the uncertainty/covariance of the emperor abundance observations or
latent index.

## Files and reproduction

- `PROTOCOL.md`: specification written before computation.
- `eligibility.csv`: all 50 sites and the two source-only inclusion criteria.
- `monthly_environment.csv`: all 6,600 site-month means.
- `annual_environment.csv`: all 900 site-year means across both aggregations.
- `transformed_environment.csv`: the four eligible environmental panels.
- `correlation_matrices.csv`, `singular_values.csv`, `vif.csv`, `result.json`:
  complete conditioning outputs, including original-unit sample SDs.
- `input_pins.json`: input, source-protocol and executed-script hashes.
- `environment_diagnostics.py`: cache-only extraction and diagnostics.
- `verify_diagnostics.py`, `QA.json`: independent reconstruction using a
  dummy-variable least-squares projection instead of the demeaning formula.
- `SHA256SUMS`: file hashes.

Verification reconstructed all 900 annual rows and all four 270-row panels from
the saved monthly/annual environmental tables. Correlations, singular values,
condition numbers and VIFs agreed within declared rounding tolerances. The
largest annual-average discrepancy was 7.50e-11 and the largest fixed-effect
residual discrepancy was 6.38e-11 in original units.

Run the parent physical audit first to populate the original cache. Then run
`environment_diagnostics.py --cache ORIGINAL_CACHE --out THIS_DIRECTORY`.
Missing source files deliberately stop the calculation; this script never
downloads substitute data. Sources and attribution are inherited from the
parent audit: [GLORYS12V1](https://doi.org/10.48670/moi-00021) and
[OSI SAF OSI-450-a1](https://doi.org/10.15770/EUM_SAF_OSI_0023).
