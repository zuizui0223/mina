# Author review brief — v0.5 (2026-12-13)

## 主題
高排出で、南極沿岸の表層において、水温と塩分のそれぞれの類似環境は残っていても、それらが同じ場所に揃わなくなる。さらに、表層で消失した組み合わせが水柱の中には残る可能性がある。生物の実際の応答や適応を示した研究ではない。

## 証拠の階層
| Endpoint | Exact scope | SSP245 → SSP585 or paired comparison | Evidence source |
|---|---|---|---|
| 3-axis joint loss | 1346 coastal tiles, 27 models, annual SD1, 1000 km, all historical queries | 10.50 → 30.44% | ../synthesis_v04/MANUSCRIPT_V0_4.md |
| 3-axis joint-only loss | same all-query denominator | 6.69985 → 16.19421%; 47.6% of total scenario increment | ../noncoincidence_mechanism/RESULT.md |
| Marginal/rank contributions | same C endpoint | +7.79312 / +1.70123 pp; descriptive, not causal | ../noncoincidence_mechanism/RESULT.md |
| Paired T/S disjoint sets | identical references with both scalar matches in both scenarios; 87.2326% support, no SIC condition | 2.9188 → 15.7687%; 27/27 | ../thermohaline_geometry/RESULT.md |
| Paired T/S min separation | same reference subset, zero when intersecting | 3.113 → 23.782 km; 27/27 | ../thermohaline_geometry/RESULT.md |
| Tracked T/S separation | 11 source/site/stage panels; 190 penguin histories, 78 restricted petrel birds | 11/11 aggregate positive, 7/11 relative-distance increments positive; no consistent used-water excess | ../thermohaline_tracks/RESULT.md |
| Depth feasibility | 38 regional breeding tiles, eight completed models, two-axis T/S, historical shallow queries | high SSP585: 15.3024% shallow → 0% to 50 m (SD1); MRI contributes 81.5841% of baseline mass | ../vertical_cmip6/STAGE1_RESULT.md |
| Fixed-level sensitivity | MRI, identical horizontal support, SD1 | 99.8747% at 1m → approx. 0.03% at 30.5m → 0% at 40m | ../vertical_cmip6/STAGE1_RESULT.md |
| Local observed depth representation | 3448 swarms, 1024 reference profiles, 15 dates, identical candidate profiles; fixed .25C/.1 salinity thresholds | 74.0490% shallow loss → 2.6404% same-depth loss | ../acoustic_depth_bridge/LOCAL_ANALOGUE_AND_DIVE_RESULT.md |
| Biological bridge | Palmer resources, dive join | chl partial; krill and PP not robust; no co-located dives; no transferable biological response | ../observed_resource_bridge/RESULT.md; ../primary_production_bridge/RESULT.md; ../vertical_resource_bridge/RESULT.md; ../acoustic_depth_bridge/LOCAL_ANALOGUE_AND_DIVE_RESULT.md |

## Figure sequence
1. Surface three-variable partition and tolerance sensitivity.
2. Paired T/S geometry, aggregate paired-reference contrast and descriptive statistical decomposition. This is the primary figure.
3. Tracked marine-use comparison, including matched available waters and model-support counts.
4. Bounded regional depth comparison and separate local observational representation check. Do not combine their denominators or depict one as validation of the other.

Coastal maps and three-axis tracking results move to supplementary figures. Full model-level and tile-level tables are not committed in this editorial update; figure legends specify planned panels, not rendered figures.

## Prior-art boundary
Depth-resolved climate velocity and vertical analogue searches already exist (doi:10.1038/s41558-020-0773-5; 10.1038/s41558-022-01476-5; 10.1038/s41558-025-02300-6; 10.1016/j.ecolind.2026.115018). The candidate contribution is the paired finite-domain thermohaline match-set geometry in Antarctic coastal and observed seabird-use contexts, plus a bounded depth-sensitivity demonstration. No first-ever 3D analogue claim.

## Decision and next gate
- Preserve v0.4 and all earlier manuscripts. v0.5 is the same paper, not a separate submission.
- Surface 27-model result remains the primary inference. Vertical results are a regional feasibility/representation analysis, not an Antarctic-wide estimate.
- Do not treat nesting as empirical direction: adding candidates cannot increase loss. Use fixed-level identical-support contrasts and report baseline failure mass/model heterogeneity.
- If broad 3D claim is sought, expand the pre-existing fixed-depth roster only under the archived design, first diagnose ACCESS calendar coverage, retain failures and zero-loss models, report institution weighting and MRI omission, and test historical depth-specific queries on equivalent support. No outcome-driven roster changes. Otherwise retain the limited pilot and proceed to author review.
- DDI is a provisional target, not a submission decision. Rights/AADC, complete public replay, actual figure rendering/visual audit, publication overlap and author approval remain open.
- No new numerical run, new raw data, merge or submission in this revision. The archived result records were checked, not independently reproduced.
