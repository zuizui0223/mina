# Emperor penguin environment support audit — 6 December 2026

## Scope and sequence

The user authorized a final public-data feasibility check before any emperor penguin abundance–environment fit. This record operationalizes the provisional thresholds in the conversation. They are project decisions, not thresholds established by the literature. Parent work is `analysis/adelie-reproduction-multiregion-20261205`, commit `809e111ceca845c199b0177816d35a2db9c03ee2`.

1. Audit marine spatial and temporal support at all 50 source colonies using approximate source `lat`/`lon`, never the suspect image-centroid means.
2. Audit actual observation years from source inclusion flags, without displaying or analyzing abundance or colony-area magnitudes.
3. Audit the separate strength of EN4 observational constraints, and availability of annual fast-ice data. A filled reanalysis grid is not a local measurement.
4. Only a complete, defensible joint panel can enter a separately frozen ecological model. No abundance file or fitted abundance summary enters this physical audit; no ecological coefficient or future biological prediction is produced by it.

The literature and dataset abstracts may display previously published aggregate results. They are not used to choose eligibility, radius, thresholds, or a model. Thus this is blind to focal colony abundance values and proposed new associations, not a claim that no prior published result has ever been seen.

## Fixed sources

- LaRue et al. 2024, DOI `10.5061/dryad.m63xsj48v`; author repository `davidiles/EMPE_Global` at commit `13f71112da43c1fd082273677757b41c550457ed`, `data/colony_attributes.csv`. `ice_reg` supplies eight geographic validation blocks. They are fast-ice covariance regions, not eight proven statistically independent populations.
- GLORYS12V1, DOI `10.48670/moi-00021`, original monthly `cmems_mod_glo_phy_my_0.083deg_P1M-m_202311/timeChunked.zarr` store at `https://s3.waw3-1.cloudferro.com/mdl-arco-time-025/arco/GLOBAL_MULTIYEAR_PHY_001_030/`. Use nearest-to-surface elevation, expected `-0.49402499198913574 m`, and native `so` and `thetao` fields. No product/version substitution.
- EUMETSAT OSI SAF OSI-450-a1 v3.1, DOI `10.15770/EUM_SAF_OSI_0023`, original monthly Southern Hemisphere EASE2 25-km NetCDFs at `thredds.met.no`, `ice/conc_450a1_files/monthly/`.
- Separate EN4.2.2 g10 observation-support audit: original snapshot and source criteria recorded in the companion script/receipt. Observation weights measure relative observational influence in the analysis; they are not counts or probabilities of independent in situ observations at a colony.

## Spatial and calendar definitions, fixed before coverage calculation

- Radii 50, 100, 200 km, WGS84 geodesic centre distances, closed outer boundary. The primary radius is 100 km; the other radii are diagnostics and cannot rescue a failed primary screen. A 2-km inner exclusion is retained from the existing local-marine source framework, and must be reported.
- Retrieve all 132 monthly fields January 2008–December 2018. The author model actually uses **2009–2018**, despite a 2008–2018 README description. The additional 2008 calendar is retained only as an exposure/lag coverage audit, not an eleventh biological observation year.
- Fixed GLORYS wet mask: September 2011 surface salinity finite and 20–42. This is the existing project mask; no change based on emperor results. Audit its native cells south of 50°S.
- Fixed spatial denominator: OSI cells classified as marine (land and lake bits both off, valid status) in September 2011, with finite coordinates, within each circle. Do not drop a cell from the denominator because its subsequent time series is missing. This is sample-centre support on a 25-km equal-area grid, not a measured percentage of actual accessible feeding habitat.
- Match each reference OSI marine centre to the nearest native GLORYS wet cell, with WGS84 distance no greater than 25 km. Enumerate all spherical candidates within a conservative 30-km search before accepting/rejecting this 25-km rule. No nearest-cell relocation of a colony, extrapolation or interpolated coastal rescue. Straight-line mapping does not test whether land or an ice shelf interrupts the connection; foraging connectivity is not assessed.
- Valid each month: OSI ice concentration finite, 0–100%, with land/lake bits off and nonmissing flags; GLORYS salinity 20–42 and temperature −4–25°C, finite, at the fixed mapped native cell. Satellite interpolation/quality bits are reported separately; this screen is not a direct-observation guarantee.
- Report native GLORYS wet-cell counts and nearest distance for each radius; additionally report joint mapped-centre support, distinct mapped native cells, full-period common support and monthwise coverage. Missing whole source files are retrieval failures, not ecological missingness or a zero.

## Decision rules

- Primary physical screen at 100 km: at least 80% of the **fixed** OSI marine centres have valid joint support in every audited month, at least 5 common OSI centres, and at least 5 distinct mapped GLORYS cells. The minimum-cell check is inherited from the existing 100-km source pilot and prevents one cell masquerading as a local domain.
- The 80% conversation threshold is thus spatial coverage; also report temporal completion separately. Report both the 132-month audit and the exact 120-month 2009–2018 biological era. No rounding of a sub-80% fraction into a pass.
- Actual biological observations: at least 8 observed years during 2009–2018 using original inclusion flags; report adjacent-year observed pairs. A latent model's complete year grid never establishes observed-year support.
- A provisional multi-region panel requires eligible colonies representing at least 5 of the 8 fixed `ice_reg` regions. Passing this is a feasibility condition only. Independence, environmental collinearity, annual fast-ice support and the observation model still need separate checks.
- EN4 support is a distinct quality diagnostic; apply the established weights threshold 0.1 with transparent spatial denominators. Do not silently substitute EN4 for GLORYS or retroactively convert a diagnostic into a stricter primary gate. Weak observational support limits the permissible salinity claim and must be carried into any subsequent model decision.
- Annual fast ice is required for the proposed breeding-substrate hypothesis. Ordinary sea-ice concentration is not an interchangeable predictor. The original public fast-ice v2.2 ends in February 2018; calendar/season overlap must be made explicit.
- Abundance–environment tests require an uncertainty-aware observation model or joint posterior draws. Marginal annual medians/intervals alone do not supply the covariance of year-to-year changes. No analysis is declared run until its actual inputs, model and outputs exist.

## Recorded limitations

Static approximate colony coordinates can miss annual colony relocation. Straight-line circles do not establish foraging accessibility. Filled GLORYS cells contain modeled fields with assimilated observations, not local salinity samples. Surface-only coverage does not validate conditions at diving depths. The two species have different response measures and histories; this emperor panel alone cannot identify a causal effect of breeding substrate or a comparative difference in climate sensitivity.

## Implementation clarification during review

The conservative spherical candidate radius uses 6330 km (below WGS84 minimum curvature), with at least a 30-km search and a larger search when needed to establish the true nearest wet centre. This affects numerical assurance, not the 25-km mapping rule or any eligibility threshold. The wording about land bridging was narrowed: no coastal extrapolation is performed, but the line between grid centres is not tested against a land/ice-shelf barrier.
