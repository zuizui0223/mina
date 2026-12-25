# B.5 | Controls and reference subsets
Run from a directory containing B, joint, bio and equal. First follow joint/README.md through validate.py or use the bundled extra_support.csv and extra.csv. CLIMATE is the separately held mina_v011_climate_replay_inputs.zip used in B.4. Keep assertions enabled.

    sha256sum -c equal/design.sha256
    OPENBLAS_NUM_THREADS=1 python equal/control.py "$CLIMATE"
    python equal/check.py
    OPENBLAS_NUM_THREADS=1 python equal/common.py "$CLIMATE"
    python equal/split.py
    python equal/figure.py

The first pair of scripts reproduces B.4 and computes expected gains after equalising the numbers of additional candidates. The second pair partitions the 25% expansion by the initial scenario-specific availability of each reference. In partition.csv the leading M or H identifies moderate or high emissions. D and R mean depth and radius gains before thinning, E and F their count-controlled equivalents. All fields use percentage points of all references except conditional_checks.csv, which uses percentages within each unmatched class. The denominators are weighted separately for each species. SIA is Adélie and SIC is chinstrap. The two analyses reuse the same climate fields. A zero contribution is assigned when the initial search already contained a match. See design.md and denominator.md for the sequence of decisions.
