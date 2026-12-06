# Stage 12 — historical climate-only M1/M2 feature extraction, executed 2026-12-06

Frozen gate 45a9a116df4dd4deb67e3ed28612b41e53a39657, code f30e076e2a42fb44f74a54912bf79387f7062340, workflow 45615cf981054ac9c57b4210a1634ba9d3cb7e39. [Run 47640778069](https://github.com/zuizui0223/mina/actions/runs/47640778069) completed successfully at 10:54:14 UTC, job 146054429840. Artifact 15984032231, SHA256 a263d4b22420cb8d3833ae33ec0adc2173ea3e04a9cf09ebb6643a58f97001bb, expires 2027-01-05. Downloaded archive independently verified in local runtime: exact SHA256, ZIP CRC and all manifest member hashes. receipt.json SHA256 9f9e6c597a4ff1bd96a22e8f3eabcaa7f136175588fdcb4c2deac78a0a2cf67a.

## Executed extraction
Verified both pinned exact-source support archives (Signy 15979592402, Pointe 15980234076), all 24 December OSI file hashes, common grid fingerprint, equal-area native 25-km grid metadata and original GLORYS12V1 202311 Zarr surface elevation -0.49402499198913574 m. Units: SIC fraction, thetao degrees_C (near-surface potential temperature), so 1e-3 (source salinity units). Fixed September 2011 wet mask, <=25 km mapping, 2–100/1000 km domains and unchanged support checks. All 50 previous radius/support counts and pass decisions replayed. All four Signy GPS points and all 21 earlier Méheust fixed candidate centroids retained. The Pointe locations do NOT represent the six-island Viollat aggregate source.

Outputs:
- site_december_means_anomalies.csv: 600 site × December rows, 1995–2018, 1995–2004 fixed reference and site-specific climate means/anomalies.
- climate_only_adjacent_contrasts.csv: 325 candidate physical feature rows, 25 sites × 13 annual transitions ending 2006–2018, previous-year anomaly plus current-minus-previous change for each of SIC/SST/SSS, fixed centered year.
- local_centre_mapping.csv, support_replay.csv, receipt.json, SOURCE_AND_USE.md, SHA256SUMS: mapping, coverage, source receipts and attribution.
- Local independent checks: exact row counts and unique keys; all 50 support passes; unit-sum within-site area weights and unique site-centre keys; finite predictors; each site's ten-year baseline anomalies average zero; previous/change values reconstruct from annual rows to <1e-11; descriptive correlations independently reproduced to <1e-12. No raw environmental field or biological count file in this output.

## Descriptive physical result (not a biological result)
Equal-site regional mean December conditions, 2005–2018 anomalies relative to the fixed baseline:
| System | SIC anomaly (percentage points) | SST anomaly (C) | SSS anomaly (source units) |
|---|---:|---:|---:|
| Signy | -12.55 to +37.83 | -1.521 to +0.674 | -0.386 to +0.290 |
| Pointe Geologie | -25.84 to +63.23 | -0.918 to +0.329 | -0.391 to +0.206 |

Pearson correlations of equal-site regional mean annual changes (13 transitions each):
| System | SIC-SST | SIC-SSS | SST-SSS |
|---|---:|---:|---:|
| Signy | -0.8990 | -0.6878 | +0.7856 |
| Pointe Geologie | -0.3518 | -0.1460 | +0.1445 |

At Signy these three local December indicators co-vary much more strongly than at Pointe. This suggests that the information represented by sea ice alone can differ geographically; the descriptive comparison does not prove independent mechanisms, causality, predictive benefit of SSS, formal regional differences, or a general Antarctic pattern. Only two systems and 13 annual changes per system. No event-year inference, no significance tests, no biological outcomes or model fits. GLORYS is assimilative reanalysis, not locally measured SSS; SIC/temperature are not guaranteed observationally independent.

## Data source follow-up
Official OSI product page https://osi-saf.eumetsat.int/products/osi-450-a1 confirms DOI 10.15770/EUM_SAF_OSI_0023, release 3.1, 25 km EASE2 and CC BY 4.0. Copernicus Marine official product https://doi.org/10.48670/moi-00021 confirms GLORYS12V1 provenance and assimilated variables. Preserve source attribution, license notices and traceability; no public deposition or permission claim for biological data.
Antarctic Treaty Measure 14 (2023) ASPA 165 management plan searchable document text confirms recent CEMP submissions for Edmonson Point (2018, 2019, 2020, 2022). Direct PDF rendering was inaccessible; no visual/table extraction performed. This is an acquisition lead, not verification of continuous target-year annual values. Older peer-reviewed source doi:10.1007/s00300-007-0330-y documents eight seasons 1995–2005. Do not count Edmonson yet. Australia and final Zenodo access holds unchanged.

## Decision
M1/M2 actual candidate climate inputs are now available at 25 previously identified source points (two systems). They are not 325 independent or eligible biological contrasts. Current eligible matched region count remains zero. No M3 extraction yet: freeze exact historical reference-state/query direction and signed minimum-bound formulation first. No independent physical-product or observed salinity check completed. No real-data model, no change to primary five-region/three-sector/30-pair requirements, no manuscript or main change, no correspondence. Next scientific dependency remains comparable annual reproductive source data and endpoint approval. 
