# B.6 | Depth reached on repeated dives
Use the directory layout and packages in joint/README.md and work/REPLAY.md. For a complete replay run python reach/peaks.py with the original BAS archives as described in work/REPLAY.md. Peak extraction verifies the individual raw files against bio/sources.csv. A Linux environment supporting fork with Python 3.12 is recommended. The review bundle includes the derived peaks.csv. To recompute projections from that table use:

    sha256sum -c reach/design.sha256
    OPENBLAS_NUM_THREADS=1 python reach/project.py "$CLIMATE"
    python reach/report.py
    python reach/figure.py

CLIMATE is the separately held B.4 climate replay archive. The reporting script checks the B.5 25 percent values at the individual deployment × tile × model × reference class level and verifies that full-search loss agrees with the original regional result across classes. The weighted ratio is computed after averaging within tile and model, not by averaging percentages. No denominator is formed from independent birds.

In summary.csv choose subset SIA031 for the Adélie series excluding that anomalous deployment and all for chinstrap. Other deployment labels also indicate deletion of that record. The all row for Adélie retains the original 12 for comparison only. Missing repeated depth is coded as zero additional reach in that diagnostic. A pressure flag excludes a whole record only in clean. D/R/B denote depth, radius and both expansions. Numbers 25 through 100 are percentage increases truncated at both bounds. 999 means the absolute study limits, 100 m and/or 100 km. Values d10_300 and d10_120 use ten peaks, at 300 s or 120 s GPS lag respectively. The initial search limits are unchanged in these sensitivities. pctD25seen is the fraction of incremental depth-only recoveries within the same record's tenth-deepest peak. No model forecasts actual use or prey capture.
