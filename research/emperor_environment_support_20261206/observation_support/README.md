# Actual observation-year support, 6 December 2026

## Result

The source-exact inclusion rules retain measurements for **401 of 500 colony-years**, with **308 adjacent observed-year pairs**. **35 of the 50 colonies** have at least eight actually observed years during **2009–2018**. All eight published fast-ice regions retain at least one such colony. This supports the observational-availability part of the candidate gate; environmental coverage and covariate identifiability remain separate requirements.

The retained records comprise 129 aerial adult surveys and 446 satellite surveys. Multiple measurements in the same colony-year count as one observed year. Missing or model-filled years never count as observed. A genuine zero that survives the original source exclusions counts as an observation.

## Files

- `colony_year_observation_support.csv`: all 50 colonies × 10 years, actual observation presence and number of retained measurements by source.
- `colony_observation_support.csv`: observed-year totals, consecutive-year support, and the at-least-eight-years flag by colony.
- `region_observation_support.csv`: summaries by the eight original fast-ice regions.
- `record_inclusion_audit.csv`: source row, identifier, date and exclusion decision; no count or area magnitudes.
- `observation_support_summary.json` and `input_manifest.json`: totals, checks, exact source rules and pinned input hashes.

## Source and blinding

Source repository: `davidiles/EMPE_Global`, commit `13f71112da43c1fd082273677757b41c550457ed`.

The raw Excel workbooks are kept outside the repository in an opaque cache. The script reduces count/area cells immediately to numeric-availability predicates and, solely for the original satellite absence exclusion, a zero predicate. No abundance/area magnitude, fitted estimate, trend or ecological effect is printed or saved in these results. The source manifest records Git blob hashes and SHA-256 checksums for both workbooks, the colony roster and the original preparation script.

The README's 2008–2018 range differs from the executable preparation code, which sets 2009–2018. This audit follows the executable code. The annual indices in the published model are latent states, so a complete table of estimated indices would not supply this observation-support audit.

## Exact rules and checks

The original code retains adult aerial counts, numeric nonmissing measurements, roster colonies and the specified years. It then applies fixed day-of-year boundaries derived from 2023: DOY 244–334 inclusive, with satellite apparent absences excluded on/after DOY 305. Flagged satellite records are excluded. These DOY rules shift by one calendar day in leap years; a separate literal 1 September–30 November calendar-window sensitivity changed **zero records and zero colony-years** in these inputs. No retained satellite record has an invalid image-quality category for the original JAGS model.

The script contains boundary and magnitude-invariance checks: changing a nonzero outcome's size leaves its support predicates unchanged, while missingness and the source-required zero exclusion retain their distinct meanings. Input hashes and expected source-code expressions are checked before computation.

## Reproduction

Requires Python and `openpyxl`. Download the four source files listed in `input_manifest.json` from the pinned commit, placing them in a separate cache with their basenames. Run:

```bash
python audit_observation_support.py --cache /absolute/path/to/opaque_cache
```

These outputs establish survey support, not ecological independence of the eight regions, precision of the latent abundance change, or a temperature/salinity association.
