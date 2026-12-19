# Signy B | Day-to-day mixed-layer coupling

[Fixed plan](../signy_behaviour_plan/README.md) · [Pre-access ceiling](../signy_b_coverage_results/) · [Daily workflow](../../.github/workflows/signy-b-daily.yml) · [Audit run](https://github.com/zuizui0223/mina/actions/runs/50555206190)

## Status on 20 December 2026

The reference route uses Copernicus Marine GLORYS12V1, cmems_mod_glo_phy_my_0.083deg_P1D-m version 202311. The catalogue was accessible. The two Actions secrets COPERNICUSMARINE_SERVICE_USERNAME and COPERNICUSMARINE_SERVICE_PASSWORD were absent. No reference subset or empirical slope was produced. Never put passwords in files, issues or chat. Runner success includes checks that report unavailable inputs.

The runner verified the BAS inputs and existing peak counts. Synthetic tests covered missing dates and land, five-dive cutoffs, weight totals, rank, known slope, crossed resampling, season omissions, leap day and calendar gaps. The variable and grid checks must still pass on real reference NetCDF files.

## What the code does

[run_b.py](run_b.py) preserves the first tied peak and its assigned fix. [model.py](model.py) chooses the nearest WGS84 centre before validating its mixed layer, without substituting another cell. Aggregation uses the date of the peak, at least five dives per deployment and cell on each date, and adjacent dates only. The weighted slope uses metres per 10 m of mixed-layer change with the distance, solar time and season controls in the plan. The two cluster draws use NumPy PCG64 seed 20261218 with 9,999 replicates. Replicates lacking full rank are excluded. No slope is released if any feasibility or validity requirement fails.

## Required evidence before inference

The original Signy timestamp headers do not specify the time zone. Verify all four seasons for GPS and TDR with authoritative documentation and check the marine daily time axis. Only after this review add utc_evidence.json here with keys gps, tdr and glorys. Each entry requires time_basis UTC, an https reference, a verification note and seasons [2011,2013,2015,2018]. The code checks structure. The scientific review must verify the sources. Any clock conversion would need a dated amendment before analysis. Review the run log for the marine file checksums and metadata. The GCB-08 manuscript is unchanged.

## Independent public coverage check

[NCAR GDEX d010049](https://doi.org/10.5065/3NSD-QP06) provides public daily GLORYS12V1 data. The [availability probe](https://github.com/zuizui0223/mina/actions/runs/50555276426) read four December dates. The [conditional audit](../signy_gdex/) uses only the support of the supplied dates, without passing dive depths to the marine comparison. Equivalence to the exact reference release is unconfirmed. This check cannot be used as a substitute for the fixed model.
