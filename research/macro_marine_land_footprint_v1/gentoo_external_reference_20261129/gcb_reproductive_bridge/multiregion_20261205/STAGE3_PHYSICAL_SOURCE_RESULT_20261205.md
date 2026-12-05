# Stage 3 physical-source pilot — executed readback, 2026-12-05

Protocol 290e78aed4211f3704a76d8ed8f065f9aca29a09; code 7a99e5cade21ddb203d7cb6e2777ac886c07390d; workflow 9f2cc2f30f7ce02b687c8a2595f0a5219a3ffa30. [Run 47505991903](https://github.com/zuizui0223/mina/actions/runs/47505991903) completed successfully, job 145630267499, 09:47:27 UTC. Artifact 15926905799, listed digest SHA256 a973ecdf4aec3e0a68ef0867b26921ab88e3cb57bc3e664c376c96c5cfa53f5f, expires 2027-01-04. This receipt uses the actual workflow log and artifact listing, not an independent ZIP byte audit. Workflow success does not imply all scientific criteria pass.

## Source verification and structural coverage
The pinned CCAMLR GeoJSON was retrieved (SHA256 be03ead53509486a639d2692ff8d9face614df78ddacefc025ce2bab98a79452). WGS84 proxy grouping independently reproduced seven 250-km groups and six 600-km groups, with HUM/ADB merged at 600. The Argentine source overlaps existing geographic systems; see STAGE3_GEOGRAPHY_AND_ARGENTINA_READBACK_20261205.md.

OSI-450-a1 release 3.1 (DOI 10.15770/EUM_SAF_OSI_0023) files for December 1995, 2004, 2005 and 2018 all retrieved, dates/release verified; identical native-grid SHA256 90d35b4f6e8be0d302cdfdb5b26b0d63ab50b70511d18d1feea2e2f36dd686f3. Four file hashes archived in physical_pilot.json. Exact GLORYS12V1 202311 timeChunked Zarr store opened; metadata contains exactly one December for each 1995–2018 year, but only the four pilot December native fields were loaded. Surface elevation −0.49402499198913574 m. Fixed September 2011 wet mask: 1,101,879 eligible native cells south of −50°; all four months returned 17,180 valid mapped centres over the union of proxy domains. Nearest native wet cells within 25 km; physical values not exported.

| Proxy | 100-km common / pilot OSI-union centres | 100-km fraction | 1000-km common / pilot OSI-union centres | 1000-km fraction | Both pilot radii pass |
|---|---:|---:|---:|---:|---|
| BEE Mawson | 21/21 | 100% | 2721/2721 | 100% | yes |
| SHI Casey | 25/25 | 100% | 2663/2672 | 99.66% | yes |
| PIS Pointe Géologie | 25/25 | 100% | 2937/2939 | 99.93% | yes |
| CRO Ross Island | 14/23 | 60.87% | 1586/1721 | 92.16% | no |
| HUM Palmer | 37/37 | 100% | 4381/4381 | 100% | yes |
| SIO Signy | 48/48 | 100% | 4942/4942 | 100% | yes |
| ADB Admiralty Bay | 50/50 | 100% | 4639/4639 | 100% | yes |

Each count of distinct mapped GLORYS cells equals its common-centre count in this pilot. Six of seven representative proxies pass both radii; CRO fails the predefined 80% local coverage criterion. Its nine missing local centres are not yet attributed to any specific failure mechanism: the current summary does not distinguish distance-to-wet-mask failure from native-value validity or other mapping limitations. Do not lower coverage threshold, change proxy to obtain favorable support, substitute GLORYS for locally observed salinity, or conclude the entire Ross Sea region is ineligible. Exact source footprints (if verified and eligible) and fixed full-calendar geometry must determine that decision. Proxy pilot union mask is not the final fixed reference mask.

## Decision
This resolves first-order availability of the pinned physical products at representative points, not the actual environmental feature extraction or eligibility of the outcome panel. Six passing proxies correspond to at most five 600-km proxy groups, and not verified independent study regions or broad sectors. Even a successful physical pilot cannot supply missing reproductive data. Verified eligible matched regions remains 0. No focal biological outcomes read or model fits. Before fitting, confirm site/method-specific raw productivity data and permissions; test complete 1995–2018 December common support at actual verified study locations and retain the separate observed-salinity hold. Prioritize raw CEMP A6B/A6C data from the relevant custodians, particularly the East Antarctic and Ross Sea systems. The outgoing inquiry is still unsent; sender affiliation and authorization require confirmation. Frozen directional v0.6 and main unchanged.
