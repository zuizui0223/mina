# Signy B2 | Within-season bootstrap simulation · 20 December 2026

This is a post-design methodological diagnostic. The [original test](../signy_behaviour_plan/README.md) and [its clock sensitivity failure](../signy_b_coverage_results/clock_support.md) stand. No empirical regression, interval, season-omission slope or manuscript change. Source clock and product provenance remain open.

**Decision.** Stratification merits a conditional feasibility check. It did not provide uniformly calibrated 95% intervals in the synthetic scenarios. Do not use it as a confirmed replacement for B or extend inference to unobserved seasons.

The [provisional layout replay](https://github.com/zuizui0223/mina/actions/runs/50560385409) stopped during BAS retrieval on both attempts (curl connection timeout, exit 28). No result from the actual 407-pair layout is claimed. The archived clock table does not contain the required joint membership. The code is ready to replay when BAS is reachable. Record full-rank counts and calibration before any consideration of a dated exploratory amendment.

An [exact illustration](intersection.py) enumerates all 65,536 ordered stratified draw combinations for four deployments and four blocks. If each deployment belongs to a different single block, 1,812 draws (2.76%) have no intersection. In a hypothetical pattern where one deployment spans three blocks and all three others belong only to the fourth, 6,562 draws (10.01%) have none. Both patterns allow 16 pairs and the same cluster counts. Neither is asserted to be the Signy layout. Aggregate counts alone cannot establish feasibility.

## Target and implementation

The target is a common conditional slope in these four fixed seasons, in metres of change in median dive maximum per 10 m of mixed-layer change. Retain deployment weights summing to one per deployment, the three original controls and season intercepts. Draw deployments and seven-day blocks independently **inside each season** at their original cluster counts with replacement. Multiply both multiplicities by the original weights. Intersections can be empty. No replacement draws for deficient designs. This fixes the margins of the draws, not the realised season weights. Compare pooled sampling and an exploratory positive-weight variant using mean-one exponential draws normalised separately within season and dimension.

Use 9,999 draws per layout and method (PCG64 20261218). The former 9,500 valid draw threshold is a feasibility screen only. For diagnostic comparisons, show percentiles among valid draws even for methods that fail this screen. The 2,000 independently generated responses per scenario share a fixed bank of bootstrap weights, matching the fixed seed. Conditional Monte Carlo SE at 95% coverage is about 0.49 percentage points. This omits uncertainty across layouts or bootstrap seeds.

[simulate.py](simulate.py) computes the first row of the weighted least-squares inverse via SVD, using the default least-squares rank tolerance. Every retained operator is checked against the design. [synthetic.py](synthetic.py) also checks agreement with direct fits and deliberate rank deficiency. Because every retained operator maps the exposure column to one and all nuisance columns to zero, adding a slope of +3 translates both percentile endpoints by +3. Coverage is identical at zero and +3. The positive detection fraction is the fraction with lower endpoint above zero at +3. The effect of +3 and noise scales are illustrative, never fitted to observed dive responses.

## Simulation assumptions

- Independent Gaussian errors, SD 10 m.
- Crossed Gaussian errors with 50% independent, 25% deployment and 25% block variance.
- Block-heavy Gaussian errors with 15% independent, 10% deployment and 75% block variance.
- Serial errors with 50% differenced daily noise shared across adjacent pairs of the same deployment and cell, 25% deployment and 25% AR(1) block variance within season (correlation 0.7).

## Wholly synthetic data

[Four layouts](synthetic.csv) use the 4/13/19/54 deployments, 4/4/8/8 blocks and 16/23/94/274 pairs per season. Two seeds and two patterns of deployment overlap with blocks vary the support. Covariates are illustrative. The layouts are generated at the pair level, without reconstructing tracks.

Stratified valid fractions ranged from 97.30% to 99.80%. Coverage ranged from 99.65–99.90% for independent errors, 97.90–99.50% for crossed errors, 95.60–99.05% for block-heavy errors and 99.35–99.80% for serial errors. The positive-weight method reached 100% rank validity but coverage fell to 88.95% in one block-heavy layout.

[Follow-up stress test](stress.py) after observing excess coverage, with [counts](stress.csv). Tripling the error SD in 2011/12 while keeping a common slope yielded 96.20–99.05% coverage. In a different estimand test, slopes were independently drawn by season with population mean zero and SD 2, with independent residual SD 10. Coverage of that **population mean** fell to 82.25–88.75%. Resampling within four fixed seasons cannot represent sampling new seasons.

## Reproduction

Run [the Actions workflow](../../.github/workflows/signy-b2.yml) for the provisional layout. To reproduce the wholly synthetic diagnostics from this folder with the workflow dependencies installed, run

```bash
PYTHONPATH=../signy_daily OPENBLAS_NUM_THREADS=1 python synthetic.py
PYTHONPATH=../signy_daily OPENBLAS_NUM_THREADS=1 python stress.py
```
