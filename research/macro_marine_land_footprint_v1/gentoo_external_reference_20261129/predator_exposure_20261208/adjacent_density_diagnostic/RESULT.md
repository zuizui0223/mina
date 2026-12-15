# Adjacent hydrographic structure — executed 14 December 2026

**Outcome:** the original horizontal-separation and deeper-reappearance conclusion is retained. The new diagnostic identifies cooler, saltier, denser lower-layer conditions accompanying the existing matches. It does not establish a mixed-layer or circulation mechanism.

The post-result specification was committed before the new outcomes at `4c92ab1036c89f465c2d5666ef0544461222157b`. Earlier analog and vertical-offset outcomes were already known. This is an explanatory extension, not independent confirmation.

## 1. Background structure before conditioning on recovery

The 13 original models retain 38 regional tiles, Biscoe Point and Gourlay Point/Signy, with the same candidate cells within 100 km. The historical reference depth is 25–32.209 m and the immediately deeper candidate 35–41.482 m. The actual interval varies by model; density contrasts below are divided by that interval and expressed per 10 m.

All eligible lower-layer candidates are saltier than their own reference layer, and every evaluated common-EOS density contrast is positive in historical, SSP245 and SSP585 fields. This holds under both specified temperature interpretations. In SSP585, the lower layer is also cooler in 99.9269% of regional candidate weight, 99.9199% at Biscoe and 100% at Signy. The small remaining mass is warmer and saltier, with a positive density contrast. Primary weights preserve raw-centre multiplicities, then equal months, tiles and models; these are not independent cell observations.

| Domain | Historical cooler + saltier candidate weight | SSP245 | SSP585 |
| --- | ---: | ---: | ---: |
| Regional 38 tiles | 85.4294% | 95.5472% | 99.9269% |
| Biscoe | 84.6154% | 94.7917% | 99.9199% |
| Signy | 100% | 100% | 100% |

These are differences between depths in the same period. A cooler lower layer relative to the reference layer does not mean that the lower layer cools in absolute temperature over time.

## 2. Background density changes are heterogeneous across models

Primary CT convention, standard-composition salinity proxy, all candidates, raw sampling, equal model weights. Units: kg m−3 per 10 m.

| Domain | Historical density contrast | SSP245 | SSP585 | Historical → SSP585 | Models increasing / decreasing |
| --- | ---: | ---: | ---: | ---: | ---: |
| Regional | 0.185375 | 0.171620 | 0.170915 | −7.8006% | 7 / 6 |
| Biscoe | 0.193469 | 0.184482 | 0.186765 | −3.4649% | 7 / 6 |
| Signy | 0.105179 | 0.100083 | 0.094116 | −10.5183% | 6 / 7 |

The historical-to-high-emissions ensemble mean decreases under all 48 predefined combinations of three domains, two sampling weights, two temperature interpretations and four model-aggregation rules. These are sensitivity summaries of the same inputs, not 48 independent tests. Individual model directions disagree, including a small majority of increases in the regional and Biscoe domains. There is no model consensus for weakening. High-minus-moderate density changes are not consistently signed.

The mean thermal density contribution increases, while the haline contribution decreases by more. For historical → SSP585, their changes are +0.023661/−0.038121 regionally, +0.024101/−0.030804 at Biscoe, and +0.013923/−0.024986 at Signy. This finite-difference accounting does not attribute ocean mixing, freshwater flux, meltwater or circulation.

## 3. Structure at the existing deeper-only matches

Each historical reference retains the original nearest lower match and deterministic tie rule. The following quantities are conditional on lower-only recovery. T/S differences compare the future selected lower cell with its own future reference-depth cell, not with a moving parcel or a historical water-mass trajectory.

