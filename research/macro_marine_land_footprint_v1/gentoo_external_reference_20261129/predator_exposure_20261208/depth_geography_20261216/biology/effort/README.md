# B.7 | Number and sequence of qualifying dives
Use Python 3.12, NumPy, SciPy, pandas 2.2 and matplotlib from the parent of effort/, reach/, bio/ and B/. The previous author package layout is retained. Run these commands with assertions enabled.

    sha256sum -c effort/design.sha256
    python effort/series.py
    OPENBLAS_NUM_THREADS=1 python effort/weights.py "$CLIMATE"
    python effort/analyze.py
    python effort/window.py
    python effort/contiguous.py
    python effort/plot.py

The first two Python commands rebuild derived input files from the original BAS sources and the climate archive described in reach/README.md. The review package includes the derived series.npz and weights.csv.gz, allowing the last four commands to run without external downloads. The ordered event series contain approximate depths without coordinates. The weights file tabulates the shallowest matching high-emissions layer at the original radius, including infinity for no match. Analyses are conditional on B.6 reference groups. Values describe model matches and do not measure prey availability. The ordered-window and all-start-position checks were conducted after reviewing first/last differences. The latter weights every starting position equally within a deployment, not across deployments. Missing GPS and pressure intervals mean that ordered peaks can span gaps.
