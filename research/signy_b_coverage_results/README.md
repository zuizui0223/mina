# Signy B | Pre-access coverage, 20 December 2026

[Fixed plan](../signy_behaviour_plan/README.md) · [Code](../signy_b_coverage/coverage_check.py) · [Workflow](../../.github/workflows/signy-b-coverage.yml)

## Result

[GitHub Actions 50554589225](https://github.com/zuizui0223/mina/actions/runs/50554589225) at 0a23afd0df0ee4355bc1b0392c38801cc9145a98 verified all 325 source records and metadata. [Aggregate results](coverage.csv)

The nominal grid retains 407 potential consecutive-day comparisons from 90 of 105 deployments in four seasons. They span 89 later dates, 60 grid cells and 24 seven-day blocks. There are 338 distinct cell transitions before the ocean-change criterion. The known counts justify pursuing the daily subset. They cannot establish the 2 m criterion. The block margin is only four. The 2018/19 season supplies 274 of 407 pairs and 54 of 90 deployments. Preserve equal total weight by deployment and the planned season omissions.

## Interpretation

This feasibility audit uses Signy chinstrap deployments irrespective of A eligibility and maximum depth. It does not test behaviour against ocean conditions. The workflow checks the source manifest, runs the archived B1a baseline, verifies 111 of 150 deployments overall and 81 of 105 chinstrap deployments with ten band maxima, and checks 6,245 chinstrap band maxima. Only aggregate results leave the runner.

For each eligible peak we take the associated GPS fix within five minutes under the archived selection rules. The day is the peak timestamp's calendar date as supplied, provisionally interpreted as UTC. Retain at least five dives per deployment, cell and date on each of two successive dates. Pairs may overlap. Assign the later day to seven-day blocks starting on 1970-01-01. Count blocks and later dates across all deployments without double counting. Season labels give the starting year. A deployment is not necessarily a unique bird.

The first row ignores space, bounding deployments, seasons, dates and blocks under this time convention. The second uses [nominal GLORYS12 centres](https://documentation.marine.copernicus.eu/PUM/CMEMS-GLO-PUM-001-030.pdf) at integer multiples of 1/12 degree, nearest WGS84 distance within 6 km, ties by latitude then longitude. The distinct cell-pair count deduplicates by cell and later date. It is an upper bound on pairs with absolute mixed-layer change of at least 2 m, conditional on this geometry. No ocean mask, values or credentials are used. Verify actual coordinates, UTC and calendars before any definitive matching. Masking or invalid ocean data can only remove support on the same grid.

The CI success flag indicates successful computation. The fixed criteria require 30 deployments, three seasons, 30 later dates, ten cells, 20 calendar blocks and 20 distinct cell transitions with at least 2 m change. Model rank and bootstrap validity are separate requirements. No slope, p-value or null biological finding follows from this screen.
