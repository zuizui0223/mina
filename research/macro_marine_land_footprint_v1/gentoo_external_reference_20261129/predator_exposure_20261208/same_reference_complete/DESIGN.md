# Same-reference bridge completion: fixed-tolerance sensitivity and matched-cell T/S accounting

14 December 2026 (Asia/Tokyo). Extension of the post-result v0.11 reviewer diagnostic. This document fixes the new calculations before evaluating their outcomes. It is not preregistration, an independent confirmation, or a new biological endpoint. Primary annual SD1 outcomes are already known. All four tolerance definitions were specified in earlier project analyses; no favorable threshold will replace SD1.

## 1. Main question and fixed scope

For the identical regional historical reference, does a fixed-layer separation of temperature and salinity matches coexist with a deeper joint match across all four existing tolerances? For the references that do connect, describe the exact T/S changes between the future reference layer and the first matching deeper layer at the same horizontal cell.

Retain the original 13 CMIP6 models (10 institutions), 38 regional tiles (4 blocks), 1995–2014 historical and 2081–2100 future DJF monthly climatologies, SSP2-4.5 and SSP5-8.5, the fixed common-27 raw marine frame, historical 2–100 km queries, future 2–100 or 2–1,000 km candidates, and both historical reference depths: shallowest native layer (0.506–6 m) and nearest native layer to 30 m (25–32.21 m). Reuse exactly the v0.11 near-30-m common wet query/target roster for BOTH reference depths. Preserve all original hash-pinned climate and geometry archives and calendar/native-index checks. No newly extracted data, new regions, extra models, vertical interpolation, nearest-wet remapping, or outcome-based filters.

The reference-layer/future-candidate wet mask is the original common mask valid across all periods, DJF months and T/S axes, with shallow wetness required. At every extra depth, use the original depth-specific common wet subset of the same fixed horizontal candidate roster. A raw centre is inside a domain iff distance from its anchor is >2 km and <= the stated radius. Historical queries remain identical when radius increases. Keep original coverage and minimum-centre gates. Native duplicates are collapsed for computation and historical query multiplicities restored in the weights. Equal months, raw query centres within month/tile, tiles within model, and models are primary.

The regional shallowest thetao/so references are not identical to the 27-model circumpolar surface-field references in Figure 2. This extension does not remove that distinction. At the shallowest layer, recovery can only be deeper by construction; directionality is tested separately by the existing near-30-m equal-adjacent control.

## 2. Fixed tolerances and Boolean endpoints

Run annual surface-derived model-specific T/S SD multiplied by 0.5, 1 and 2, and absolute tolerances T=0.25 degrees C and S=0.1 in archived salinity units. Keep each tolerance constant across historical/future periods, locations, depths and both scenarios. These are physical matching tolerances, not physiology. The original normalized <=1+1e-10 matching convention is unchanged for scalar and joint matches.

For each historical query q, reference layer r, scenario e and tolerance:

- A(q,e): at least one of the two scalar match sets is empty at r.
- S(q,e): each scalar match set is nonempty at r but their intersection is empty (split).
- J(q,e): the two variables have a joint match at r.
- L(q,e), U(q,e): at least one valid joint match strictly below or above r, respectively, among the same horizontal candidates and archived native levels to 100 m.
- P(q): each scalar match set is nonempty at r in BOTH SSP scenarios. P is common to the two scenarios but is defined separately for every tolerance, radius and reference depth.

Partition each of A and S into unrecovered, deeper-only (L and not U), shallower-only (U and not L), and both-direction recovery. Keep original fixed loss, cap100 loss, fixed-match and all paired masses. Add no significance tests. Retain every model even if it has zero split or zero recovered mass.

Report unconditional weighted masses first. Conditional ratios are formed AFTER aggregation of numerators and denominators, never by averaging local conditional ratios:

| Quantity | Numerator | Denominator |
|---|---|---|
| Split recovery | S and (L or U) | S |
| Split deeper-only recovery | S and L and not U | S |
| Paired disjoint fraction | P and S | P |
| Paired split-to-deeper mass | P and S and L and not U | P |
| Paired split recovery | P and S and (L or U) | P and S |

Zero denominators give NaN, not zero. Different tolerances or radii can change the paired population; differences of conditional fractions across these settings are not changes in a single fixed cohort. A split event itself need not change monotonically with tolerance or search radius.

## 3. Deterministic matching-cell accounting

Only for S and L and not U, choose one deeper joint-match witness. This is an explanatory description conditional on successful matching, not an independent test of mechanism:

