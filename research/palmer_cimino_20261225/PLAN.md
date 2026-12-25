# Palmer species comparison and GCB-08r9 literature update
2026-12-25. r8 remains intact; no numerical results revised.
## Evidence
- Cimino et al. 2026, DOI 10.1002/lno.70565: research-group summary (https://www.mbari.org/news/new-research-highlights-risk-and-resilience-from-climate-change-for-antarctic-penguins/) documents broader gentoo breeding and foraging depth/range than Adélie near Palmer. Full article not yet verified here. This is complementary observational evidence, not evidence of future temperature–salinity tracking or survival.
- Candidate tracking archive: Cimino 2026, DOI 10.15784/602035 https://www.usap-dc.org/view/dataset/602035 (CC BY 4.0). Six seasons, not 2021/22. Exact relation to the paper's analytic subset remains to be verified. The repository lists manual reCAPTCHA; do not circumvent it. 602056 contains AUV ancillary data for a single season, not a verified multi-season prey dataset.
- Raw data not inspected; no new biological score or species inference. The two study colonies (Humble and Biscoe) differ, so species and colony cannot be isolated by this comparison.
## Proposed extension before looking at outcomes
1. Obtain official Header_Readme.csv and README_602035.txt, then six season CSVs by authorized download; verify listed MD5 values; audit species, colony, deployment ID, timestamps/time zone, dive definition, GPS coverage and breeding stage. Record exact correspondence to the paper if obtainable. No scoring before the audit.
2. Reuse the r8 Signy eligibility and excursion segmentation wherever schema permits; document any necessary deviation before scoring. Retain complete excursions with outbound/return and depth coverage; report exclusions by species, year and colony. If definitions cannot be harmonized, report only descriptive measures.
3. Per trip: realized depth and radius envelopes, dive cycles and travel time. Reuse the +25% depth/radius expansion and timing model with units and same-trip pairing; summarize within deployment then season, matched calendar windows/stage where feasible. Species/colony contrast is observational; report season-level contrasts and uncertainty, not a causal species effect.
4. Environmental recovery per additional hour only if Palmer historical/future high-resolution T/S fields, vertical levels, grid/shore coverage, and standard tolerances pass the existing r8 support checks. Report standard tolerance first, narrower tolerance only as sensitivity; report zero-loss and unresolved excursions explicitly. Signy fields cannot stand in for Palmer. No claim of prey recovery without simultaneous prey observations.
5. Acoustics require separately verified raw data, temporal overlap and depth/prey classification; test prey depth and physical structure only where co-observed. Seasonal correlation is not causal tracking.
## File inventory
| file | provider MD5 |
|---|---|
| Header_Readme.csv | bd79f9c720043b32aedc60d19b8d336f |
| PalmerPenguinTrackingData_2018-19.csv | 6cd07cfb16251a58c29e4da83f9caff0 |
| PalmerPenguinTrackingData_2019-20.csv | 30423ef807c8a778cd1220459e3bb342 |
| PalmerPenguinTrackingData_2020-21.csv | 2583bbfa881490aa2bab73a6afa10868 |
| PalmerPenguinTrackingData_2022-23.csv | f617379c6732c4bd50ac125cc72ff426 |
| PalmerPenguinTrackingData_2023-24.csv | 8784137488f822c8fafa49e41d0f29c6 |
| PalmerPenguinTrackingData_2024-25.csv | 2c16609dae65cad77f80a83c352a2152 |
