# Observed climate and demographic portfolio accounting — 8 December 2026

Executed in the connected JS analysis session on exact pinned archived source-derived tables (no new raw-source extraction or CI). Main design committed before new covariance calculation (56899bd1611be30e9bddf451a2a9daf658a4ad3c); Ross support-driven extension frozen before new local covariance outcomes (15a764a493eeba5d5ae9f5a220e84887a24c0585). Result blobs f25cbec304ec52a36eff685064e5c4213062212d and 1017727794824b1176e4bf0975d9ec28d8319ef3 reread and parsed. 944 weighted moment identity checks; original medians and environmental period means matched. No inferential p-values.

## Fixed macro roster comparisons
SIC 28 years 1993–2020; hydro on the two complete rosters; polynya 15 available winters 2004–10 and 2013–20. We compare the same annual physical field under both fixed count-median allocations. Phi=Var(weighted aggregate)/(weighted mean site SD)^2. Phi includes single-site dominance; cross_r excludes diagonal. SD in original units, SIC/polynya pp. Last column: sign of delta phi stable under region deletion / year deletion / both temporal blocks.

| Roster | Field | SD early → recent | Phi early → recent | Δcross-site r | Phi sensitivity |
|---|---|---|---|---|---|
| long_parent23 | sic_pp | 1.8705 → 2.0248 | 0.2736 → 0.4260 | 0.1062 | true/true/true |
| long_complete17 | sic_pp | 2.0620 → 1.6415 | 0.2426 → 0.2451 | -0.0150 | false/false/true |
| long_complete17 | salinity | 0.0737 → 0.0693 | 0.3168 → 0.3466 | 0.0243 | true/true/true |
| long_complete17 | sst_C | 0.0333 → 0.0305 | 0.2385 → 0.2773 | 0.0339 | true/true/false |
| short_parent15 | sic_pp | 2.2891 → 2.3997 | 0.4770 → 0.5349 | 0.0364 | true/true/true |
| short_parent15 | polynya_pp 25km | 4.4313 → 4.4924 | 0.6637 → 0.7018 | 0.0234 | true/true/true |
| short_parent15 | polynya_pp 100km | 2.3567 → 2.4434 | 0.6859 → 0.7290 | 0.0302 | true/true/true |
| short_complete9 | sic_pp | 2.4412 → 2.6280 | 0.3186 → 0.3541 | -0.0467 | true/true/true |
| short_complete9 | salinity | 0.0980 → 0.1016 | 0.3785 → 0.3954 | -0.0526 | true/true/true |
| short_complete9 | sst_C | 0.0598 → 0.0592 | 0.6185 → 0.6237 | -0.0234 | false/true/false |
| short_complete9 | polynya_pp 25km | 4.1412 → 3.8122 | 0.5193 → 0.4747 | -0.0961 | false/true/true |
| short_complete9 | polynya_pp 100km | 1.7162 → 1.7175 | 0.3529 → 0.3459 | -0.0828 | false/false/true |

All four primary SIC phi contrasts positive; three robust to the listed sensitivities, complete17 not. Cross-site r positive in two and negative in two; no SIC cross-site r contrast region-robust. Aggregate SD increases in three panels, decreases in complete17. Short15/9 increases and long17 decrease robust to region/year omission and both temporal blocks. Long17 site-variability component −0.42998 pp, synchronization component +0.00950 pp; long23 −0.27846 and +0.43280 pp. Thus a loss of relative spatial buffering need not imply increasing absolute temporal variability. The original PR222 spatial dispersion reduction does not establish temporal synchrony. Long and short cohorts overlap, not independent replicates.

Polynya 100km parent15 shows increases in aggregate SD and cross-r robust across region/year/time-block sensitivity, but the complete9 and radius contrasts do not establish generality. Hydro cross-r decreases for short complete9 for both variables, direction stable across those sensitivities; do not infer a universal relationship of spatial concentration to distinct-site correlation. Short same-year ocean diagnostic and centered-only sensitivity are fully retained in JSON.

Macro census gate: complete long23 and long17 years = 0; short15 and short9 each have only 2005. All four have zero exact consecutive complete census-year pairs. No same-roster macro demographic covariance estimated.

## Ross Island: direct support at six census units, three colonies
Original frozen aerial count table verified against 105 available identical MAPPPD-derived site-year values, no disagreements. Three earlier Royds rows absent from MAPPPD-derived count cohort but present in original Ross census. 18 same calendar labels, 15 consecutive-year growth transitions, no gap bridging. Same underlying source lineage. Climate proxy is 25-km-buffer Aug-Nov SIC. Fixed original decline/recovery period median allocations; one regional system. Exact portfolio accounting:

| Panel | SD early → recovery | Phi early → recovery | Δcross-site r | Omit-year sign stability SD/phi/r |
|---|---|---|---|---|
| sic_18_years | 2.9262 → 2.9508 | 0.9492 → 0.9570 | 0.0037 | true/true/true |
| sic_endpoint_15_transitions | 2.9693 → 3.0011 | 0.9664 → 0.9716 | 0.0025 | true/true/true |
| sic_difference_15_transitions | 4.2969 → 4.3077 | 0.9570 → 0.9631 | 0.0024 | true/true/true |
| six_unit_demographic_growth | 0.3808 → 0.3921 | 0.8289 → 0.8530 | 0.0101 | true/true/true |
| three_colony_demographic_growth | 0.3803 → 0.3894 | 0.9010 → 0.9151 | -0.0018 | true/true/false |

The six-unit aggregate growth SD increases from .38079 to .39210 (+2.97% relative, +1.13 percentage points in growth rate units), the three-colony aggregate from .38033 to .38943 (+2.39%). All leave-one-transition-out SD and phi signs positive. Off-diagonal cross-site correlation rises at six-unit grain but decreases slightly at three-colony grain with omission sign instability. At six units variance diagonal change +0.0130405, off-diagonal −0.0042976; rise in aggregate variability is not an increase in absolute cross-site covariance. Actual time-varying total growth SD .37719 over the 15 transitions, not the difference between periods. Crozier West share .64037 → .69450, and grouped Crozier .74344 → .78850. Both environmental and demographic portfolio indices change in same direction under fixed allocations; not a fitted climate effect. Shared environmental buffers and one regional system limit independence, particularly high baseline SIC synchrony.

## Manuscript integration
Primary narrow claim: geographical redistribution can alter mean, spatial dispersion and relative temporal buffering of climatic exposure; geographic concentration and actual climatic co-fluctuation are not equivalent. Absolute climate variability depends jointly on local variance and covariance. Historical and future fixed-field dispersion calculations, new observed time-series decomposition and Ross matched count portfolio comparison form a coherent series of accounting estimands. Ross is local biological relevance, not proof of a climate-to-demography pathway; Palmer/Signy documented spatial reorganization and Palmer long-term versus annual synchrony are complementary, not independent macro replication. Do not claim climate-driven synchronization, demographic resilience change, actual adaptive movement, or a universal Antarctic effect. No changes to main or prior manuscripts.

Next gate: compare the same fixed-weight demographic portfolio metric across the already frozen Palmer/Signy panels without choosing new positive examples; separately audit whether exact matched climate series exist at their survey-unit grain. The macro direct census gate is closed until new complete counts exist.
