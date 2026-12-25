from pathlib import Path
import json
import re
import hashlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if HERE.name == 'editorial':
    OUT = HERE.parent
    SRC = OUT  # The unabridged v0.17 input manuscript is retained in this package.
else:
    SRC = ROOT / 'deliverables/mina_v017_core_author_review'
    OUT = ROOT / 'deliverables/mina_v018_core_author_review'
WORK = HERE
old = (SRC / 'manuscript/MANUSCRIPT_V0_17_CORE.md').read_text()

def sec(heading):
    pattern = r'^' + re.escape(heading) + r'\n(.*?)(?=^#{1,' + str(len(heading.split()[0])) + r'} |\Z)'
    m = re.search(pattern, old, re.M | re.S)
    if not m:
        raise ValueError(heading)
    return m.group(1).strip()

def paras(heading):
    return [p for p in sec(heading).split('\n\n') if p.strip()]

title = old.splitlines()[0]
abstract_block = sec('## Abstract')
abstract = abstract_block.split('\n\nKeywords:')[0].strip()
keywords = 'Keywords:' + abstract_block.split('\n\nKeywords:')[1]
intro = paras('## Introduction')
result_surface = paras('### Higher emissions increase both forms of surface analogue loss (Fig. 1)')
result_pairwise = paras('### Most additional noncoincidence is already apparent in pairwise intersections (Fig. 2)')
result_geometry = paras('### Surface thermohaline match sets separate on the same historical references (Fig. 2)')
result_geography = paras('### Geographic heterogeneity and breeding distributions (Supplementary Fig. S1)')
result_tracking = paras('### Surface thermohaline separation extends to tracked use (Fig. 3)')
result_depth = paras('### Regional depth recovery depends on horizontal search radius and direction (Fig. 4)')
result_bridge = paras('### Horizontally separated shallow conditions can have joint counterparts deeper (Supplementary Fig. S3)')
result_signy = paras('### Directional recovery and empirical depth-envelope contrasts recur at Signy (Fig. 5)')
result_offset = sec('### Historical vertical differences reproduce part of deeper recovery (Table S9)')
result_density = sec('### Deeper matches occupy cooler, saltier lower layers (Figure S4; Table S10)')
legend_section = sec('## Figure legends — proposed revised sequence')
legend_blocks = [p.strip() for p in legend_section.split('\n\n') if p.strip()]
main_legends = [p for p in legend_blocks if re.match(r'\*\*Figure [1-5]\.', p)]
supp_legends = [p for p in legend_blocks if re.match(r'\*\*(?:Supplementary )?Figure S[1-5]\.', p)]
assert len(main_legends) == len(supp_legends) == 5
references = sec('## References')