1. Choose the shallowest archived native level deeper than r that has a joint match. This minimizes the positive native depth offset among matches.
2. Among common-wet horizontal candidates at that level, select the minimum standardized Chebyshev T/S distance. Resolve exact ties by the smallest original native index. Do not choose by cooling, salinity, density or an expected sign.
3. At this SAME future horizontal cell c and scenario/month, retain historical reference H(q,r), future reference-layer F(c,r), and future deeper value F(c,d). Compute, for each axis, r_ref=F(c,r)-H(q,r), g=F(c,d)-F(c,r), and r_deep=F(c,d)-H(q,r). Verify r_ref+g=r_deep, the deep joint match, the failed reference-layer joint match and absence of any matching shallower-than-selected deeper level.

Record an auditable row per selected unique-native historical query/month, with its within-tile weight (raw-query multiplicity divided by raw-query total and 3), query and witness native indices, scenario, tolerance, radius, historical reference depth, selected depth and depth offset, H/F reference/F deep T/S, the residuals/offsets, and standardized Chebyshev distances. Overlapping tile appearances are retained with original weights and are not independent observations.

At the selected cell, classify reference-layer T as colder / within / warmer than the historical tolerance and S as fresher / within / saltier. Keep all 9 combinations (within/within must have zero mass). Separately classify g_T and g_S signs with absolute tie tolerance 1e-8; retain all 9 sign combinations. Describe cooling and/or salinification only relative to the SAME future reference-layer cell, not temporal cooling or a moving water parcel. Also retain separate too-warm, too-cold, too-fresh and too-salty failure indicators and T-only, S-only, both-axis mismatch masses.

For every tile save unconditional weighted numerator sums of depth, offsets, all residuals and sign indicators, alongside the split-deeper-only denominator. Aggregate numerator and denominator with the same month/tile/model weights before forming conditional mean values or proportions. Empty selections have zero numerator and zero denominator; final conditional summaries are undefined. No arbitrary negative-control witness, temperature/density decomposition, alternative optimal witness search, or physiological interpretation is added.

## 4. Aggregation and fixed sensitivities

Report tile, model and ensemble tables for all 4 tolerances x 2 radii x 2 reference depths x 2 scenarios. Primary equals 13 models; retain the already used institution-equal (10 institutions) and omit-MRI (12 models) summaries for every setting. The same weights apply to event masses and T/S-accounting numerators. Institution aggregation first averages models within institution and then institutions equally. Model sign counts and counts with nonzero split/recovery remain explicit; no model count is treated as a binomial significance test. Show MRI's contribution to recovered mass and the omit-MRI result rather than only the favorable pooled mean.

Report paired scenario contrasts of unconditional split, split-to-deeper, residual loss and paired fractions, with positive/negative/tied/undefined model counts. Report all settings, including contrary outcomes. Tied signs for reported model contrasts use 1e-10 in fraction units. Do not claim that higher emissions strengthen directional recovery, that larger-radius recovery is animal access, or that 13 regional models represent the whole Antarctic coastline.

## 5. Required verification and outputs

- Verify the 15 original input archive hashes and available member manifests; preserve code/design/input/output hashes and software versions.
- Reproduce every saved v0.11 SD1 tile mass at both radii/reference layers/scenarios (3,952 rows), with absolute tolerance 1e-10, and existing model/ensemble values after aggregation.
- Independently evaluate raw-centre Boolean matches for the first tile per block and first month in all models, four tolerances, two radii, two reference depths, two scenarios and all levels. These checks must use explicit raw comparisons rather than the KD-tree path.
- Check partitions, equal paired denominators across scenarios, identical historical support across radii/tolerances/reference layers, nested candidate support, and monotonic nonincrease of scalar absence/fixed loss/full-column loss across the three annual tolerances. Paired support cannot decrease with wider tolerance. Do not impose false monotonicity on split masses.
- Verify witness algebra, matching status, selection depth and native tie rule; event-weight sums must recover tile split-deeper-only masses. Independently audit a fixed sample of witness rows against archived fields rather than reusing the scorer's residual calculation.
- Produce one compact supplemental figure, full derived tables, result and Japanese current-state notes, reproducible scorer/aggregator/renderer and an updated manuscript. Retain the original title, primary abstract and five main figures; this completes the surface-to-depth connection rather than initiating a separate paper.

Completion means the known SD1 bridge is reproduced, all fixed sensitivity settings are disclosed, and the matching-cell T/S accounting is attached to exactly those references. It does not mean biological accessibility, independent model validation, causal circulation/stratification evidence, public-source reconstruction, authorship approval or a publication release has been established.
