# Full-likelihood synthetic feasibility pilot (2026-12-06)

This is a small, pre-response feasibility check, not a formal power study or
a stopping gate for the empirical analysis. The frozen JAGS model and
runner are unchanged. No biological count/area workbooks or fitted empirical
responses are read by this pilot.

- Exact retained observation schedule: 27 sites, 8 regions, 111 aerial and 272
  satellite records, with source dates and original day-of-season convention.
- Image quality is absent from the blinded audit CSV; use one fixed hypothetical
  random allocation (99/79/94 for classes 1/2/3), not observed image quality.
- The generator uses the fixed state-space transition and observation equations,
  with explicitly assumed nuisance parameters. The six baseline cases have
  occupancy probability 1 (positive-state feasibility scenario), process/aerial
  log SD 0.20, and satellite CV 0.10/0.15/0.20. Null, both single-axis signs
  at absolute beta 0.10, and a joint +0.20/-0.20 case are generated once each.
  The seventh stress case uses occupancy 0.98, process/aerial SD 0.35 and
  satellite CV 0.35/0.50/0.70.
- All seven cases generated successfully. Six are compatible with the frozen
  runner; the stress case produces nine negative satellite draws and is
  explicitly held. The untruncated Normal likelihood assigns mass below zero,
  but the input contract rejects negative area. The conflict is a simulation
  support limitation, not a finding about actual biological data. No draw is
  clipped, resampled, or quietly dropped.
- Workflow emperor-blinded-likelihood-pilot.yml runs the six eligible cases with
  the untouched R/JAGS runner and default chain settings, preserves all
  diagnostics and saves an explicit support-hold receipt for the seventh.
  The workflow is restricted to the analysis branch and its own file change.
  Workflow submission/creation alone is not evidence that JAGS ran or converged.

Before interpreting empirical fits, report convergence, both target estimates,
intervals and signs even for null/opposite cases, and the input-support hold.
With one replicate per case and hypothetical nuisance settings, do not report
power, false-positive rates, coverage or calibration from this pilot. An actual
power study would require many independent replicated fits and a justified
observation-selection generator. The earlier Gaussian sensitivity remains
the only quantitative power approximation. The frozen full/ice/eight regional
deletion empirical sequence and its scope are unchanged.