main = title + '''

Running title: Three-dimensional ocean climate exposure

**Author-review manuscript v0.18 | 14 December 2026.**

Author information: [Authors to supply the agreed author list, affiliations, corresponding-author details and ORCID.]

## Abstract
''' + abstract + '\n\n' + keywords + '''

## Introduction
''' + '\n\n'.join(intro[:3]) + '''

Breeding-stage-dependent horizontal and vertical niche partitioning is established at Signy (Clewlow et al., 2019). Depth-resolved thermal exposure and vertical climate velocity are also established (Brito-Morales et al., 2020; Santana-Falcón & Séférian, 2022; Gruenburg et al., 2025), including three-dimensional temperature analogue velocity in the Mediterranean (Rizzi et al., 2026). We examine joint temperature-salinity availability within domains anchored to seabird breeding sites, and use independent tracking and pressure records to relate the physical comparison to observed marine use. The domain and depth caps describe search opportunity; they are not measured physiological or movement limits.

We first quantify surface temperature-salinity separation across 27 models and a fixed Antarctic coastal frame. Within a separate 13-model regional archive, we then identify shallow historical references whose separate future temperature and salinity matches coexist as a joint match at greater depth. Finally, comparisons of one adjacent layer above and below near-30-m references test whether recovery favors the deeper direction under equal horizontal and depth-level opportunity. Signy depth envelopes provide a separate assessment of the matches admitted by observed depth-use distributions. The regional bridge follows identical references within that regional analysis; it does not follow the circumpolar surface queries into the water column. These comparisons share climate models and are not independent validations.

## Materials and methods

### Coastal frame and climate fields
The analysis uses a fixed 10-km Antarctic polar stereographic grid derived from the SCAR Antarctic Digital Database coastline (v7.12; Gerrish et al., 2026) and rock-outcrop inventory (v7.3; Gerrish, 2020), with a 5-km coastal band. Of 1,722 opportunity tiles, 1,362 were in the original common climate-model roster and 1,346 passed the full-radius support gate. We retained the previously frozen 27 CMIP6 models from 16 institutions, one accepted member per model. Tables S6-S7 identify model members, grids, experiments and source versions.

The common marine frame uses approximately 25-km EUMETSAT OSI SAF OSI-450-a1 v3.1 centres south of 45°S and a fixed historical summer validity mask (EUMETSAT OSI SAF, 2025). The mask defines sample locations; observed sea-ice values do not replace model fields. Sea-ice concentration (SIC), sea-surface temperature (SST) and surface salinity (SSS) were jointly aligned to audited native centres, with maximum mapping displacement of 100 km. The shared frame retains 33,711 of 34,135 candidate centres. An eligible coastal tile requires at least five common centres at 2-100 km and twenty at 2-1,000 km, with at least 80% of fixed candidate support in each domain. Repeated mappings to native cells do not create independent 25-km model resolution.

Calendar-month climatologies were calculated separately for December, January and February (DJF) over 1995-2014, 2041-2060 and 2081-2100. SSP2-4.5 and SSP5-8.5 comparisons hold historical queries and geographic support fixed. Each historical centre-month within 2-100 km of a coastal anchor is a query; future candidates lie within 2-1,000 km of that anchor. Centres and months receive equal weights within tiles, followed by equal tile and model weights. Institution-equal and 250-km-block-equal summaries assess weighting sensitivity. All radii describe geographic search domains, not feasible movement routes. Table 1 distinguishes the reference populations used in the subsequent comparisons.

### Component availability, joint matching and tolerances
Let x=(x_1,x_2,x_3) be a historical reference vector, Y the same-month future vectors, and t_j a positive tolerance for variable j. S_j(x)=1 when at least one y in Y satisfies |x_j-y_j|≤t_j. J(x)=1 when a single y satisfies all componentwise constraints. Three exhaustive, mutually exclusive outcomes follow: individual-match absence U=1-product_j S_j; all individual matches present but no joint match C=product_j S_j-J; and a joint match J. Total joint loss is L=1-J=U+C. Scalar matches may occur at different centres. Consequently, C is nonnegative by construction, while its scenario contrast is not.

Unless stated otherwise, percentages represent weighted historical centre-month reference mass. Conditional percentages and means divide aggregated weighted numerators by their stated support; they are not unweighted averages of tile or model ratios. Counts of positive, tied, undefined or nonzero model outcomes are reported separately. In particular, C/(1-U) conditions on scalar availability within each scenario and does not itself retain identical scalar-matched references between scenarios.

The primary model-specific tolerance is one historical annual standard deviation (SD) for each variable: the square root of the weighted mean within-centre, within-calendar-month sample variance over the twenty historical years. Calibration retains the original equal tile/month/centre weighting and is fixed across future scenarios, locations and biological cohorts. This separates interannual variability from the seasonal cycle. Annual 0.5 and 2 SD and original absolute tolerances (10 percentage points SIC, 0.25°C SST and 0.1 practical salinity units SSS) are fixed sensitivities. Detrended annual variability, decadal RMS differences and scalar nearest-analogue quantiles provide additional calibration checks (Supporting Information, ST1 and SR1). None is a physiological tolerance. The descriptive 1995-2004 versus 2005-2014 split uses shorter climatologies than the future comparison and is not an independent equal-duration validation.

### Surface match-set geometry and field accounting
For the three-axis endpoint, we identify references with at least one empty pairwise intersection and those for which every pair intersects but no centre matches the triple. Pair-empty flags overlap and cannot be added as driver contributions. For the separate two-variable temperature-salinity (T/S) geometry, we retain references with both individual matches under both scenarios. Within this unchanged paired cohort, minimum separation is the smallest great-circle distance between the two scalar match sets, including zero where they intersect. The spherical radius is 6,371.0088 km. Paired support is recorded explicitly and differs across target radii and tolerances. Distances describe sets of sampled climate matches, not climate velocities or animal travel.

For newly disjoint paired references, we classify whether all temperature-matching centres are too fresh or too saline, and all salinity-matching centres too cold or too warm, relative to the tolerance. Symmetric field recombinations separately exchange scenario marginal values and spatial rank arrangements, T and S fields, or domain/month means and residual spatial variation. Each two-term account sums to its own endpoint contrast; different accounts are not additive together. They are descriptive statistical constructions, not physically consistent ocean simulations or causal interventions. The three-axis rank panel retains its archived execution; the other primary surface geometry and field-swap outputs were independently replayed. Exact definitions, tie handling and replay boundaries are in ST1 and SR2.

### Breeding records and observed marine use
We report East Antarctica (30-150°E; 339 eligible tiles) and 108 MAPPPD tiles with positive contemporary Pygoscelis breeding records during 2017-2023 (Oceanites, Inc., 2026). Breeding records are not an effort-standardized presence-absence survey. The broader historical breeding cohorts are outside this core candidate (ST1).

Tracking comprises stage-labelled BAS Signy GPS records (Ratcliffe et al., 2025a, 2025b; Trathan et al., 2025a), RAATD adult GPS-derived trajectories at Hukuro Cove and Pointe Géologie (Ropert-Coudert et al., 2020), and Antarctic petrel records at Svarthamaren (Tarroux, Cherel, et al., 2020; data: Tarroux, Descamps, et al., 2020). The primary penguin support gate retains 190 of 196 histories and 24,953 DJF positions in ten species/site/stage panels. The petrel panel restricts completed tracks to a living nest at departure and HMM states 2-3, retaining 78 birds, 79 bird-seasons and 15,438 positions. These states do not identify prey capture. RAATD trajectories lack breeding-stage labels; protocols are not pooled.

Each position is matched to its nearest raw marine sample centre within 25 km (15-km sensitivity), with no nearest-wet rescue. Position and centre must occupy the same 100-km radial band from the anchor, with at least three eligible centres per band. Retained histories require at least five matched positions and 80% support among in-domain positions. Available waters use the observed month/radial-band weights and equal weights among eligible centres within bands. Deployments are averaged within seasons and seasons within source panels; petrels are averaged by birds within seasons. Used and available cohorts can differ in paired support. These comparisons evaluate model climatologies at historical use locations and do not estimate preference or future behavior.

### Regional references and depth-direction control
The depth archive retains 13 models from ten institutions and 38 fixed breeding tiles in four blocks within 250 km of a pre-fixed Palmer-area centre (64.8°S, 64°W). Model inclusion followed exact-store calendar, depth and decoded-resource gates (ST1). This is a regional subset, not a representative Antarctic-wide depth ensemble. It uses common wet native levels, original DJF periods, and the surface-derived T/S tolerances; no sea ice is evaluated at depth. There is no vertical interpolation or wet remapping.

Historical queries lie 2-100 km from each anchor at either the shallowest native level (0.506-6 m) or the level nearest 30 m (25-32.21 m). The shallow and near-30-m comparisons share the original common wet horizontal roster. Future searches use the same fixed reference depth or common-valid native levels to 50 or 100 m, with 100, 300, 500 or 1,000-km anchor-centred radii. Historical queries remain fixed when the radius changes. Expanding a nested candidate set cannot increase loss; the residual loss and composition of recovery are empirical. We partition fixed-depth failures into exclusively shallower, exclusively deeper, bidirectional recovery, or no match to 100 m.

The directional control compares exactly one immediately shallower and one immediately deeper native layer around the near-30-m reference, using identical horizontal candidates valid at shallow, reference and both adjacent levels across months and periods. Adjacent offsets have a ratio ≤1.25 and absolute difference ≤2 m; six models have exactly equal 10-m offsets. The primary comparison uses 100 km and annual SD1. Other tolerances, 1,000 km, institution weights and MRI omission are retained. This controls candidate number and horizontal location, not physical differences between fields.

The two local anchors are Biscoe Point (BISC; 64.8114°S, 63.7775°W) and Gourlay Point, Signy (GOPT; 60.7309°S, 45.5863°W). Both use the original 33,711-centre marine frame, the same 13 depth models and identical historical/future support within 2-100 km. The shared ensemble is not independently replicated by region. Complete larger-radius coverage was not established for both local archives. Cape Crozier failed the primary common-frame support gate and supplies no third-anchor evidence.

### Connecting separation and recovery for identical regional references
The regional bridge tracks the same historical reference from its fixed-layer classification to its depth classification, for both shallowest and near-30-m references and 100/1,000-km searches. Individual-match absence is separated from a split outcome in which T and S each match but no fixed-layer joint match exists. Each query is then assessed for shallower-only, deeper-only, bidirectional recovery or residual loss. All four fixed tolerances are retained. The paired subset P contains individual matches in both scenarios; conditioning further on split changes the denominator between scenarios. Reference cohorts also differ across radii and tolerances.

For each split/deeper-only query, the selected match is at the shallowest matching native level, then the minimum standardized Chebyshev distance within that level, with native-index tie breaking. At this same future horizontal cell, the reference-layer residual relative to the historical query plus the deeper-minus-reference T/S difference equals the deeper-layer residual. Conditional means divide aggregated query-weighted numerators by split/deeper-only mass. Model-equal, institution-equal and MRI-omission summaries retain undefined zero-denominator outcomes. At the shallowest layer, any depth recovery is necessarily deeper; the bridge itself is not the directional control.

### Empirical depth envelopes and hydrographic diagnostics
Separately acquired BAS Signy pressure records (Ratcliffe et al., 2025c, 2025d; Trathan et al., 2025b) provide 47 Adélie, 118 chinstrap and 11 gentoo deployments, not necessarily unique birds. The primary envelope is each deployment's 95th percentile of corrected depth samples deeper than 5 m, with a 61-minute baseline correction and a 100-m maximum analysis cap. Unclipped distributions are shown; dive-event maxima, alternative corrections and stage-matched 2013 guard/incubation cohorts are separate sensitivities. The same deployment cap distributions are applied at both local anchors, weighting deployments equally in addition to historical reference weights. They are observed-use envelopes, not physiological limits.

To describe near-30-m directional recovery, we hold future reference-layer T/S and candidates fixed while replacing adjacent-minus-reference differences with historical offsets. Seven predefined algebraic fields include independent T/S exchanges and zero-offset controls (Table S9). We also describe eligible adjacent lower-layer T/S differences and selected lower-only matches. Common-equation-of-state (EOS) potential-density contrasts use standard-composition salinity, (35.16504/35) times archived salinity, with archived temperature treated separately as Conservative Temperature or zero-pressure potential temperature (IOC et al., 2010; McDougall et al., 2021). Exact symmetric finite differences separate thermal and haline terms; exact-Gibbs checks and raw-centre/unique-native weights are retained (Table S10). These are densities of monthly climatological fields, not native-model density, mixing rates or mixed-layer depth.

### Reporting and reproducibility
Scenario contrasts retain their specified historical query cohort and calibration. No p-values treat climate models, locations or serial fixes as independent biological replicates. This synthesis follows exploratory work; each later calibration or diagnostic was fixed before its own outcomes, not before the entire research program. Supporting Information gives extended methods, sensitivity and contrary results, and source/replay qualifications. All result values and five main figures are retained from v0.17; this version consolidates their presentation.

**Table 1. Reference populations and the question each comparison answers.** Model counts are descriptive ensemble membership, not independent biological sample sizes. All comparisons use DJF climatologies; the regional analyses omit sea ice at depth.

| Comparison | Models and geography | Historical reference | Interpretation |
| --- | --- | --- | --- |
| Surface availability | 27 models; 1,346 coastal tiles | Surface centre-month vectors at 2-100 km | Component loss, joint loss and paired T/S separation within 1,000 km |
| Breeding and observed-use locations | Same 27 models; 108 recorded breeding tiles; 11 tracking panels | Surface vectors at recorded tiles or supported tracking positions | Geographic occurrence of the physical discrepancy; used/available comparison |
| Same-reference regional bridge | 13 models; 38 regional tiles | Shallowest or near-30-m vectors on the common regional roster | Split at the reference layer and joint matching deeper for the identical query |
| Direction of depth recovery | Same 13 models; 38 tiles and two local anchors | Near-30-m vectors | One adjacent level above versus below, with identical horizontal candidates |
| Signy depth-envelope transfer | Same 13 models; Biscoe and Signy | Identical local near-30-m vectors | Matches admitted by the observed depth caps from 47/118/11 deployments |

## Results

### Higher emissions increase surface loss and T/S separation (Figs 1-2)
''' + '\n\n'.join(result_surface[:3]) + '\n\n' + result_pairwise[0] + '\n\n' + result_geometry[0] + '''

Descriptive accounting of the three-axis joint-only increase assigned +7.79 percentage points to marginal-value changes and +1.70 to rank arrangement. On the separate all-reference T/S endpoint, the +8.49-point disjoint increment was partitioned into +5.42 points for temperature and +3.07 for salinity field swaps; the independent mean/residual account assigned +7.08 and +1.41 points. These accounts have different endpoints or constructions and are not additive together. Domain/month mean SST rose by 0.917°C and SSS fell by 0.068 practical salinity units on the model/tile mean. Contributions varied geographically and do not identify circulation or freshwater mechanisms (SR2).

### The separation occurs at breeding and tracked-use locations (Fig. 3)
''' + result_geography[0] + '\n\n' + '\n\n'.join(result_tracking) + '''

The three-axis partition also showed joint-only loss at all ten penguin panels under high emissions and at restricted petrel positions (Fig. S2; SR4). Its scenario increment was positive on the model mean in nine of ten penguin panels, with a negative result at Hukuro. The used/available comparison did not establish a consistent excess of joint-only loss at used locations.

### Shallow separated conditions can match jointly at depth (Figs S3-S5)
In all eight predefined high-emissions tolerance-radius settings, a nonzero fraction of regional shallow references had separate future T and S matches at the reference layer and a joint match deeper. At annual SD1, this recovered split mass comprised 15.15% of all historical references within 1,000 km, versus 1.38% within 100 km. These values correspond to 100% and 70.35% of split references, respectively. The full-column residual loss at 100 km was 36.13% of all references. The wider search therefore reveals the connection clearly, while local recovery remains incomplete.

At 1,000 km and SD1, split/deeper-recovered mass increased from 0.27% under moderate emissions to 15.15% under high emissions; seven models contributed nonzero high-emissions mass. MRI supplied 50.72% of that recovered mass, and omission of MRI reduced the mean to 8.09%. Institution-equal weighting gave 18.98%. Across the four tolerances, high-emissions recovered split mass ranged from 1.38-1.78% of all references at 100 km and 2.00-44.46% at 1,000 km, remaining nonzero after MRI omission. Wide-radius support comprised all 13 models at half SD and absolute tolerance, seven at SD1, and two at 2 SD; CMCC supplied 85.43% at 2 SD. These settings do not recover an identical cohort across different tolerances.

The paired SD1 reference subset comprised 99.05% of mass at 1,000 km but only 20.10% at 100 km. Within these fixed scenario-paired cohorts, the split fraction increased from 0.27% to 15.29% and from 2.52% to 9.27%, respectively. At 100 km, however, unconditional split mass decreased because individual-match absence increased; a positive paired contrast does not imply more recovered mass among all local references. Complete classifications and both denominators are retained in Tables S8/S11.

Every selected high-emissions deeper match in the shallow-reference bridge was saltier than the same future cell's reference layer. At SD1, cooler/saltier differences accounted for 93.57% of selected recovered mass at 100 km and 75.92% at 1,000 km; the remainder was warmer/saltier. Conditional first-match depths averaged 28.48 and 19.40 m. The wide-radius mean temperature difference was positive at 2 SD (+0.291°C) and after MRI omission at SD1 (+0.033°C). The common result is restored joint T/S matching, not universally cooler water. These are conditional vertical differences within future climatologies, not temporal changes or movement of a surface water mass.

### Near-30-m recovery favors the deeper direction (Figs 4-5)
Within the 38-tile region, annual-SD1 high-emissions loss at the near-30-m reference depth was 4.63% within 1,000 km, falling to 0.16% when levels to 50 m were searched and zero to 100 m. Only six of thirteen models had initial fixed-depth failures at this radius; all recovered them. Complete recovery did not extend to every tolerance or historical reference definition. Shallow-reference loss on the same support remained 0.88% after searching to 100 m, with residual failure in CESM2-WACCM (SR5).

''' + result_depth[1] + '\n\n' + result_depth[2] + '''

At Biscoe and Signy, all 13 models met local and adjacent-layer support. The 32 and 49 historical raw centres mapped to only 5-13 and 8-16 distinct native horizontal cells, respectively. Under high emissions, fixed-depth/full-column loss was 70.27/31.81% at Biscoe and 61.33/3.82% at Signy. All recovered mass matched only deeper levels. In the one-layer-per-side control, deeper-only versus shallower-only recovery was 8.65/0% of all references at Biscoe and 13.81/0% at Signy. Eight models favored deeper recovery and five tied at each anchor. The exact equal-offset six-model subset gave contrasts of +12.67 and +3.51 points, with three positive and three tied models at each. High-emissions ensemble contrasts remained positive at all four tolerances; one Signy model reversed at half SD. Moderate-emissions SD1 contrasts were +16.91/+13.92 points. Thus the local tests support the deeper direction, while neither independent regional replication nor a stronger bias under high emissions is established.

### Observed depth envelopes change the physical matches admitted (Fig. 5)
The Signy time-sample q95 deployment medians were 53.61, 65.30 and 92.78 m for Adélie, chinstrap and gentoo, respectively. Applying these same deployment cap distributions to Biscoe gave high-emissions losses of 46.34%, 41.58% and 32.08%; at Signy the values were 27.98%, 19.95% and 5.60%. Gentoo-minus-Adélie contrasts were -14.26 and -22.38 percentage points, with twelve and eleven negative models and all remaining models tied. The earlier 96-setting regional transfer remains an archived sensitivity, not a newly completed all-setting replay (SR6).

The ordering did not define fixed species vulnerability. At Signy, the pooled chinstrap-Adélie ordering reversed within stage-matched cohorts: guard-stage losses were 15.08/21.72/6.58% and incubation losses were 32.07/44.80/4.74%, in Adélie/chinstrap/gentoo order. Geographic contrasts also varied among models: Adélie-type loss was lower at Signy than Biscoe in six models and higher in seven despite a lower ensemble mean. A wider cap admits a larger nested candidate set; lower residual loss does not establish greater protection from emissions or biological access to the matching water.

### Hydrographic structure accompanying near-30-m recovery (Fig. S4)
''' + result_offset + '''

For the near-30-m adjacent-layer comparison, all eligible lower-layer candidates were saltier and had positive common-EOS density contrasts relative to the reference layer in historical and future fields. Under high emissions, cooler/saltier differences comprised 99.93% of regional candidate mass, 99.92% at Biscoe and 100% at Signy; the corresponding fractions among selected lower-only references were 99.87%, 100% and 100%. This is distinct from the shallow-reference bridge, where warmer/saltier deeper matches also occur.

Mean background density contrasts decreased from 0.185 to 0.171 kg m−3 per 10 m regionally, 0.193 to 0.187 at Biscoe and 0.105 to 0.094 at Signy. Increased thermal contributions were offset by reduced haline contributions on the ensemble mean. Individual model directions were mixed (increasing/decreasing: 7/6, 7/6 and 6/7), and thermal-versus-haline dominance was not universal. Both temperature conventions and exact-Gibbs calculations retained positive density contrasts (Table S10). These descriptions characterize available adjacent layers; they do not establish changing mixing or a mechanism that caused matching.

## Discussion
Our central finding is that projected climate change reorganizes the availability of familiar marine conditions horizontally and vertically. At the surface, T and S matches increasingly occur in different places even when neither condition has disappeared from the search domain. This paired-reference separation is the strongest result, shared across all 27 models. The regional same-reference comparison then identifies particular shallow reference conditions whose separate T and S matches coexist as a joint match deeper. An adjacent-layer control around 30 m independently addresses the direction within the regional analysis: deeper recovery exceeds shallower recovery with one level on either side and identical horizontal candidates. These three steps establish surface separation, a regional connection to deeper matching, and direction under controlled search opportunity.

The connection is strongly dependent on the domain and model. At SD1, the regional shallow split-to-deeper result is 15.15% of all references within 1,000 km but only 1.38% within 100 km. At the smaller radius, individual-match absence dominates and recovery to 100 m remains incomplete. MRI contributes about half the wide-radius SD1 recovered mass, while the 2-SD result is concentrated in two models. All predefined tolerances retain a positive aggregate connection, but they neither identify the same reference cohort nor establish uniform support across the ensemble. The regional depth archive also differs from the circumpolar surface archive; it cannot extend the depth result to all Antarctic coastal waters.

At near-30-m references, lower-only matches predominantly occupy cooler, saltier adjacent layers with positive common-EOS density contrasts. In the separate shallow-reference bridge, selected deeper matches are consistently saltier while temperature differences can have either sign. Restoring historical vertical offsets retains many identical near-30-m lower-only matches, showing that the existing vertical structure can accommodate part of the future matching pattern. The ensemble-mean background density contrast nevertheless decreases, with mixed individual-model directions. Directional asymmetry also occurs under moderate emissions and does not consistently strengthen under high emissions. These observations support a description of physical availability, without identifying water-parcel movement, mixing, circulation or a universal change in stratification.

Multivariate marine novelty and disappearance, covariance-based novelty and simultaneous environmental-driver emergence are established topics (Mesgaran et al., 2014; Mahony et al., 2017; Henson et al., 2017; Lotterhos et al., 2021), as are regionally differentiated Antarctic climate and ecosystem responses (Krumhardt et al., 2026). Our contribution is a finite-domain, same-query account of separate and co-located matches, followed by a regional depth connection and equal-opportunity direction control. The field recombinations describe contributions from marginal changes, including domain/month means, without making a causal attribution. We do not show that changed covariance causes the mismatch or that this matching rule predicts organisms better than existing metrics. Single-variable diagnostics remain appropriate for processes specifically controlled by ice, temperature or salinity.

The tracking comparison places the physical discrepancy at observed marine-use locations. It does not establish that used locations have exceptional exposure compared with matched surrounding waters, or that animals require the historical joint conditions. Model agreement within tracking panels is weaker than across the coast. The independently acquired Signy pressure records add observed depth use to the physical comparison, but wider caps necessarily allow more candidate levels. Stage-dependent rank reversals and heterogeneous geographic contrasts preclude a fixed species vulnerability ranking. The cap is an observed sample distribution, not a physiological ceiling, a species-wide trait or evidence that a matching layer contains accessible prey. Prior ancillary reproductive, attendance and resource checks did not establish a transferable biological-response relationship and are not used as supporting evidence (Supporting Information, Scope and interpretative limits).

Several scale limits define the conclusion. A historical vector unmatched within 1,000 km may occur beyond that domain or in another month. The monthly climatologies and coarse native grids do not resolve fine-scale ice leads, prey layers, individual routes or simultaneous encountered conditions. Historical SD calibrates physical variation rather than organism tolerance, and the historical split differs in averaging duration. Climate models share development ancestry; the two anchors share models and provide only one local anchor per geographic setting. Repeated fixes and distinct tracking protocols are not independent biological replicates, and breeding records are not standardized absences. These limits do not remove the modeled separation, but they determine which biological questions remain open.

For Antarctic coastal waters, the projected loss of a familiar surface combination can coexist with persistence of its components elsewhere and, for some regional references, joint availability deeper in the water column. Consequently, a physical refuge assessment must specify the combination, horizontal domain and depth range being retained. At the local 100-km scale, substantial unmatched conditions remain, even with a 100-m search. Connecting this physical structure to population persistence requires species- and stage-specific evidence on joint horizontal access, depth use, prey and foraging costs. The present results identify where and in which direction familiar physical combinations remain available; they do not demonstrate that organisms can exploit them.

## Data and code availability
This author-review version has not been deposited in a permanent public archive. The accompanying review package contains the manuscript, Supporting Information, ten figure pairs, derived tables, numerical replay scripts and provenance receipts. Tables S6-S7 specify 321 actual CMIP6 store versions and 81 verified experiment-level citations. Equations, parameters, support rules and replay boundaries are documented in the main Methods, ST1 and the code receipts. The retained sources are the fixed coastal frame, 27-model surface archive, 13-model regional depth archive, BAS GPS, RAATD, NPDC and BAS Signy TDR records. No uncertain Palmer tag CSV, LTER measurement or acoustic observation enters the retained results. No raw animal locations are distributed in the review bundle.

The current released BAS GPS input was used for the numerical reconstruction; its byte identity to the old ZIP wrapper is not established. Figure 2e retains its archived rank summary, and the original 96-setting depth-envelope transfer is not newly replayed in full. These boundaries are described in ST1 and SR6. The final public data/code location and persistent identifier, source-specific redistribution plan and code licence remain author decisions. Existing source DOIs and attribution are retained below and in Tables S6-S7.

## Acknowledgements and author declarations
We acknowledge the World Climate Research Programme for coordinating CMIP6, the modelling centres for generating and sharing simulations, ESGF for data access and archiving, and the funders supporting this infrastructure. Tables S6-S7 list the contributing models, institutions, experiments and source versions.

[Author-completion fields: funding and other acknowledgements; contributions; competing interests; ethical and data-use declarations where applicable; related-manuscript disclosure; approval of the final author list and version.]

AI-assisted preparation statement for author review: ChatGPT assisted with drafting and editing text, preparing analysis and verification code, and organizing derived figures and review files in this project. The authors must verify this description against the complete workflow, specify any further tools and uses, and review the underlying analyses, sources and final text before submission. This draft does not assert that human verification or author approval has already occurred.

## References
''' + references + '\n\n## Figure legends\n\n' + '\n\n'.join(main_legends) + '\n'

