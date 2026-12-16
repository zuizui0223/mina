# B.4 | Joint search limits
Use Python 3.12, pandas 2.2, NumPy, SciPy, matplotlib and pyproj. Start in the parent of B/, bio/ and joint/. The review bundle contains the necessary summary tables and analysis scripts. The climate archive is a separate input, mina_v011_climate_replay_inputs.zip, with SHA-256 validated at runtime. The original track processing is documented in bio/ and work/. See design.md and addendum.md for the order of decisions. Run with assertions enabled.

    sha256sum -c joint/design.sha256
    OPENBLAS_NUM_THREADS=1 python joint/score.py "$CLIMATE"
    python joint/summary.py
    OPENBLAS_NUM_THREADS=1 python joint/follow.py "$CLIMATE"
    python joint/validate.py
    python joint/plot.py

All gains use all reference conditions as denominator. In means.csv, depth and range overlap by either. The sum of depth_only, range_only, either, need_both and residual equals loss. The expectation under permutation uses the fraction of eligible caps strictly smaller than the minimum required depth. In extra_summary.csv, d25 and r25 use 25 percent expansions for the room and room_clean subsets. Native is the percentage of model × deployment comparisons gaining at least one new native cell, averaged over tiles. SIA denotes Adélie, SIC chinstrap and SIG gentoo. Results refer to the same transferred distributions across tiles regardless of local species occurrence. Individual deployment skeletons, derived tables and manuscripts stay in the author package.
