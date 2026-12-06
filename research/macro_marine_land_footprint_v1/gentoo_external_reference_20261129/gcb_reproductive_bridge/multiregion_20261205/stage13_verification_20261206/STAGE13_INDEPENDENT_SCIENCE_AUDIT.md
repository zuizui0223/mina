# Stage 13 independent science and implementation audit

**Outcome: no blocking discrepancy found.** Audited source commit: `809e111ceca845c199b0177816d35a2db9c03ee2`, repository `zuizui0223/mina`. Audit completed 2026-12-06. No repository mutation, biological fit, correspondence, or eligibility promotion was performed by this review.

## Definition and code

Read `STAGE13_HISTORICAL_COMPOUND_GATE.md`, `stage13_compound_diagnostic.py`, `stage13_historical_compound_features.py`, the Stage 12 extractor, and the original GCB `directional_local_obstruction.py` and `directional_joint_geographic.py`, all at the audited commit.

The implementation agrees with the frozen definition: per-local-centre 1995–2004 December mean queries, target-year absolute December candidates, candidate-minus-query direction, fixed scales `[0.10, 0.25, 0.10]`, minimum local signed-bound violation count, and the joint condition `K >= 2` plus absence of any strict wide analogue. Every local candidate is considered. The minimum/maximum mask shortcut correctly tests whether all minimum-cardinality masks are identical; duplicate locations with the same mask do not create alternative patterns. SST upper plus SSS lower is bitmask 24. The M3 previous-year column uses absolute compound mass and the change column uses its consecutive-year difference.

The extraction code replays prior outputs at absolute tolerance `1e-11`, then merges M3 into the original archived M1/M2 columns. It requires exact preservation of those original numerical columns before and after CSV serialization. The root artifact verifier separately checks the actual exported values and serialized text; those artifact-preservation checks are not claimed as additional work performed by this sub-review.

## Independent checks and reproducibility

`verify_independent_oracle.py` first verifies the Git blob SHA of each of the three source files. It uses local snapshots in `source/` when present; in the repository it defaults to the original source files in the parent directory. It imports only the diagnostic; the two extractors are parsed as syntax trees, never executed.

1. The diagnostic's **eight bundled edge cases pass**.
2. An independent Python-set oracle checks **6,606 cases**. Candidate vectors are the 27 elements of `{-2, 0, 2}^3`. Enumerate every unordered subset of one, two, or three distinct candidate vectors. For each subset, evaluate two wide domains: identical to the local domain, or the local domain plus a zero vector that supplies a strict match. The exact count is `2 × [C(27,1) + C(27,2) + C(27,3)] = 2 × (27 + 351 + 2,925) = 6,606`. Each case contains one query and uses multiplier 1. The independent oracle builds signed violation sets, minimum cardinality, and distinct minimal sets without using the implementation's bit masks. **All 14 output metrics agree in every case**.
3. The Stage 13 `native()` abstract syntax tree equals Stage 12's after removing exactly one `compound_rows = []` initialization, one `compound_rows.extend(compound.series(...))` hook, and one final `pd.DataFrame(compound_rows)` return item. The normalizer asserts those exact three removals. AST comparison ignores source-location metadata, comments, and formatting; all remaining executable syntax must match.

Example invocation from the repository's `multiregion_20261205` directory, after extracting the original Stage 13 archive into `stage13_artifact/`:

```bash
PYTHONDONTWRITEBYTECODE=1 python stage13_verification_20261206/verify_independent_oracle.py \
  --observed-csv stage13_artifact/historical_compound_by_site_year_scale.csv \
  --output independent_oracle_receipt.json
```

The observed CSV argument is optional and accepts any actual artifact path. Source arguments `--diagnostic`, `--stage12`, and `--stage13` can override the relative defaults; their contents must retain the pinned blob hashes. The machine-readable execution receipt is `independent_oracle_receipt.json`. The repository stores the verifier and receipt alongside this report and retains the original extraction source files in their existing parent directory.

## Observed export and interpretation

Inspected all **1,800** unique site/year/scale rows, covering **1995–2018** and multipliers **0.5, 1, and 2**, in `historical_compound_by_site_year_scale.csv` (SHA256 `8fe2c73baf37e984a6a442a14aad780b29d0981859a92b8e41ffc92e541b8b51`). Both unique warming–freshening metrics are exactly zero in every row. Standard-scale positive compound mass during 2005–2018 occurs in Pointe Géologie in 2005, 2010, 2011, 2012, 2013, and 2016, and in Signy in 2010 and 2012.

The zero finding means no query has **SST upper plus SSS lower as its unique minimum-cardinality pair**. It does not establish that warming and freshening never coexist, that the pair never belongs to an alternative minimum set, or that the future GCB result is falsified. The export does not contain every signed-pattern frequency, so this review cannot attribute positive compound mass to another named sign pair. The historical mean-to-annual estimator and future climatology-to-climatology estimator are not numerically interchangeable. These are two regional physical systems, not 25 independent regional biological replicates.

## Scope limits and repository instructions

This audit **does not independently recompute the real diagnostic from original OSI/GLORYS arrays**. It verifies the source definition, extraction-code preservation, finite synthetic state space, and selected derived CSV observations. Synthetic enumeration is not exhaustive over all floating-point inputs or arbitrary candidate arrays. Stage 12 mean/contrast/geometry replay is not a per-cell checksum proof for every GLORYS field. Independent physical-product comparison and direct salinity validation remain unresolved.

Read directory listings at the repository root and every ancestor down to `research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/gcb_reproductive_bridge/multiregion_20261205` at the audited commit: six locations in total, with no `AGENTS.md` present. The user's supplied project instructions continue to apply.