| Domain, SSP585 | Lower-only mass among all historical references | Cooler + saltier among that lower-only mass | Mean lower T difference (°C) | Mean lower S difference (archived units) | Density contrast per 10 m |
| --- | ---: | ---: | ---: | ---: | ---: |
| Regional | 11.1375% | 99.8720% | −0.580118 | +0.130090 | +0.171882 |
| Biscoe | 8.6538% | 100% | −0.370960 | +0.124749 | +0.146895 |
| Signy | 13.8148% | 100% | −0.826302 | +0.096220 | +0.215618 |

The common-EOS density contrast is positive for all selected matches, including all tolerance sensitivities. At SSP245, cooler-and-saltier fractions are 91.8682%, 91.9431% and 100%; warmer-and-saltier water accounts for the rest. Because selection already conditions on matching T/S, selected-candidate properties are not independent causal evidence. All-candidate structure is therefore presented first.

No universal temperature or salinity dominance is established. At Signy under SSP585, mean thermal density contribution slightly exceeds mean haline contribution, even though more selected reference mass has haline > thermal at the individual candidate level. Omission of MRI substantially changes that rank fraction. A count of which component is larger and a ratio of mean contributions are different estimands. The previous v0.15 T/S contributions to analog recovery are also a different quantity from contributions to density.

## 4. Thermodynamic interpretation and numerical validation

Archived units are thetao: degC and so: 0.001. Native EOS, biogeochemical salinity anomalies and complete thermodynamic definitions are not retained. The primary common EOS uses S*=(35.16504/35)so and CT=thetao; the second treats thetao as potential temperature at zero pressure and recomputes CT for every hybrid pair. Neither recovers native-model density. See [methodological sources](SOURCES_AND_INTERPRETATION.md).

- 19 input archive pins verified, plus applicable internal hashes and all v0.15 checkpoint checksums.
- 6,240 background rows; 16,640 selected rows; 520 support rows.
- 24,960 existing analog endpoint comparisons reproduce with maximum error 1.1102230246251565e−16.
- 75,600 independent raw/unique-native Boolean and tree comparisons pass.
- Six official GSW sigma0 examples reproduce exactly.
- 330,480 real/hybrid density inputs evaluated; all inside the GSW funnel.
- 82,620 adjacent contrast evaluations compared with exact Gibbs calculations; no sign change in density, thermal or haline terms.
- Maximum polynomial-versus-exact density contrast discrepancy: 0.0001636076 kg m−3.
- The strict rank C_S > C_T changes in 54 evaluations. This small count does not justify saying all qualitative classifications are identical; it includes overlapping domains, not 54 independent sites.

Across reported ensemble summaries, the CT/pt0 density-gradient difference is at most 0.000382 kg m−3 per 10 m for background means (0.193% relative) and 0.001008 for selected means (0.280%). Positive density signs persist. Full model-level quantities and all predefined sensitivities are retained rather than filtered by agreement.

## 5. Manuscript decision and completed deliverables

Version 0.16 keeps the exact title, abstract, original Results text, five main figure legends and three preceding supplementary legends. It adds one Methods subsection, one bounded Results subsection, Figure S4 and Table S10. Repeated Discussion summaries were condensed while preserving reference-set, model-sharing, radius, MRI, depth-envelope and biological-inference limits. The main text from Introduction through Discussion is 7,855 whitespace-separated words including headings; abstract 233. The original v0.15 remains archived.

Interpretation: existing vertical T/S structure supplies cooler and saltier adjacent candidates in which familiar combinations reappear. This remains compatible with the small ensemble-average decrease in density contrast. The analysis does not demonstrate that a density change causes recovery, that surface and near-30-m reference sets are the same event, or that penguins can exploit every match. No MLD, native-model stratification, water-mass identity, turbulent flux or demographic response is estimated.

`TableS10_primary.csv` is the compact numerical readout; background/selected/change model and summary tables retain all specifications. `DESIGN.md`, scorer, aggregator, renderer, checkpoints, per-input density QA and Figure S4 are supplied with the unified author-review package. Full original source reconstruction and the existing author/publication requirements remain outside this analysis. No merge or submission.
