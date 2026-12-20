# B2 source audit and scoring status | 20 December 2026

**Marine correspondence is established for the fields used. The absolute BAS time basis is unresolved. No empirical slope, interval or omission slope was produced.** The original B failure and the scope of the [B2 amendment](AMENDMENT.md) are unchanged.

## Ocean fields

The [catalogue run](https://github.com/zuizui0223/mina/actions/runs/50587527543) resolved the native CMEMS GLOBAL_MULTIYEAR_PHY_001_030, cmems_mod_glo_phy_my_0.083deg_P1D-m release 202311. [Metadata checks](https://github.com/zuizui0223/mina/actions/runs/50587840415) matched all 109 archived GDEX DAS digests. All use a Gregorian calendar with hours since 1950-01-01 00:00:00 and CF-1.4, whose [section 4.4](https://cfconventions.org/Data/cf-conventions/cf-conventions-1.4/build/cf-conventions.html) sets omitted time zones to UTC. Coordinates are at noon UTC.

[Native comparison](https://github.com/zuizui0223/mina/actions/runs/50587968317) used HTTP range reads of NetCDF on the public native CMEMS service. All 109 dates and 18 × 37 subsets matched. Grid coordinates were compared at 1e-5 degrees tolerance. Packed wet values matched and the largest decoded mlotst difference was 0 m over 71,940 valid values. The remaining 654 positions were masked. The claim is limited to the selected variable, area and dates. The [daily comparison](native_comparison.csv) SHA-256 is b1c21f918640385217057b5121145d8c40770b2d64d2b31bdafd2b7e34dd7879.

[As supplied](manifest_0.csv) and [+3 hours](manifest_3.csv) have 96 matching manifest entries in common. The [two extra dates](https://github.com/zuizui0223/mina/actions/runs/50588238656) for +3 h (2016-02-03 and 2016-02-06) also matched with zero difference across 660 valid cells each. No offset was inferred from this.

## BAS clock

The [clock audit](https://github.com/zuizui0223/mina/actions/runs/50587527543) read DateTime by column name in all 224 SIC GPS/TDR files in the baseline manifest. The 111,217 GPS and 38,192,932 TDR timestamp strings were all zone-free. These counts cover the source roster before eligibility filtering. [GPS v2](https://data.bas.ac.uk/full-record.php?id=GB/NERC/BAS/PDC/02019) and [TDR v2](https://data.bas.ac.uk/full-record.php?id=GB/NERC/BAS/PDC/02020) do not identify a time zone. The GMT−2 scheduling of video cameras in [Manco et al. 2022](https://doi.org/10.1093/beheco/arac066) does not establish the exported GPS/TDR time basis. No source-contact request was sent.

## Replayed designs

[GitHub Actions run](https://github.com/zuizui0223/mina/actions/runs/50587677299) predated the final ocean comparison. Its log reports all checks missing at that time. Passing [marine_evidence.json](marine_evidence.json) and the unshifted manifest to the existing source validator now leaves only GPS UTC and TDR UTC missing. This partial evidence has deliberately not been represented as a complete source record. Incorporate it with documented BAS evidence in research/signy_daily/utc_evidence.json only after source review and review the matching manifest. If clocks need correction, revise before scoring and revalidate the design.

| Joint offset | Pairs | Deployments | Blocks | Full rank / 9,999 | Simulated coverage range |
|---|---:|---:|---:|---:|---:|
| 0 h | 407 | 90 | 24 | 9,778 | 98.85–99.65% |
| +3 h | 380 | 83 | 22 | 9,704 | 99.05–99.75% |

Coverage is for four synthetic error scenarios with 2,000 responses each. The real timestamps, covariates, peak locations and pair support entered the design checks. Response depths were zeroed before the model join. The second offset is hypothetical. Neither scenario identifies a biological response.
