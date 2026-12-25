# GPS return intervals | B.8
Use the B.7 working layout from the parent of trips/, effort/, B/, joint/ and bio/. Use Python 3.12, numpy, pandas, scipy and pyproj with assertions enabled. See work/REPLAY.md for original BAS tracking archives and joint/README.md for the historical and scenario archive. The manuscript package includes derived intermediates. To rebuild from source or verify the derived files:

    sha256sum -c trips/design.sha256
    python trips/segment.py
    python trips/analyze.py
    OPENBLAS_NUM_THREADS=1 python trips/restrict.py "$CLIMATE"
    python trips/check.py

The first and third commands rebuild segments.csv and radii.csv.gz and can be skipped for an offline replay from derived inputs. The second uses the B.7 event series and depth weights. It computes the probability of at least ten qualifying peaks under sampling without replacement with the observed excursion count. The final script verifies recovery before applying the smaller radius against the independent B.7 depth-weight calculation, then compares both radius choices on common support. Ignore unsupported rows in radii.csv.gz for the restricted-radius result. Each analysis keeps the original initial reference classes. Individual-level files and model outputs stay in the review bundle. Intervals are inferred from GPS near the island. They are not confirmed feeding events. Distances for segmentation refer to Gourlay Point. Search radii refer to the original first fix for compatibility with B.7.
