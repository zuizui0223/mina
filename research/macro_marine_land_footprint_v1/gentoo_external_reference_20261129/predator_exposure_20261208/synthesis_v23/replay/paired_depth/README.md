# Replay of Figure S8 and Table S14

The comparison is exploratory. See [DESIGN.md](DESIGN.md) for decisions made before and after looking at the curves. Use a working copy of the package and run these commands from replay/paired_depth. The scripts overwrite the generated tables and Figure S8.

```sh
python3 score.py
python3 check.py
python3 plot.py
```

The recorded environment used Python 3.12.16, NumPy 2.3.5, pandas 2.2.3 and Matplotlib 3.10.8. Leave assertions enabled. No download is needed for this analysis. To check file integrity before running, use `sha256sum -c SHA256SUMS` from the package root. A freshly rendered plot can differ in metadata or fonts across environments.

## Inputs and scope

The scripts use the five derived inputs in [../signy/inputs](../signy/inputs), their hashes in ../signy/tables/verification.json and the previous model scores in ../signy/tables/models.csv. For provenance, original data citations, licensing and the cohort definitions see [the Signy record documentation](../signy/README.md). No raw climate field or pressure time series is processed. The sequence index within each species is local to the file. Counts are deployments. Both sites use the same Signy sample and 13 models. GOPT is Gourlay Point at Signy and BISC is the transfer to Biscoe Point. ADPE, CHPE and GEPE denote Adélie, chinstrap and gentoo.

The primary calculation uses annual_sd at scale 1 and time_q95, the 95th percentile of corrected depth samples deeper than 5 m capped at 100 m. The alternatives use the 95th percentile of dive maxima, omit deployments with time q95 above 200 m or combine the two changes. The four tolerances, two sites and four depth rules yield 32 settings.

## Calculation

Each model contributes the percentage of historical summer reference conditions near 30 m that have no joint temperature and salinity match within 100 km in 2081–2100. A depth limit admits all listed native levels at or above that depth in the water column, including the limit. Within each model take the cumulative loss at the deepest eligible level. At a fixed limit d, let D(d) be the equal-model mean of SSP5-8.5 minus SSP2-4.5, expressed in percentage points. D is a step function. Its values at the left endpoint, the native levels inside the interval and the right endpoint exhaust all possibilities. A common weighted mean of D over limits lies between the extrema because the weights are nonnegative and sum to one. The same weights must apply to both scenarios and to all models. This cannot guarantee the contrast for future depth use that differs between scenarios.

For a given sample, the total contrast equals the 100-m contrast plus the change in the additional loss imposed by its limits. This is an arithmetic identity for fractions. It does not identify changes in individual historical references or movements of animals. Only the separate expanded-search check uses 100 m in the high scenario and the observed sample in the moderate scenario. Model omissions give sensitivity ranges. Model counts describe the ensemble and do not assume independent models.

## Outputs under tables

- **TableS14.csv** contains six primary pooled results. **cohorts.csv** extends them across settings and samples. The suffix pct denotes percentages and pp denotes percentage points. delta_pp is high minus moderate. delta_full_pp uses 100 m in both scenarios. delta_extra_pp is extra_high_pp minus extra_moderate_pp. full_high_minus_empirical_mod_pp and expanded fields describe the separate expanded-search check. The scoring script classifies absolute differences up to 1e-10 points as ties. inst_equal gives equal weight to institutions, then equal weight to their models.
- **bounds.csv** gives the range over common limits, the extrema at observed limits and the independent-limit extremes. **curves.csv** and **curves_by_model.csv** give the ensemble and model values at the evaluation points. **deployments.csv** contains results for individual records. **omissions.csv** gives limits after dropping one model or one institution at a time and averaging the remaining models equally.
- **paired_models.csv** gives the components for pooled records and the three shared season and stage groups. **changing_samples.csv** and **changing_samples_all.csv** summarize and list the cross-scenario pairings. The sample labels select depth records only. They never select different climate years.
- **reference_support.csv** checks the subset of records whose upper search limit includes the deepest historical reference level. **full_depth_influence.csv** reports the largest signed model contribution at 100 m. **paired_anchor_difference.csv** pairs the two additional-loss changes by model.
- **qa.json** records file hashes and the replay error for 30,784 archived values. The standard-library script check.py evaluates the minimum cumulative loss among allowed levels, independently confirms all 1,360 evaluation points and compares 1,872 scenario values with the earlier species table. It also writes the three diagnostic tables in the preceding item. Source tables remain in the Signy directory.
