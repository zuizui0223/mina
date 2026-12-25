# Does the wide–local contrast grow under higher emissions?

Exploratory follow-up to v0.21, based on the same 13 models and 38 Palmer-area tiles at commit f6a18cdef6769feda2552a75abf294d1794d4c54.

The endpoint is the fraction of **all historical shallow references** for which future temperature and salinity match separately at the shallowest level and jointly only at depth. The denominator includes references that never recover. The analysis retains the local number of distinct horizontal cells at each radius by averaging over uniform subsets without replacement.

| Radius | SSP2-4.5 (%) | SSP5-8.5 (%) | High minus moderate (pp) | Positive / tied / negative models |
|---|---:|---:|---:|---:|
|100 km|7.49|1.38|−6.11|4 / 4 / 5|
|300 km|20.42|18.43|−1.99|5 / 0 / 8|
|500 km|15.77|22.63|+6.86|10 / 0 / 3|
|1,000 km|10.58|19.76|+9.18|10 / 0 / 3|

Annual SD1, depth limit 100 m, late century. Differences use unrounded inputs. The local scenario contrast has a median of zero. The means do not establish a common transition radius.

For each model subtract the 100-km fraction from the 1,000-km fraction, then subtract the moderate gap from the high gap. The mean difference is +15.29 percentage points (median +9.82, 9 positive and 4 negative). Equal weighting of 10 institutions gives +14.14 points, with seven positive. Omitting one model at a time gives +12.03 to +16.90 points. In a deliberately post hoc stress test, removing the three largest differences (MRI-ESM2-0, CanESM5 and CanESM5-CanOE) leaves +6.08 points and 6/10 positive. This diagnostic measures concentration and does not define a preferred subset.

Across four tolerances and two depth limits with counts matched, the mean difference ranges from +3.64 to +15.29 points. With all cells, the two-SD result is fragile (+0.61 points, three positive and four negative). The different search designs sample different geographic coverage. Models share ancestry and comparisons are descriptive. Neither changed animal movement nor an increase in downward preference follows from this endpoint.

Run `python replay/radius/paired.py` from this directory with pandas and NumPy. The script checks all 208 existing matched-count endpoint differences, verifies recovery accounting and writes [model-level results](replay/radius/paired_scenarios.csv) and [summaries](replay/radius/paired_summary.csv). Radius fields and gaps are in percent and percentage points respectively. Positive and negative counts use a tolerance of 1e-10 percentage points. This is a reaggregation of archived scores.
