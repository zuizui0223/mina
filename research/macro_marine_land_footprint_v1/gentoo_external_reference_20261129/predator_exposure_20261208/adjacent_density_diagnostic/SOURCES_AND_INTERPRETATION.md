# Sources and interpretation — 14 December 2026

This note links the frozen definitions to primary sources. These sources do not independently validate the new model results.

## Thermodynamic convention

McDougall, T. J., Barker, P. M., Holmes, R. M., Pawlowicz, R., Griffies, S. M., & Durack, P. J. (2021). The interpretation of temperature and salinity variables in numerical ocean model output and the calculation of heat fluxes and heat content. *Geoscientific Model Development, 14*, 6445–6466. https://doi.org/10.5194/gmd-14-6445-2021

The paper explains why conservative model tracers need not have precisely the observational thermodynamic meanings implied by their archived names. The present analysis therefore specifies a common standard-composition salinity proxy and checks two temperature interpretations. Neither calculation recovers each model's native equation of state, its archived in-situ density, or biogeochemical salinity anomalies. In particular, assigning a geographic observational salinity correction to duplicated raw sample locations would create differences absent from the original native model fields.

## Implemented GSW functions

- Potential density anomaly at zero reference pressure: https://www.teos-10.org/pubs/gsw/html/gsw_sigma0.html
- Conservative Temperature from zero-pressure potential temperature: https://www.teos-10.org/pubs/gsw/html/gsw_CT_from_pt.html
- Exact potential density definition: https://www.teos-10.org/pubs/gsw/html/gsw_pot_rho_t_exact.html
- Thermodynamic manual: IOC, SCOR and IAPSO (2010), *The international thermodynamic equation of seawater—2010: Calculation and use of thermodynamic properties*, UNESCO Manuals and Guides 56. https://www.teos-10.org/pubs/TEOS-10_Manual.pdf

The six numerical sigma0 examples on the official documentation page are checked before scoring. All real/hybrid inputs are assessed against the GSW applicability flag and exact Gibbs calculation. Density contrasts are finite differences at a common reference pressure. They are not in-situ density differences containing the compressibility contribution, and are not Brunt–Väisälä frequency or a mixing-energy estimate.

## Physical context without process attribution

Pellichero, V., Sallée, J.-B., Schmidtko, S., Roquet, F., & Charrassin, J.-B. (2017). The ocean mixed layer under Southern Ocean sea-ice: Seasonal cycle and forcing. *Journal of Geophysical Research: Oceans, 122*, 1608–1633. https://doi.org/10.1002/2016JC011970

Observed Southern Ocean profiles motivate separating thermal and haline density contributions: these terms can reinforce or oppose each other and vary by region and season. That study estimates additional flux and budget quantities to discuss physical forcing; the present climatological diagnostic does not contain those quantities. It cannot borrow a causal attribution from a different place, season or data set.

## Why no mixed-layer depth is reported

Heuzé, C. (2021). Antarctic Bottom Water and North Atlantic Deep Water in CMIP6 models. *Ocean Science, 17*, 59–90. https://doi.org/10.5194/os-17-59-2021

Section 2.2 distinguishes a mixed-layer depth calculated from monthly temperature/salinity from the model's average of much higher-frequency mixed-layer depths. Our saved inputs are twenty-year calendar-month climatologies and are truncated near 100 m. A threshold crossing in those inputs would consequently answer a different, censored question. We report adjacent-layer structure, without inferring mixed-layer depth, water-mass identity or turbulent mixing.

## Evidence order

All-candidate profile summaries describe the available background structure. The selected-match summaries describe the original lower-only historical references and use their weights. Selection already depends on T/S similarity, so those conditional summaries are an explanation of where matches occur, not an independent test that vertical structure caused recovery. The original surface, near-30-m direction test and same-reference shallow bridge keep their distinct denominators and geographic supports.
