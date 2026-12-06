# Environmental separability diagnostic, fixed 2026-12-06

This diagnostic uses no penguin abundance or colony-area magnitudes and fits no
ecological response model. It follows completion of the pinned physical-support
audit, not a favorable biological association. Source field access is strictly
cache-only: no alternate product, replacement field or new network request.

## Inputs and eligibility

Use the root audit's exact 50-colony coordinates, `mapping.csv`,
`support_masks.npz`, `colony_coverage.csv`, `physical_summary.json`, source
receipts and the original cached GLORYS/OSI chunks. Use the 2–100-km primary
domain. Each site's fixed local support is its OSI marine centres valid for all
three fields in every one of the 132 months of 2008–2018, with the original
<=25-km nearest-wet mapping. All source and mask definitions remain unchanged.

Produce monthly environmental means for all 50 sites with nonempty common
support and retain empty domains as missing. Average equal-area OSI centres
equally, with a GLORYS native value assigned through its pinned mapping. The
result is a regional reanalysis/satellite environmental average, not a measured
foraging or prey exposure. Keep units SIC fraction, near-surface potential
temperature in degrees C, and salinity in the source's `1e-3` units.

Diagnostic eligibility requires the root's 100-km physical screen over the full
2008–2018 calendar plus >=8 actual observation years during 2009–2018 in
`observation_support/colony_observation_support.csv`. The count-presence-only
table is permitted; no abundance value is accessed. Report eligibility under
both the 2008 and 2009 root masks; do not hide any disagreement or choose a mask
after seeing environmental correlations.

## Fixed annual aggregates and diagnostic specifications

- Years 2009–2017 inclusive (nine complete years), aligned to the final complete
  calendar years of the available original fast-ice archive. Every included
  colony contributes all nine environmental years, independent of whether a
  particular year's biological measurement is missing.
- Primary aggregation: mean of all 12 monthly means within the calendar year.
- Companion aggregation: mean of April–November monthly means. Report both;
  do not choose a season because it produces more separable predictors.
- For each aggregation retain two transformations: (1) subtract each colony's
  nine-year mean; (2) subtract colony and calendar-year means and restore the
  grand mean, using the complete balanced environmental panel.
- For each of the four combinations report the T/S/SIC correlation matrix,
  standardized design singular values, standardized design condition number,
  matrix rank and VIFs (diagonal of inverse correlation matrix). Standardization
  uses each transformed column's sample SD over the balanced panel. These are
  descriptive conditioning measures, with no p-values or selection thresholds.
- Report sample support, original units and scale factors. A rank-deficient
  matrix or zero-variance column is reported explicitly; do not modify variables
  or the panel to obtain a better-conditioned model.

## Interpretation limits

Fast ice is not included in these three-variable diagnostics. Passing ordinary
sea-ice/T/S conditioning does not establish separation after controlling for
the breeding substrate, or distinguish common physical causes. The data
products can share observational constraints. Colony-years are correlated and
are not independent ecological replicates. No causal attribution, biological
effect, inferential significance, model performance or future prediction is
estimated here. Predictor features and diagnostic results are preparatory
inputs to a later, separately specified uncertainty-aware response model.
