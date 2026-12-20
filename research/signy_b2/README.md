# Signy B2 | Within-season bootstrap simulation · 20 December 2026

**Outcome update, 20 December 2026.** [Both exploratory clock scenarios have now been scored](DUAL_RESULTS.md). Neither resolved the direction of association. The material below records the earlier simulation stage. BAS time remains unresolved. [Marine field comparison](SOURCE_STATUS.md) is complete for both designs.

This is a post-design methodological diagnostic. The [original test](../signy_behaviour_plan/README.md) and [its clock sensitivity failure](../signy_b_coverage_results/clock_support.md) stand. No empirical regression, interval, season-omission slope or manuscript change. Source clock and product provenance remain open.

**Decision, 20 December 2026.** Within-season resampling clears the numerical feasibility threshold on the 407 pairs under the supplied clock convention. The nominal 95% intervals were conservative in all four simulations. Retain B2 as an exploratory method for the four observed seasons. The original pooled test still fails. The estimated detection rates below describe assumed responses only.

## Verified layout and synthetic responses

[Actions 50560385409, job 156092397652](https://github.com/zuizui0223/mina/actions/runs/50560385409/job/156092397652) at ff0681c2b2963c6841d57b1c0478f6564e520374 succeeded after two BAS connection failures. The runner verified 325 BAS files and metadata entries, 109 GDEX daily subsets and exact equality of the reconstructed pair keys to the wet-cell audit. All 407 pairs remained across 90 deployments, 89 later dates, 60 grid cells and 24 blocks. Of 338 distinct cell-day transitions, 253 reached 2 m absolute change. All selected response depths were zeroed before the marine join.

| Method | Full rank / 9,999 | Missing 2011, 2013, 2015, 2018 | At least 9,500 |
|---|---:|---|---|
| Original pooled | 8,770 | 1,054 / 191 / 1 / 3 | No |
| Within-season B2 | 9,778 | 206 / 15 / 0 / 0 | Yes |
| Positive weights, sensitivity | 9,999 | 0 / 0 / 0 / 0 | Yes |

Missing-season counts can overlap. B2 gained 1,008 valid draws relative to the original. The 2011/12 season still contains only four deployments across four blocks. Stratification does not create new replication.

| B2 simulated errors | Coverage | False positive, either sign | Lower endpoint above zero at +3 | Median interval width |
|---|---:|---:|---:|---:|
| Independent | 99.65% | 0.35% | 91.50% | 3.88 |
| Crossed | 99.35% | 0.65% | 83.65% | 4.25 |
| Block-heavy | 98.85% | 1.15% | 75.55% | 4.43 |
| Serial | 99.45% | 0.55% | 89.45% | 3.96 |

Each row uses 2,000 simulated responses. Width and the assumed +3 slope are in metres per 10 m of mixed-layer change. [All 12 aggregate rows](as_supplied.csv) were transcribed programmatically from the successful job. [Workflow artifact](https://github.com/zuizui0223/mina/actions/runs/50560385409/artifacts/17350201940) ZIP SHA-256 32285bc688b71d9440e11cef2055e6fed4650e6228537fbbc09cc6beb3f41e04.

Before any empirical analysis, resolve GPS, TDR and marine UTC evidence and release equivalence as documented in the [source review](../signy_daily/pre_score_review.md). Rebuild and recalibrate if these change the design. Preserve the failed original test and document B2 separately before looking at any empirical slope. Do not generalize to new seasons or interpret simulation results as observed behaviour.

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
