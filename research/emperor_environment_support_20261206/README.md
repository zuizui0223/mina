# Emperor penguin public-data check

## Current result

The primary marine-grid and actual-observation screen passes at **30 colonies in eight predefined fast-ice regions**. Adding the separately frozen annual fast-ice support rule leaves **27 colonies, still in all eight regions**, for the biological model. The source observation calendar is **2009–2018**, not 2008–2018. This is a feasibility result; it does not establish an abundance–environment association.

| Radius | Marine support passes / 50 | Also has at least eight actual observation years | Regions represented | Adjacent years with observations at both ends |
|---|---:|---:|---:|---:|
| 50 km, diagnostic | 37 | 25 | 8 | 173 |
| **100 km, primary** | **45** | **30** | **8** | **206** |
| 200 km, diagnostic | 46 | 31 | 8 | 213 |

The counts agree for the 132-month 2008–2018 coverage audit and the exact 120-month biological era. The primary 100-km screen requires at least 80% joint support in a fixed marine grid-cell denominator, at least five OSI centres, and at least five distinct mapped GLORYS native cells. The five spatial failures are Beaufort Island, Cape Colbeck, Cape Crozier, Gould and Luitpold. Those failures are spatial; no selected common cell failed the monthly validity tests.

## Work sequence

1. **Completed:** original-source marine-grid geometry, monthly coverage and actual survey-year availability, without displaying or fitting focal abundance magnitudes.
2. **Completed:** separate EN4 observation-influence diagnostic and temperature/salinity/sea-ice design diagnostics.
3. **Completed:** annual native fast-ice extraction: 450 colony-years and 10,800 source windows, with no unknown classification labels. JASN (Jason), LAZA (Lazarev) and STCB (Stancomb) fail the all-year local marine-domain rule and are excluded from the original 30. A fast-ice metric undefined because the fixed local buffer contains no marine cells remains missing; no radius or location rescue is allowed.
4. **Prepared separately:** freeze and execute the joint observation/process model only after the environmental design is complete. Inspect all coefficients, numerical diagnostics, observation-type predictive checks and eight region deletions.

The physical screen was fixed in `PROTOCOL.md` before computation. The first remote commit preserves that snapshot; this is not an external preregistration. Previously published aggregate results may appear in source abstracts. The masking claim is limited to focal response magnitudes and proposed new associations during source eligibility and environmental specification.

## What the completed diagnostics establish

At 100 km all 50 colony domains contain native EN4 surface temperature/salinity cells, and all meet the declared observation-weight diagnostic in at least nine complete calendar years of 2008–2018. EN4 weights describe relative observational influence in an objective analysis. They are neither local profile counts nor evidence that coastal salinity was directly measured at each colony. They cannot rescue a failure in the separate OSI–GLORYS common-mask criterion.

For the 30-colony panel, the three environmental columns have full rank before adding annual fast ice. Calendar-year within-colony VIFs are 1.88 (temperature), 1.09 (salinity) and 1.99 (ordinary sea-ice concentration). After also removing common year effects, their VIFs are 1.90, 1.20 and 1.93. All declared alternative seasonal diagnostics are retained. These calculations diagnose numerical redundancy, not biological power or independent causal forcing.

## Interpretation limits

- GLORYS and EN4 are model/analysis fields. The present audit does not solve the lack of direct near-colony salinity observations.
- Equal-area sample-centre coverage is not a percentage of accessible foraging habitat. Straight-line source-cell matching does not check land or ice-shelf barriers, actual foraging tracks, or diving-depth conditions.
- The eight source regions are fast-ice covariance regions, not eight proven independent penguin populations. Some regions have only one jointly eligible colony.
- The satellite response is seasonal adult attendance inferred from colony area, with observation error and occupancy. It is not breeding success, chick production, survival or recruitment.
- Fast ice and ordinary sea-ice concentration are distinct. The original fast-ice series ends in February 2018; 2009–2017 exposures can be paired with transitions ending in 2010–2018 without inventing a 2018 breeding-season value.
- An emperor-only panel does not identify a species-by-breeding-substrate effect or validate future climate projections.

## Files

| Location | Contents |
|---|---|
| `PROTOCOL.md`, `audit_environment.py` | Fixed physical-support specification and implementation |
| `joint_support_summary.json`, `joint_colony_support.csv`, `joint_region_support.csv` | Joint physical/actual-survey support and complete roster |
| `mapping.csv`, `monthly_coverage.csv`, `colony_coverage.csv` | Exact source-cell mapping and monthly denominators |
| `source_receipts.json`, `sources/` | Source pins, metadata and byte hashes |
| `native_decode_verification.json`, `replay_verification.json`, `review/` | Independent native-decoding, geodesic and replay checks |
| `observation_support/` | Original inclusion rules and availability flags; no focal response magnitudes |
| `en4/` | Separate EN4 observation-influence audit and independent verification |
| `environment_diagnostics/` | All declared temperature/salinity/SIC diagnostics and exact derived means |
| `fastice_source/` | Native 1-km annual fast-ice source audit and local descriptor |
| `model/` | Separately frozen observation/process model, execution code and results when run |

The native decode comparison matched all finite values and missing masks exactly in three complete southern fields. Re-running the geometry and coverage from verified cached bytes reproduced all seven primary CSV/JSON outputs byte for byte and every saved mask array exactly. EN4 and environmental means were independently reconstructed using different calculation routes; their maximum numerical differences were below 8e-11.

## Original sources and attribution

- LaRue et al. 2024, [Dryad data](https://doi.org/10.5061/dryad.m63xsj48v), author code/data revision [`13f71112da43c1fd082273677757b41c550457ed`](https://github.com/davidiles/EMPE_Global/tree/13f71112da43c1fd082273677757b41c550457ed).
- Copernicus Marine, [GLORYS12V1](https://doi.org/10.48670/moi-00021), pinned original monthly `202311` store, surface depth 0.494025 m.
- EUMETSAT OSI SAF, [OSI-450-a1 v3.1](https://doi.org/10.15770/EUM_SAF_OSI_0023), original Southern Hemisphere monthly 25-km data.
- Met Office, [EN4.2.2 analysis format](https://www.metoffice.gov.uk/hadobs/en4/en4-2-2-analysis-file-format.html) and [interpretation guidance](https://www.metoffice.gov.uk/hadobs/en4/FAQ.html), pinned g10 snapshot documented under `en4/`.
- Fraser et al., [circum-Antarctic fast-ice data](https://doi.org/10.26179/5d267d1ceb60c), and [regional/persistence methodology](https://doi.org/10.5194/tc-15-5061-2021).

Large original source caches and transient runtimes are outside the repository. Exact retrieval receipts and code make those intermediates reproducible.
