# Stage 13 — historical compound climate features: executed and independently audited

**Current state, 2026-12-06:** Stage 13 is complete. The fixed M3 physical diagnostic has been computed for all 25 retained source points in two regional systems, and appended to the 325 existing climate-only transitions. Independent output checks and the separate mathematical implementation review passed. Verified biologically eligible matched regions remain **zero**. The next scientific dependency is comparable original annual reproductive data with an approved endpoint and footprint; this result does not authorize a reproductive model fit.

## 1. Execution and provenance

- Frozen definition: `STAGE13_HISTORICAL_COMPOUND_GATE.md`, introduced at `9332b2d7abb559137f64565c4e073d50245c02e6`.
- Executed head: `809e111ceca845c199b0177816d35a2db9c03ee2` on `analysis/adelie-reproduction-multiregion-20261205`.
- [Run 47641781007](https://github.com/zuizui0223/mina/actions/runs/47641781007), job `146057571257`, completed successfully. Run completion recorded at **2026-12-06 20:05:43 JST** (11:05:43 UTC).
- Artifact `15983853453`, `adelie-stage13-historical-compound-features`, 25,413 bytes; original Actions retention ends 2027-01-05 20:05:39 JST.
- ZIP SHA256: `5477fad1ded600eeb71f0d25572f754eb80621d3066bfbda5f1558d527100b88`.
- Stage 12 input ZIP SHA256: `a263d4b22420cb8d3833ae33ec0adc2173ea3e04a9cf09ebb6643a58f97001bb`.

The seven-member Stage 13 archive contains the site/year/scale metrics, regional/year/scale metrics, complete M1/M2/M3 feature table, support replay, source/use notice, receipt, and complete SHA256 manifest. Only derived physical inputs are exported. The independent verification receipt records each member's hash.

## 2. Definition and observed physical result

For each fixed source point, queries are the separate local-centre December climatologies for 1995–2004. Candidates are absolute December conditions in each year 1995–2018. The direction is candidate minus historical query. Local and wide search domains are 2–100 km and 2–1000 km from the same source point.

At each query, K is the minimum number of signed matching bounds that must be relaxed across all local candidates. U_C is the equal-area query-centre fraction satisfying both K >= 2 and no strict three-variable match anywhere in the wide domain. Standard tolerances are SIC 0.10 fraction, near-surface potential temperature 0.25 degrees C, and salinity 0.10 source units, with the frozen inclusive numerical guard. M3 uses absolute U_C(t-1) and U_C(t)-U_C(t-1); the previous-year mass is not baseline-subtracted.

The following summaries first average source-point fractions equally within each system, then average the 14 Decembers from 2005 through 2018. Percentages describe physical query fractions, not breeding success, demographic loss, usable habitat area, or movement capacity.

| System | Source points | Mean U_C | Annual U_C range | Nonzero years | Mean local K >= 2 | Mean compound recovered in wide domain |
|---|---:|---:|---:|---:|---:|---:|
| Pointe Geologie | 21 | 8.9274% | 0–32.2540% | 6 / 14 | 43.5420% | 34.6145% |
| Signy | 4 | 4.8508% | 0–63.6332% | 2 / 14 | 22.1538% | 17.3029% |

The last two columns decompose the local compound fraction into wide-domain recovery and U_C. They share the same full-query denominator; they are not conditional recovery rates. Wide strict availability averages 88.4807% at Pointe and 78.5351% at Signy.

Standard-scale nonzero regional values are:

| System | December year | U_C |
|---|---:|---:|
| Pointe Geologie | 2005 | 4.0317% |
| Pointe Geologie | 2010 | 20.1587% |
| Pointe Geologie | 2011 | 32.2540% |
| Pointe Geologie | 2012 | 32.2540% |
| Pointe Geologie | 2013 | 12.0952% |
| Pointe Geologie | 2016 | 24.1905% |
| Signy | 2010 | 4.2784% |
| Signy | 2012 | 63.6332% |

The sample SD of the 13 adjacent changes in regional U_C is 0.1381635879 at Pointe and 0.2603680252 at Signy (fractions; equivalently 13.8164 and 26.0368 percentage points). These are descriptive variability summaries, not uncertainty estimates or tests.

### Frozen tolerance sensitivity

Each multiplier applies jointly to all three tolerance widths. The primary feature remains the predeclared 1x setting.

| System | 0.5x mean U_C / nonzero years | 1x mean U_C / nonzero years | 2x mean U_C / nonzero years |
|---|---:|---:|---:|
| Pointe Geologie | 32.5420% / 13 | 8.9274% / 6 | 0.8639% / 2 |
| Signy | 29.1463% / 14 | 4.8508% / 2 | 0.1528% / 1 |

The magnitude is sensitive to tolerance width. Wider tolerances increase strict analogue availability and decrease compound-unmatched mass, as independently verified for all 600 site/year series. These sensitivity values do not establish biological robustness or justify selecting a different primary tolerance.

### Signed-pattern limitation

`unique_warming_freshening` and its wide-unmatched subset are exactly zero in all **1,800** site/year/scale rows. This includes reference-period individual years. The precise finding is absence of a **unique minimum-cardinality SST-upper + SSS-lower pattern** under this historical estimator. Warming/freshening co-occurrence and membership of this pair among alternative minimum patterns are not identified by that zero. The export does not contain all signed-pattern frequencies, so the remaining compound mass cannot be assigned to another particular pair from these tables.

The historical comparison is a decade climatology against individual Decembers. It is not numerically interchangeable with the GCB future climatology-to-climatology estimand, and reference-period individual years can have nonzero U_C. A climatology compared against itself passed the required 100% availability / zero-compound check in the workflow. This result does not validate or falsify the future GCB directional signature.

## 3. What was verified

The workflow replayed all 600 Stage 12 annual rows, 325 original contrast rows, 50 support rows and 708 local mapping records to absolute tolerance 1e-11. It also checked the original 24 OSI file hashes, grid, fixed masks, mapping, units, source coordinates, strict matches and minimum violation counts. The successful run's receipt records these execution checks.

The separate offline audit, [verify_stage13_artifacts.py](stage13_verification_20261206/verify_stage13_artifacts.py), checked:

1. Both pinned archive SHA256 values, every ZIP CRC, every manifest hash, and complete manifest coverage.
2. Exact equality of all original M1/M2 columns in 325 rows, including both parsed numeric values and original textual CSV cell values; exact equality of all 50 support rows; preserved source receipt and attribution.
3. All 1,800 expected unique site/year/scale keys, finite values, correct local/wide centre counts, probability bounds, integer-centre fractions, six partition identities and subset inequalities.
4. All 144 regional aggregates and all six system/scale summary sets recomputed from exported site rows; 600 monotonic scale series; both M3 fields reconstructed for every one of the 325 transitions.

An independent reviewer also found no implementation blocker, checked the eight bundled cases, and compared all 14 metrics against a separate set-based oracle in 6,606 cases. Those cases enumerate every one-, two-, and three-candidate subset of the 27 {-2,0,2}^3 states, with and without an added strict wide match. After removing only the M3 list initialization, compound hook and extra return field, AST comparison found the Stage 13 native extraction function identical to Stage 12. The accompanying [independent audit report](stage13_verification_20261206/STAGE13_INDEPENDENT_SCIENCE_AUDIT.md) and [script](stage13_verification_20261206/verify_independent_oracle.py) preserve this check. Machine-readable evidence is in the [output-audit receipt](stage13_verification_20261206/stage13_independent_verification.json) and [oracle receipt](stage13_verification_20261206/independent_oracle_receipt.json).

**Verification boundary:** the local offline audit did not independently download and recompute the original environmental grids. Field extraction and replay were performed by the pinned successful workflow. Stage 12 replay covers exported annual means, contrasts, support and geometry; it is not an independent checksum of every GLORYS field value. No alternative product or direct observed-salinity comparison has been completed.

To reproduce the output audit from this directory with the two original archives:

```bash
python stage13_verification_20261206/verify_stage13_artifacts.py adelie_stage12_historical_climate_features.zip adelie_stage13_historical_compound_features.zip verification.json
```

## 4. Current gate and next dependency

- **Complete:** physical M1/M2/M3 inputs for 25 candidate source points in two systems; 1,800 annual site/year/scale rows, 144 regional/year/scale rows, and 325 climate-only annual transitions ending 2006–2018.
- **Unresolved:** original annual reproductive source values, comparable denominators/count stages, stable and approved source footprints, independent physical-product comparison, and direct salinity validation.
- **Eligibility unchanged:** zero verified matched biological regions. The original requirements remain at least five independent regional groups, at least six consecutive-year contrasts per group, at least 30 distinct region/year contrasts, and at least three broad sectors, with the frozen regrouping sensitivity.
- **Next action:** resolve annual biological source tables and endpoint/footprint compatibility against the frozen protocol before preparing any response-data join. Pointe's 21 source points remain the earlier Meheust subcolonies and must not be attached to the six-island Viollat aggregate without a justified matching footprint.

The 25 points and 325 feature rows are not independent geographic replicates or verified reproductive contrasts. No response data were read, no M1/M2/M3 predictive gain was estimated, and no model was fitted. The GCB v0.6 manuscript, main branch, original thresholds and earlier biological results remain unchanged. No correspondence was sent.
