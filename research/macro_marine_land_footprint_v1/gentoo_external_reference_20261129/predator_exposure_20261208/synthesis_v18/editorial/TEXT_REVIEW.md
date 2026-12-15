# Independent v0.18 scientific text review

14 December 2026 (Asia/Tokyo). Read-only comparison of the edited main manuscript and Supporting Information against v0.17 and `EVIDENCE_MAP.md`; no numerical analysis, sensitivity run or test was repeated. Locations below refer to the draft read before the parent's editorial corrections.

## Verdict

**No blocking numerical, denominator, physical-sign or population-mapping error was found. One general methods statement needs an explicit exception to remain consistent with a retained older estimator.** The shorter manuscript preserves the scientific conclusion and its regional scope. All suggested changes below are wording changes; none requires recalculation or changing saved numbers.

Reviewed files: `deliverables/mina_v018_core_author_review/manuscript/MANUSCRIPT_V0_18_CORE.md` and `deliverables/mina_v018_core_author_review/manuscript/SUPPORTING_INFORMATION_V0_18.md`.

## 1. Methods wording correction

**Main line 37 — blanket rule for conditional means.** The sentence “Conditional percentages and means divide aggregated weighted numerators by their stated support; they are not unweighted averages of tile or model ratios” is too general. The retained SI line 123 explicitly describes the local minimum-native-offset summaries **18.13/20.65 m** as conditional means **averaged across informative models**. These older local summaries are not the newly aggregated-mass bridge/density estimands.

Suggested replacement, keeping the existing estimates:

> Unless explicitly described as averages across informative models, conditional percentages and means divide aggregated weighted numerators by their stated support; they are not unweighted averages of tile or model ratios.

Alternatively, restrict the rule explicitly to the paired surface geometry and the selected-query bridge/hydrographic summaries. Preserve the SI's existing label for the older local offset means. This is a reporting-scope correction, not a finding that the stored estimators were calculated incorrectly.

## 2. Small corrections advisable

| Location | Current wording / issue | Proposed correction |
|---|---|---|
| Main line 112 | “Wide-radius support comprised all 13 models … seven … two …” can be read as the number passing data-support gates. All 13 models remain in each tolerance; these are counts with nonzero recovery. | “Wide-radius recovery was nonzero in all 13 models at half SD and absolute tolerance, seven at SD1, and two at 2 SD …” Keep all numbers. |
| Main line 98 and line 140 | “the independent mean/residual account” and “independently addresses the direction” invite a statistical-independence interpretation, although these comparisons share fields/models. Nearby text correctly denies independent validation. | Use “the separate mean/residual account” and “separately addresses the direction.” |
| Main heading, line 109 | “Figs S3-S5” denotes S3 through S5 and includes S4, which is the adjacent-hydrography figure rather than the shallow bridge. | “Figs S3 and S5.” |
| SI line 59 | Old phrase “corrected depth samples above 5 m” is ambiguous about which side of the depth threshold is retained; the edited main Methods already says “deeper than 5 m.” | Align SI to “corrected depth samples deeper than 5 m.” No threshold or number change. |

## 3. Summary of substantive checks

**Bridge ranges and denominators are correct.** Main lines 110–116 retain high-emissions recovered split mass of **1.38–1.78% of all references at 100 km** and **2.00–44.46% at 1,000 km**. The primary **1.38/15.15%** all-reference masses are correctly distinguished from **70.35/100%** of split references and from **20.10/99.05%** paired support. Main line 114 preserves the conditional/unconditional contrast. MRI's **50.72% share**, the **8.09%** omission result, **18.98%** institution result, and wide 2-SD **2-model/85.43% CMCC** concentration retain the original meaning. No statement says that all four tolerances recover the same queries or that high emissions universally increase local recovery.

**Table 1 maps the reference populations correctly.** The 27-model surface/coastal/tracking analyses are separated from the 13-model regional archive. The bridge retains shallowest or near-30-m historical queries on the common regional roster, the directional control uses near-30-m references, and the empirical-cap transfer uses identical local near-30-m climate references with 47/118/11 deployment distributions. Table 1's bridge row emphasizes deeper recovery; Methods lines 63–65 retain the full shallower/deeper/both/residual partition, so it does not erase contrary near-30-m classifications. The surrounding Introduction and Discussion explicitly prevent treating the regional bridge as a vertical continuation of every circumpolar surface query.

**Physical signs and units are preserved.** The shallow bridge retains warmer/saltier matches and positive wide-radius mean deeper-minus-reference temperature at 2 SD (**+0.291°C**) and SD1 without MRI (**+0.033°C**). The comparison is at the same future cell, not temporal change. Near-30-m adjacent candidates and selected matches have distinct denominators. The density text uses **kg m−3 per 10 m**, preserves the historical-to-high means and mixed **7/6, 7/6, 6/7** model directions, and retains the common-EOS/monthly-climatology limitation. No mixed-layer depth, mixing process, native-EOS or biological mechanism is newly inferred.

**The principal contrary outcomes remain visible:** used locations lack a consistent excess over available waters (main 105–107); directionality does not consistently strengthen under high emissions (123, 125, 144); warmer/saltier shallow-bridge witnesses prevent a universal cooling explanation (116, 135); and stage-matched chinstrap/Adélie ordering prevents a fixed vulnerability ranking (130, 148). The failed sea-ice scalar-ranking criterion is retained in SI86, original eight-model complete-recovery generalization fails explicitly in SI108, Hukuro's negative three-axis increment remains in SI105/main107, and unsupported Crozier remains in main60/SI127. These are preserved limits rather than erased analyses.

The review found no altered existing result value requiring correction. Material qualifications moved into the SI remain identifiable, including the archived Fig.2e rank execution, the not-newly-replayed 96-setting envelope sensitivity, BAS current-release provenance, model non-independence and the absence of demonstrated biological transfer. The title/abstract/legend identity checks were supplied by the parent's document receipt; this review did not rerun those checks.
