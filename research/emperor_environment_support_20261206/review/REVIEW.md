# Independent scoped review — 6 December 2026

Reviewed `PROTOCOL.md`, `audit_environment.py` and `observation_support/audit_observation_support.py`. No abundance or colony-area magnitudes were displayed or analyzed. `check_support.py` preserves the independently executed geometric and sanitized-support checks; `review_checks.json` pins the implementation and inspected inputs used by its latest execution.

## Findings requiring precise wording or implementation alignment

1. The initial protocol said to enumerate a fixed 30-km candidate radius, while the initial `exact_nearest` implementation used a geodesic upper bound derived from the spherical nearest point. The adaptive method can return the correct nearest point, but the record must match the implementation. The parent plans `max(30 km, upper bound + tolerance)` enumeration, which preserves the original 25-km acceptance rule.
2. The initial `chord` comment claimed 6,350 km was below the minimum WGS84 local curvature radius globally. That global statement is false near the equator, although 6,350 km is conservative for the southern local domain used here. The parent plans the globally conservative 6,330-km candidate denominator; the acceptance distances remain WGS84 distances and are unchanged.
3. A nearest-wet-cell correspondence within 25 km does not test whether the connecting path crosses a peninsula or an ice shelf. The original phrase “No land bridging” overstated the guarantee. This is a data-grid support audit; physical connectivity/foraging accessibility is not tested. No extra connectivity model is needed to complete this audit.
4. The previous chat's region count table was incorrect for two labels. The fixed source roster has seven Bellingshausen Sea colonies and five Dronning Maud Land colonies, rather than six in each. Total 50 colonies and eight region labels are unchanged.

## Checks actually executed

- Deterministic synthetic sample: 5,005 grid points and 58 targets between 50 and 80 degrees south, including date-line and duplicated-point cases. The code's nearest distances agreed with complete WGS84 enumeration with maximum difference 0 km.
- Candidate completeness at 25, 50, 100 and 200 km: 232 finite-sample checks, no omitted WGS84 neighbours.
- Independently rebuilt binary observations from `record_inclusion_audit.csv`: 401 observed colony-years, 35 colonies with at least eight observed years, and 308 adjacent observed-year pairs. All agree with the colony summaries.
- Source-inclusion code review: numeric count/area values are reduced to availability and (for the existing late-satellite rule) zero flags. Actual observation support is not inferred from a latent model's complete annual panel. The separate source-audit agent confirmed that the pinned aerial preprocessing contains no additional accuracy/vantage/remove filter, and source date fields match the recorded year/month/day construction.

## Interpretation limits to preserve

The fixed denominator is a set of OSI marine sample centres, not an exact measure of water area available to the birds. Joint support at mapped OSI centres does not establish complete monthly support at every native GLORYS wet cell. A filled reanalysis does not establish local in situ measurements. Quality/interpolation status flags are retained; they need explicit interpretation if subsequent modeling claims direct observed conditions. Different exclusion-reason counts can overlap and must not be summed as an exclusive partition unless explicitly constructed that way. Geographic fast-ice regions are validation blocks, not proven independent biological populations.

No abundance coefficient, forecast, or species comparison was reviewed or executed. The review is limited to the support audit. Run the compact check script once after the parent applies the documented corrections to update the pinned receipt; broader optional testing is unnecessary.
