# Compound directional obstruction and bounded geographic recovery — verified 2026-12-04

## Provenance
Joint analysis code 7477a9391f32ba7b99c0e85b2f03f0a80d3a11f0, workflow 93627b309b62a6f2446595fac4d8946e2e8e6a9a. [Source run 47205694171](https://github.com/zuizui0223/mina/actions/runs/47205694171) successful for all three shards; 27 models, 16 institutions, 1346 coast tiles (108 recorded), 33711 common sample centers, 436104 tile/model/scenario/period/scale combinations. Local and 300/1000-km marginal replay and model-level directional replay maximum errors 1.1102230246251565e-16 in every shard. Shard artifacts 15776730042 / 15775705534 / 15776031073; zip SHA256 d9541c14dfdf861acfa3ae23443f495613c3ec65b34589fc847b0d69a97b6c3d / afb24744c854a376ea2c1233d41f20a11c48a59750841f122240f733b1b048dd / 2917d1883ef8ac7fd8ea0cdc19354279f026a3c09872f8a4702e128798be8ab0.
Aggregation code 69282268850780a3086cfc31525d47f0cdd474f3, workflow b23978691f9ce90316fc9e343d95596760a524e0; [run 47206463390](https://github.com/zuizui0223/mina/actions/runs/47206463390), job 144611877222, successful. Artifact 15774941224, 552915 bytes, SHA256 0da0b08a450b660f5e0857cef6213c681e57da4b5e25188c9022db1366f18c3f. All 72 sensitivity summary rows read back. Existing radius v0.6 and earlier directional result preserved.

## Estimands
For historical query x, define k(x) as the minimum number of signed tolerance bounds violated by any candidate y in the fixed local (2–100 km) domain. k in {0,1,2,3}; each variable has mutually exclusive upper/lower violations. Let D(x) be the nearest strict analogue radius, censored above 1000 km. Local compound obstruction C means k>=2. A compound local obstruction may still have a strict analogue farther away. Define U_C = Pr(C and D>1000), R_C = Pr(C and D<=1000), U_1 = Pr(k=1 and D>1000), and total U = Pr(D>1000). Exact identities C=U_C+R_C and U=U_1+U_C hold for every query and weighted aggregation. The compound recovery ratio is R_C/Pr(C) calculated from weighted ensemble numerators and denominators; this differs from averaging per-model conditional ratios. All fractions except this ratio are unconditional on local or wider-domain loss. Unique minimal pattern means the only signed-bound set of minimum cardinality, not a unique candidate location, independent cause, or biological tolerance. Patterns with more than one minimal set are separately accounted for.

## Primary numerical results (% of historical local center-month vectors unless specified)
Equal tile then equal model, original 100-km native mapping cutoff, standard thresholds.
| Cohort | Period | SSP | k=0 | k=1 | k=2 | k=3 | C recovered <=1000 | C unmatched <=1000 | C recovery ratio (%) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| All | 2041–2060 | 245 |23.798|56.197|17.039|2.966|10.724|9.282|53.604|
| All | 2041–2060 | 585 |16.837|57.084|22.118|3.961|12.971|13.108|49.736|
| All | 2081–2100 | 245 |10.158|52.706|29.169|7.966|15.906|21.229|42.834|
| All | 2081–2100 | 585 |2.261|38.225|44.680|14.834|15.242|44.272|25.610|
| Recorded | 2041–2060 |245|27.670|57.684|12.590|2.055|9.781|4.864|66.787|
| Recorded | 2041–2060 |585|20.609|60.796|16.026|2.569|12.230|6.365|65.769|
| Recorded | 2081–2100 |245|12.740|58.015|23.578|5.667|15.626|13.619|53.431|
| Recorded | 2081–2100 |585|3.600|47.369|41.318|7.713|17.343|31.688|35.371|

### Late-century additive accounting of scenario contrast
| Cohort | U245 (%) | U585 (%) | delta U pp | delta U_1 pp | delta U_C pp | models U_C increase | blocks U_C increase |
|---|---:|---:|---:|---:|---:|---:|---:|
| All |42.793|64.591|+21.798|-1.245|+23.044|27/27|55/55|
| Recorded |33.307|53.943|+20.636|+2.567|+18.069|27/27|13/13|
All-coast U_C increase exceeds the net increase because single-bound-obstructed regional nonavailability declines slightly. Recorded U_C increase represents 87.6% of the net increase arithmetically (18.0694/20.6365); NOT causal attribution or fraction of individual queries switching status. Compound share of all unmatched-at-1000 queries: all 49.608% to 68.542%; recorded 40.889% to 58.744%. Do not infer a transition probability from these marginals.

### Directional patterns
Unique minimal warming + freshening (SST upper + SSS lower) pattern rises 12.427% to 25.487% all / 10.804% to 26.200% recorded, positive scenario contrast in 27/27 models in both cohorts. It is the largest unique compound pattern in 39/55 all-coast blocks and 12/13 recorded blocks; remaining dominant patterns all-coast: sea-ice lower + SST upper + SSS lower (13), sea-ice lower + SST upper (3); recorded: sea-ice lower + SST upper + SSS lower (1). Triple warming/freshening/ice loss rises 2.663% to 8.974% all and 0.524% to 2.884% recorded. Low sea ice remains an important possible joint constraint; absence of single-bound rescue is not absence of ecological importance.

### Sensitivity
Both cohorts x 3 tolerance multipliers x 3 weightings = 18 paired scenario summaries per period. Late-century U_C increases and compound recovery ratio decreases in all 18; unique warming/freshening pair increases in all 18. The U_C increase and recovery-ratio decrease also hold across all 18 mid-century summary pairs. These are correlated sensitivity comparisons, not independent tests. Late all-coast primary tile-model U_C contrasts at half/standard/double thresholds +20.072/+23.044/+18.018 pp; recorded +18.984/+18.069/+12.613 pp. Native mapping sensitivity of the NEW compound endpoint is not yet computed; prior radius-only cutoff sensitivities cannot be claimed as its verification.

## Decision and literature boundary
The proposed synthesis distinguishes local multivariable mismatch from the strict presence of historical conditions in a fixed wider region. Strong evidence for physical compound nonavailability across the chosen geography and scenarios; no demonstration of causation, climate novelty beyond the domain, ecological suitability, animal compensation, fitness or population impacts. Identical query references across scenarios, but the above accounting is not a cross-scenario individual transition matrix. No new biological results. Prior Petrel/Ardley signed-temperature exploratory associations, failed unsigned-mismatch transfer, and raw Argos support holds remain limits rather than validation.
Existing multivariate novelty, covariate-influence and spatial analogue methods must be credited (Mahony et al. 2017 DOI 10.1111/gcb.13645; Mesgaran et al. 2014 DOI 10.1111/ddi.12209; Ordóñez et al. 2016 DOI 10.1038/nclimate3127; Lotterhos et al. 2021 DOI 10.1038/s41598-021-94872-4; California Current novelty DOI 10.1371/journal.pclm.0000022; spatial analog review DOI 10.1093/biosci/biaf031; Antarctic ecosystem emergence DOI 10.1038/s41558-026-02561-9). Distinct contribution is the joint same-reference, signed-bound cardinality/identity and bounded geographic recovery accounting on Antarctic breeding-anchor geography. Targeted prior-art review, not exhaustive priority claim. CMIP6 Antarctic shelf/ice uncertainty (IPCC AR6 WG1 ch.9) remains material.
This is a separate post-v0.6 analysis branch. No data redistribution, submission, author approval, or replacement of the frozen paper. Source rights and reviewer access remain pending.