# A separate technical supplement retains the detailed procedures and all
# moved numerical/contrary-result material, while v0.17 remains in provenance.
methods = sec('## Materials and methods')
methods = methods.replace('### ', '### ST1. ')
supp = '# Supporting Information\n\n' + title[2:] + '''

**Author-review Supporting Information v0.18 | 14 December 2026.**

This document gives extended methods, additional results and qualifications underlying the consolidated main text. The numerical record is unchanged from v0.17. Tables S1-S11 refer to the accompanying machine-readable files; a directory index is provided below. Historical references, model ensembles and candidate weights must not be pooled across analyses. The unabridged v0.17 manuscript remains in the review package as an editorial provenance record.

## ST1. Extended methods and reporting definitions
''' + methods + '''

Percentages throughout the manuscript refer to weighted historical centre-month reference mass unless explicitly labelled as candidate mass, deployment summaries or model counts. Model counts distinguish positive, tied, undefined and nonzero outcomes. The surface paired-reference cohort, the regional bridge cohort and the near-30-m directional cohort are different populations. Density contrasts per 10 m are common-EOS contrasts normalized by adjacent-layer spacing, not native-model stratification estimates.

## SR1. Surface calibration and scalar rankings
''' + '\n\n'.join(result_surface) + '''

## SR2. Pairwise intersections and descriptive field accounting
''' + '\n\n'.join(result_pairwise) + '\n\n' + result_geometry[1] + '''

The three-axis marginal/rank account in Figure 2e is the previously executed archived summary. The T/S geometry and field-swap accounts are separately replayed outputs. Marginal/rank, T/S, and mean/residual decompositions are separate statistical accounts; their terms cannot be summed across constructions or interpreted as process-specific causal effects.

## SR3. Geographic and earlier absolute-threshold results
''' + '\n\n'.join(result_geography) + '''

## SR4. Three-axis loss at observed marine-use positions
''' + sec('### Joint-only surface loss occurs at observed marine-use positions (Supplementary Fig. S2)') + '''

## SR5. Regional radius, reference-depth and bridge details
''' + '\n\n'.join(result_depth) + '\n\n' + '\n\n'.join(result_bridge) + '''

The completed bridge contains 15,808 tile records, 416 model records and 96 weighted summaries. The exact matching-cell record contains 31,956 selected matches. Algebraic closure and weighted event/support identities were checked throughout the saved outputs. An independent source comparison used a fixed sample of 412 events spanning 12,522,456 candidate-depth comparisons; it was not an exhaustive source replay of all 31,956 selected matches. These verification counts describe computation, not biological sample size.

## SR6. Signy depth envelopes, local support and archived sensitivities
''' + '\n\n'.join(result_signy) + '''

The current main Figure 5 is the fully replayed primary two-anchor result. The earlier 96-setting transfer has retained result receipts; this package does not re-label them as a complete new sensitivity-grid execution. Cape Crozier failed the original common-27 geometry gate (one raw centre in each 100-km domain). The older two-model alternate-mask pilot is not pooled with the primary ensemble. The 47/118/11 Signy deployment counts are not established counts of unique birds.

## SR7. Historical offsets and near-30-m adjacent hydrography
''' + result_offset + '\n\n' + result_density.replace('All eligible lower-layer candidates', 'In the near-30-m adjacent-layer comparison, all eligible lower-layer candidates') + '''

The cooler/saltier percentages above belong to the near-30-m adjacent-layer comparison. They must not replace the shallow-reference matching-cell results in SR5 and Figure S5. In the shallow bridge, all selected high-emissions witnesses are saltier, but some are warmer; mean deeper-minus-reference temperature is positive at the wide 2-SD setting and at SD1 after MRI omission. The selected-match summaries are conditioned on successful recovery and are not independent mechanism tests.

## Scope and interpretative limits
The retained estimates describe physical climate availability, not habitat suitability, physiological access or population response. The tracking comparison does not establish selective exposure at used locations, and stage-dependent cap contrasts do not establish species-wide vulnerability rankings. The two regional anchors use the same GCMs. The all-level shallow bridge has no upward candidate level and therefore cannot alone demonstrate a directional preference; the near-30-m adjacent-layer test supplies that control.

The wider research record contains breeding-allocation, reproductive, emperor-attendance, vegetation, resource, acoustic and dive-prey explorations. They are not independent corroboration of this core paper. Prior reproductive and attendance checks did not establish transferable biological-response relationships; some resource and dive-prey comparisons failed observation co-location or support requirements. Withholding ancillary inputs because of scope or source/use-term holds does not make these outcomes positive evidence. Detailed exclusions and shared-data boundaries remain in the scope and related-work audit.

Full raw-source reconstruction is not claimed for every ancestral diagnostic. In particular, the current BAS release is a verified usable source for the GPS replay, while old ZIP byte identity remains unestablished; Figure 2e retains the earlier three-axis rank execution; and the complete original 96-setting Signy transfer is archived rather than newly replayed. All five main figures and five supplementary figures have verified derived-output rendering receipts from v0.17. v0.18 changes document organization and scientific wording only and does not report a new climate-analysis run.

## Supplementary figure legends
''' + '\n\n'.join(supp_legends) + '''

## Machine-readable table and replay index
Table S1 contains the geographic cohorts. Table S2 records climate pins and calibrated scales. Table S3 gives the Biscoe/Signy physical, empirical-envelope, support and cap-curve outputs. Table S4 retains selected sensitivity and contrary outcomes. Table S5 gives the geographic paired-reference reaggregation. Tables S6-S7 identify the model/source roster, actual store versions and experiment citations. Table S8 gives the original annual-SD1 same-reference bridge. Tables S9, S10 and S11 contain the vertical-offset, adjacent-density and completed bridge diagnostics respectively. Exact files are listed in TABLE_INDEX.csv in this package, alongside the original table files and replay scripts.

## References
''' + references + '\n'

