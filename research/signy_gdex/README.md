# Signy B | Public GLORYS daily variation audit

[Actions 50555645932](https://github.com/zuizui0223/mina/actions/runs/50555645932) at f0d5a2fcd01a020d78675610ef0ca068f16bf360 · [Plan](PLAN.md) · [Counts](counts.txt) · [Reference model](../signy_daily/README.md)

[NCAR GDEX d010049](https://doi.org/10.5065/3NSD-QP06) supplied 109 daily subsets via OPeNDAP. The workflow checks daily timestamps at noon, product, units, grid, packed limits, mask, offset and scale. The artifact contains the filename and SHA-256 manifest (artifact ZIP SHA-256 d953975fac32ac0c78def2eee6adc77c2c74178f422ec84e6de9e083effda6f6). The first aggregate row reports potential pairs, the second reports pairs after masking. All 407 remained. Among 338 distinct cell-day transitions, 253 (74.9%) had absolute changes of at least 2 m. The criterion of 20 refers to support. Do not filter the regression to large changes.

These are conditional counts using the timestamp dates as supplied. The ocean join does not use dive depths as responses. UTC documentation and resolution of the GDEX versus Copernicus 202311 provenance are outstanding. No empirical regression, rank decision, bootstrap interval or biological inference. No change to GCB-08.
