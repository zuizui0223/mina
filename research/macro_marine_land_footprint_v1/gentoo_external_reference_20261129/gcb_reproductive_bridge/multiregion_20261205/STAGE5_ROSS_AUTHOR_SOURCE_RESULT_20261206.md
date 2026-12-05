# Stage 5 Ross annual source recovery — executed 2026-12-06 JST

Protocol 65c224a31059d998989512ddb982ac0a05e27f38, script 7e59d107fb4c0b8325255b0a441b67212e8da996, workflow 2c3578ce07a62e7ec9d4c8a0327cf0a46553cdd4. [Run 47570359811](https://github.com/zuizui0223/mina/actions/runs/47570359811) completed successfully; job 145831543046. Artifact 15954235643, SHA256 5caa2523681abb9b7b82ac7ffc4599de0cb8fca2b3b34bc39e155e2ba64aa75f, expires 2027-01-04. Downloaded ZIP hash, CRC and internal manifest verified; ross_source_support.json SHA256 d4b57a22d807516bb7d1eefebbe4a7d7d40ee55c78fff54a51a4949c50e559e6. The ZIP contains metadata support only, not source counts or productivity values.

## Acquired public author-linked files
USAP-DC project p0010177 explicitly links pointblue/adpe_subcol_success, pinned d04d21222b84451e4717926dd80162b40d5a72da, whose README advertises the Schmidt_etal_2021_SciRep data prefix and Rmd explicitly names these CSVs. The index and anonymous prefix-listing requests returned HTTP 403; the three exact publicly documented files returned HTTP 200 anonymously from the advertised directory. No authentication, circumvention or enumeration of private keys. Source is the authors' cleaned analytical count tables, not independently rechecked field notebooks.

| File | Bytes | SHA256 |
|---|---:|---|
| croz_selected_meas_ct_all_v19.csv | 114292 | 0f59f5ef965a58d4794a283f2fc2f6568f7a217ebb009b6855564a81c13a7bb1 |
| royds_selected_meas_ct_all_v12.csv | 16644 | 0d0f6afc73d5349061f8ca58f406716149af46ae154ade569c29cbf08b45a5ed |
| royds_all_ct_clean_thru1718.csv | 10600 | ae826ddeeb39ab09da6332c3dce3daced4f829f291d27e7ad32a213084ae73c7 |

All under https://deju-penguinscience.s3-us-east-2.amazonaws.com/AllData/Schmidt_etal_2021_SciRep/. Headers establish col, subcol, season, active_ct, ch_ct and prod; author prep code defines prod as ch_ct/active_ct. Split-season labels parse as start years. Three nonmissing fields and a unique literal colony/subcolony/season key are required for a structural candidate. No magnitudes or ratios read out, no biological outcome fitting.

| File | Total rows | 2005–2018 rows | Structurally complete rows | Literal subcolony series | Series with >=6 adjacent transitions |
|---|---:|---:|---:|---:|---:|
| Crozier selected | 553 | 514 | 509 | 108 | 25 |
| Royds historic | 253 | 237 | 237 | 41 | 12 |
| Royds selected | 89 | 89 | 87 | 22 | 0 |

Crozier calendar 2005–2017, union of 12 adjacent transitions. Seven literal IDs (m11, m20, m25, m27, m28, m29, m4) have complete key/field presence over all 13 seasons. Historic Royds: 2005–2012 and 2014–2017, no 2013, union of ten adjacent transitions. Four literal IDs (1c, 20a, 20b, 3c) have complete 2005–2012 presence (seven adjacent transitions); none spans all 2005–2017 because of the missing season. These are structural upper bounds, not confirmed stable footprints or fixed-method response series. All files have zero duplicated literal keys within the frozen window. Royds selected overlaps the historic table in years/sites and is not an additional source series. Do not combine them without source crosswalk. Do not impute the missing 2013 season.

## Remaining scientific and permission holds
Schmidt et al. (2021), DOI 10.1038/s41598-021-94861-7, methods at https://pmc.ncbi.nlm.nih.gov/articles/PMC8319293/, establishes active nests with eggs counted in early December and chicks (guarded OR creched) counted in mid-January around one week after the median creche. The frozen primary endpoint is all-creche or documented equivalent near-fledging output per breeding attempt. Earlier count stage is not automatically equivalent. Need survey-date/phenology documentation and exact stable survey footprint and method (author prep code documents split/merged labels and some revised counts; additional photo-counted Crozier subcolonies were added later). No promotion into primary panel until equivalence and site-season support confirmed. Public retrieval does not establish an unrestricted redistribution licence; check attribution and data-use conditions and seek source clarification where necessary. 
Cape Crozier's previously tested representative site fails the 80% local coverage threshold (14/23). Cape Royds is a second independently documented study site within the same Ross region; evaluate its actual documented monitored footprint under the original physical rules, not a substitute chosen to pass. No selecting favorable climate support or effect. Both sites must be retained in the source ledger, including failures. Ross counts as at most one geographic holdout. 
## Decision
The previous Ross source-acquisition blocker is resolved for these three author-published analytical count tables. Ross structural temporal candidates now verified; primary endpoint and physical matching remain held, so eligible matched regions = 0. Signy and Palmer structural candidate status unchanged. Mawson's rolling-average, Windmill's release restriction, Pointe Géologie's contact/endpoint clarification and South Shetland A6 access remain unresolved. Keep all earlier thresholds, fixed years, biological-response hold, directional v0.6 and main unchanged. No new raw count redistribution, correspondence or submission.
