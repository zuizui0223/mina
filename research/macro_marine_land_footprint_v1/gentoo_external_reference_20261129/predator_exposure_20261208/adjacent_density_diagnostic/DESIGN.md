# Adjacent hydrographic structure — frozen post-result design
Date: 14 December 2026 (Asia/Tokyo)
Parent: mina PR231, v0.15 head 51e4e81936bba8a1e6c14268ec1d8a2a389af529.

## Scope and status
This is an explanatory diagnostic after the surface separation, near-30-m directional recovery and v0.15 vertical-offset outcomes were known. The rules below are fixed before calculating the new T/S sign distributions or density outcomes. It is not preregistered independent confirmation, a new ocean dynamics run or biological validation.

Question: what background adjacent-layer hydrographic structure is available in the retained domains, and which of those structures accompanies the already defined lower-only analogue recovery? Do the associated common-EOS density contrasts have the same qualitative interpretation under two temperature conventions?

Keep the title, abstract, five primary figures and existing numerical endpoints. Add a bounded supplementary explanation only if supported. Do not infer mixed-layer depth, Winter Water identity, water-parcel movement, physiological accessibility, ocean-current/meltwater mechanisms or strengthening of directional recovery with emissions.

## Frozen inputs and support
Reuse the 13 models, 10 institutions, original 38 regional tiles (four spatial blocks), BISC and GOPT anchors, 2–100-km raw-centre domain, historical 1995–2014 and late SSP245/SSP585 2081–2100 calendar-month DJF climatologies. Original surface geometry and regional frame, 16 pinned depth archives (three separate regional/local pairs plus ten common archives), the v0.15 checkpoint tables and original vertical inventory are the only inputs. Hash-check all input archives and applicable internal manifests.

Data inventory: 9–24 retained native depths between shallowest 0.506–6 m and deepest 89.985–100 m. Reference layer nearest 30 m is 25–32.209 m; adjacent lower layer is 35–41.482 m. Preserve original nearest-depth selection, including ties, common wet support and equal-opportunity upper/lower candidates. Source inventory gives thetao in degC and so in 0.001; native EOS and full thermodynamic definitions are not retained. Raw sampled coordinates are not separate native grid coordinates. Do not apply an observational geographic salinity anomaly atlas.

For each model, month and tile/anchor, retain original historical query and candidate rosters. Collapse exact native duplicates for calculations while preserving raw-centre multiplicities as the primary weights. Add equal-unique-native-cell weights as a sampling sensitivity, using native weights for both queries and candidate summaries. This changes weighting, not candidate availability or selected match identity. Report raw/native counts. Shared model lineages, overlapping tile domains and duplicated native cells are not independent replicates.

## Primary descriptive endpoints: archived T/S
At every eligible candidate cell, compute lower-minus-reference offsets dT=T_d−T_r and dS=S_d−S_r for historical, SSP245 and SSP585 separately. Use nine mutually exclusive joint sign categories (negative/zero/positive on each variable), with absolute numerical zero tolerance 1e-8 in each archived variable's units. Report means, sign-category masses and values per 10 m of vertical interval. These are signs of archived variables, not an assertion of invariance under a thermodynamic conversion.

All-candidate summaries are primary. They use candidate-cell weights and do not condition on successful recovery.

## Secondary common-equation-of-state density diagnostic
Use GSW 3.6.23. Define uPS=35.16504/35 and S*=uPS*so, a standard-composition salinity proxy. This uniform convention is not reconstructed Absolute Salinity or each model's native EOS.

Two fixed density functions:
1. CT convention: R_CT(S,T)=gsw.sigma0(uPS*S,T).
2. pt0 convention: R_pt(S,T)=gsw.sigma0(uPS*S,gsw.CT_from_pt(uPS*S,T)).

For BOTH conventions, define dR=R(S_d,T_d)−R(S_r,T_r), and the symmetric exact finite-difference decomposition:
C_T=0.5*[R(S_r,T_d)−R(S_r,T_r)+R(S_d,T_d)−R(S_d,T_r)]
C_S=0.5*[R(S_d,T_r)−R(S_r,T_r)+R(S_d,T_d)−R(S_r,T_d)].
Verify C_T+C_S=dR. Recompute CT_from_pt for each hybrid pair in the pt0 convention.