main = main.replace('### Shallow separated conditions can match jointly at depth (Figs S3-S5)',
                    '### Shallow separated conditions can match jointly at depth (Figs S3 and S5)')
main = main.replace('the independent mean/residual account', 'the separate mean/residual account')
main = main.replace('Wide-radius support comprised all 13 models', 'Wide-radius recovery was nonzero in all 13 models')
main = main.replace('An adjacent-layer control around 30 m independently addresses the direction within the regional analysis:',
                    'A separate adjacent-layer control around 30 m addresses the direction within the regional analysis:')
main = main.replace('Mean background density contrasts decreased from 0.185',
                    'From the historical climatology to late-century SSP5-8.5, mean background density contrasts decreased from 0.185')
main = main.replace('Conditional percentages and means divide aggregated weighted numerators by their stated support;',
                    'Unless explicitly identified as averages across informative models, conditional percentages and means divide aggregated weighted numerators by their stated support;')
main = main.replace('All comparisons use DJF climatologies;', 'All climate comparisons use DJF climatologies;')
supp = supp.replace('corrected depth samples above 5 m', 'corrected depth samples deeper than 5 m')
supp = supp.replace('Model-mean density contrasts per 10 m decreased from 0.185',
                    'From the historical climatology to late-century SSP5-8.5, model-mean density contrasts per 10 m decreased from 0.185')
