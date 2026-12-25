# Reproduce the gentoo nest-count validation offline

Unzip `offline_inputs.zip` into an empty directory and run the following command from that directory. A Python 3.12 environment with NumPy, pandas, SciPy and pyproj is required. All data and analysis code for the validation are included.

```bash
python bioval/run_all.py
```

To extract and execute in one command while starting from an existing checkout, run:

```bash
python bioval/run_all.py --archive bioval/offline_inputs.zip --directory ./gentoo_validation_replay
```

The runner verifies every input and code file against `manifest.sha256`, reconstructs the MAPPPD count cohorts and 69 dated external breeding records, recalculates the two climate scores and historical polynya exposure, and reruns the primary comparisons, spatial restrictions, paired difference test, and strict 2024–2025 check. Independent code verifies the primary site slopes, within-block pair rankings, permutation probabilities and polynya result. The archive carries frozen MAPPPD v5 source files, four original GitHub Actions artifact ZIPs, and the tables of external reference positions and source-derived climate. Rebuilding satellite and ocean reanalysis from their global native fields is outside this offline validation.

The regional breeding records in `sources/herman_positive_sites.csv` were derived from the ‘Global Data’ sheet of Electronic Supplementary Material 1 to Herman et al. (2020). The table retains the publisher’s worksheet row, locality, year, reported count, and original study citation for each extracted record. The SHA-256 of the source workbook, `Herman2020_ESM1.xlsx`, is `fa8e972aa0b86108fc072394a8dec377dbf4d14f98c9a0b40f9259f27be4db66`. The publisher distributes the original workbook with the paper. This replay uses the archived derived records. [Publisher and supplementary material](https://doi.org/10.1007/s00300-020-02759-3)

A successful run writes `bioval/replay_pass.json` with the numerical checks and output hashes.

| Check | Expected |
|---|---|
| Primary eligible data | 27 sites, 17 tiles, 114 site-seasons and 5 blocks |
| Within-block comparison | 26 sites, 16 tiles, 4 informative blocks and 29 pairs |
| Concordance with subsequent nest-count trends | Sea ice 0.6250 (14/29 pairs), three climate variables 0.3833 (13/29), past polynya area 0.3667 (12/29). Concordances weight blocks equally. |
| Exact two-sided probabilities | Sea ice 0.5212693, three climate variables 0.5533102, past polynya area 0.4895891. Each null distribution has 1,036,800 permutations. |
| Paired three-variable minus sea-ice comparison | −0.2416667, exact two-sided p = 0.5583333. Five pairs correctly ordered by the joint predictor alone, six by sea ice alone. |
| Strict 2024–2025 check | 5 observed sites, 3 comparable within a single block, 2 concordant pairs out of 3 for each predictor and reference set. |

The expected values are checks on a historical reanalysis. See `bioval/PROTOCOL.md` and the counts, climate and polynya README files for source semantics, sampling support and limits of inference.