Report dR (kg m^-3), dR/dz and 10*dR/dz (kg m^-3 per 10 m), plus their thermal and haline terms. Stability labels mean positive/tied/negative common-EOS density contrast, with zero tolerance 1e-8 kg m^-3; they are not native-model stability diagnoses or N^2. Report salinity-term dominance only as C_S>C_T, retaining negative contributions rather than truncating them. Do not call a ratio a causal share. All-candidate historical-to-future and SSP245-to-SSP585 differences use identical support and weighting.

Record GSW funnel flags for every real/hybrid input (no filtering or selective replacement). Validate standard sigma0 example values against official GSW documentation. Independently compare the density calculation with the exact GSW Gibbs equation at every evaluated real/hybrid input; record maximum contrast error and number of sign changes. If results differ materially, report the discrepancy rather than silently changing the primary method.

These are densities of calendar-month climatological T/S fields. Nonlinearity means they are not the mean of instantaneous densities. No mixed-layer depth, dynamic mixing, or water-mass classification is calculated.

## Link to the existing lower-only references
Recompute actual future fixed/upper/lower match decisions using the unchanged tolerance and support. Primary annual SD1; existing 0.5/2 SD and absolute T=0.25 C, S=0.1 sensitivities. Compare every raw-weighted fixed failure, lower-only, upper-only, both, neither and directional contrast with the saved v0.15 checkpoints.

For each actual lower-only reference select the exact prior deterministic nearest lower match under the standardized Chebyshev metric, with first sorted native index on ties. Summarize that candidate's dT/dS, joint sign class, dR and C_T/C_S under each density convention, conditional on lower-only reference mass. Also retain unconditional numerators and denominator. If the denominator is zero, conditional quantities are undefined, not zero.

Selected-candidate summaries are weighted by historical-query mass, not candidate availability. Selection already conditions on T/S matching, so its compensating gradient is descriptive and not independent mechanism evidence. No selection of a different candidate to obtain a preferred density sign. No inference that each near-30-m query is one of the circumpolar surface-split queries.

## Aggregation and sensitivities
Equal DJF months, then equal tiles within the regional domain, then equal models; BISC/GOPT separate. Aggregate conditional results as ratios of weighted numerator masses, never average conditional model ratios. Report model-wise signs and counts without p-values or confidence intervals treating models/tiles as independent observations.

Predefined summaries: model-equal primary, institution-equal, omit MRI, and the six models with exact equal up/down intervals. Include equal-unique-native weighting for both background and selected summaries. All scenarios and tolerance settings are reported; density conventions are not chosen by their result.

## Verification and stop
Check archive identity and geometry; compare all existing actual analogue endpoints; check sign-category partitions, exact density accounting and ratio denominators; validate official GSW example and exact-Gibbs comparison. Record code versions, hashes, all outputs and support counts. Stop after this fixed diagnostic, one supplementary figure/table and an explicitly bounded manuscript update; do not open an unplanned MLD, new climate extraction or ecological-response lane.

## Primary methodological sources
- McDougall et al. (2021), Geoscientific Model Development 14, 6445–6466. https://doi.org/10.5194/gmd-14-6445-2021
- GSW sigma0 definition and example: https://www.teos-10.org/pubs/gsw/html/gsw_sigma0.html
- GSW CT_from_pt: https://www.teos-10.org/pubs/gsw/html/gsw_CT_from_pt.html
- Pellichero et al. (2017), The ocean mixed layer under Southern Ocean sea-ice: seasonal cycle and forcing. https://doi.org/10.1002/2016JC011970
- Heuzé (2021), Antarctic Bottom Water and North Atlantic Deep Water in CMIP6 models. https://doi.org/10.5194/os-17-59-2021

Methodological sources justify definitions and limitations, not the results of this diagnostic.