supp = supp.replace('changes document organization and scientific wording only and does not report a new climate-analysis run.',
                    'consolidates the text and moves the Figure S1 legend without changing plotted values; it does not report a new climate-analysis run.')

main_path = OUT / 'manuscript/MANUSCRIPT_V0_18_CORE.md'
supp_path = OUT / 'manuscript/SUPPORTING_INFORMATION_V0_18.md'
main_path.write_text(main)
supp_path.write_text(supp)

def words(s):
    # Same transparent whitespace convention as the preceding author-review counts.
    return len(re.sub(r'(?m)^#{1,6} .*$', '', s).split())

body = main.split('## Introduction\n', 1)[1].split('## Data and code availability', 1)[0]
body_without_table = re.sub(r'(?ms)^\*\*Table 1\..*?(?=^## Results)', '', body)
ack = main.split('## Acknowledgements and author declarations\n', 1)[1].split('## References', 1)[0]
old_body = old.split('## Introduction\n', 1)[1].split('## Figure legends', 1)[0]
qa = {
    'version': '0.18', 'analysis_changed': False,
    'title_unchanged': main.splitlines()[0] == old.splitlines()[0],
    'abstract_unchanged': abstract == sec('## Abstract').split('\n\nKeywords:')[0].strip(),
    'abstract_words': len(abstract.split()),
    'main_body_words_excluding_headings_and_design_table': words(body_without_table),
    'main_body_with_design_table_and_headings_words': len(body.split()),
    'acknowledgement_and_author_fields_words': words(ack),
    'conservative_main_plus_table_plus_ack_words': len(body.split()) + len(ack.split()),
    'v017_main_body_words_excluding_headings': words(old_body),
    'main_figures': len(main_legends), 'supplementary_figures': len(supp_legends),
    'main_figure_legends_unchanged': all(x in main for x in main_legends),
    'supplementary_figure_legends_unchanged': all(x in supp for x in supp_legends),
    'reference_block_unchanged': references in main and references in supp,
    'running_title_characters': len('Three-dimensional ocean climate exposure'),
    'keyword_count': len(keywords.removeprefix('Keywords:').split(';')),
    'source_sha256': hashlib.sha256(old.encode()).hexdigest(),
    'main_sha256': hashlib.sha256(main.encode()).hexdigest(),
    'supplement_sha256': hashlib.sha256(supp.encode()).hexdigest(),
    'main_draft_fields_intentional': ['author information', 'author-completion fields', 'AI statement for author review'],
    'numerical_verification': 'Editorial text checks only; unchanged v0.17 numerical QA and figure receipts retained.'
}
(WORK / 'MANUSCRIPT_QA.json').write_text(json.dumps(qa, indent=2) + '\n')
(OUT / 'manuscript/MANUSCRIPT_QA_V0_18.json').write_text(json.dumps(qa, indent=2) + '\n')
print(json.dumps(qa, indent=2))
