# mina × boids — resource quantity, collective organization and realized access (2026-12-07)

Internal research synthesis; not a merged manuscript, preregistered new effect, or claim of a continuous causal chain. boids PR #271 snapshot d1d8026f02aec875e4d68f8b2dea9bffbeee2e27; mina historical prey-transfer branch. No prior fits repeated. The main new question is whether physical climate analogues preserve the distribution of predator-accessible prey aggregations, not only mean numerical density or total biomass.

## Evidence ledger, with endpoints preserved

| Link / scale | Source | Actual result and boundary |
|---|---|---|
| Emissions → physical analogue availability and radial separation | mina GCB radius v0.7, 108 recorded tiles and 27 models | Late-century availability −20.64 pp; joint-survivor radius +187.27 km. Physical diagnostic, not realized foraging range. |
| Climate similarity → krill net-haul density | mina PRIMARY_READBACK.json / DISTANCE_READBACK.json | 3,999 hauls, 1,137 geographic queries; primary three-axis transfer MAE 0.77947 vs SIC 0.75928 and geography 0.76725 (not supported). Post-primary equal-distance diagnostic: discrepancy 0.94089 vs 0.98851 (4.82% smaller), 19/27 models, 47/88 blocks, all five sector omissions positive; common-model geographic gate fails. Historical climatology not realized haul conditions. |
| Fish school geometry → alignment | boids V45 | Same fish species, two distinct designs: adding hull extent beyond speed and local distance improved polarization prediction in 12/12 lab shoals, 50.8% lower MSE at lambda .01; wild local-distance result 29/53, gate fail. No krill transfer, causal climate or survival effect. |
| School encounter vs conditional predator association | boids V28 | Prince William Sound published summaries: March/November detected schools per km ratio 0.382, conditional bird association ratio 1.516, associated schools per km ratio 0.579. Identity, descriptive reuse of source. Not biomass or capture. |
| Predator-relative geometry and capture | boids V25 | Pikes held out: target top-1 geometry 72.37% versus configuration 7.43%; increment of group configuration uncertain. Capture model extra configuration worsened log loss; different endpoint from target choice. |
| Prey extent → occurrence | boids V31b/c | 136 surveys, 6 regions; extent beyond baseline improves dolphin occurrence 0.07656 nats (5/6), penguin 0.03441 (4/6, fails frozen gate). Not a formal interaction or capture effect. |
| Prey density → effort versus realized return | boids V33d | 20 birds, 84 selected patches. Density improves residence and dives for 15/20; only 8 of those also improve count and count/time. Shared endpoints, not independent evidence or causal reduction of efficiency. V19 depth/abundance held-out transfer fails. |
| Social information during search | boids V54 | Date-balanced paired playback vocal contrast +35.07 pp in searching relative to other contexts; 9/10 dates positive; approach 5/10, fails. No prey capture or verified recruitment to food. |
| Prey resources → seabird breeding | boids V27 | Reanalysis of Cury et al. 2011: 5/5 fish ecosystems positive, +0.77467 source breeding-series SD; two contextual krill systems positive but differing measurement types; same published observations, not independent replication or a climate path coefficient. |
| Historic conditions → adult attendance | mina emperor run 47729767048 | All 10 fits converged; T -0.016 [-0.158,0.124], S -0.054 [-0.143,0.036]. Process SD almost identical to ice-only. No biological validation of projections. |
| Breeding abundance → spatial composition | mina frozen Ecology Report | Excess concentration across Palmer and Signy, -19% to -83% effective monitored component number. This is a parallel resource/space distinction in breeding organization, not a measured consequence of prey aggregation. Keep manuscript separate. |

Do not multiply, pool or meta-analyze these effects: outcomes, units, species, sites, times, and observation supports differ. V28 denominator arithmetic and V27 source reanalysis are not independent new observations.

## A direct existing Antarctic link (prior art, not our result)
Riaz et al. (2023), https://doi.org/10.3389/fmars.2023.1060984, Béchervaise Island, KACTAS 2001 and KAOS 2003: original paired acoustic/tracking study, 18 penguins and 747 model observations. Original Table 4: all four dive-effort endpoints associated positively with swarm number (link-scale coefficients 0.31–0.38), not significantly with mean biomass per swarm (0.01–0.06). This comparison is not constant total biomass, causal effect, or evidence about capture or reproductive return. It is a directly relevant prior result; cannot claim discovery of swarm-dependent penguin effort.

New *arithmetic readback* from the published Table 2, not a fit or independent replication. The two surveys had different covered area, so raw total counts and biomass cannot be treated as equal-effort changes. Within-survey depth shares are normalized by each survey's own total.

| Survey | Depth bin (m) | Count | Detected biomass (t) | Count share (%) | Biomass share (%) |
|---|---|---:|---:|---:|---:|
| KACTAS 2001 | 0–25 | 2382 | 406.7 | 41.13 | 5.01 |
| KACTAS 2001 | 25–50 | 1549 | 3387.7 | 26.74 | 41.71 |
| KACTAS 2001 | 50–75 | 901 | 3164.6 | 15.56 | 38.96 |
| KACTAS 2001 | >75 | 960 | 1164.0 | 16.57 | 14.33 |
| KAOS 2003 | 0–25 | 3082 | 278.5 | 42.85 | 9.57 |
| KAOS 2003 | 25–50 | 1275 | 319.5 | 17.73 | 10.98 |
| KAOS 2003 | 50–75 | 1417 | 581.8 | 19.70 | 20.00 |
| KAOS 2003 | >75 | 1418 | 1729.2 | 19.72 | 59.44 |

Upper 50 m: count/biomass shares 67.87%/46.71% in 2001 and 60.58%/20.56% in 2003. Upper 25 m: 41.13%/5.01% and 42.85%/9.57%. These show why frequency of encountered swarms and depth-distributed biomass differ. The paper's narrative percentages for the 25–50 m biomass share in KACTAS and >75 m share in KAOS do not agree with direct Table 2 arithmetic; use table-based shares only, flag unresolved discrepancy; no raw source audit. Depth bands are descriptive, not a validated penguin dive-capability threshold.

Other direct prior art: Bestley et al. (2018), https://doi.org/10.1111/ecog.03080, modeled 2006 East Antarctic swarm density and depth from ocean conditions, ice history, solar illumination and bathymetry. Watanabe et al. (2014), https://doi.org/10.1098/rspb.2013.2376, already examined scale-dependent krill capture rate and dive duration. A new contribution must extend these studies with a common-support, out-of-region analogue test of the configuration of prey, not rediscover their reported relationships.

## Priority next analysis — a *new endpoint*, not another rescue of the KRILLBASE density result
Use source-observed acoustic individual krill swarms, survey effort, georeferenced depth and internal density. First establish whether the matched survey supplies both (a) all sampled integration intervals, including true zero, and (b) the detected swarm roster. On the same original EDSU/transect segments and effort, distinguish total areal mass, number of swarms per km, distribution of depth, and mass-weighted effective swarm number N_eff=(sum w)^2/sum w^2 when individual mass w is documented. N_eff is an effective count of detected weighted components, not true population size or patch area. If only positive swarms are available, limit to conditional internal density/depth and do not infer encounter rate or total mass. No mass conversion from volumetric density without measured volume; do not substitute predicted swarm fields. Separate count, mean mass and concentration; hold total mass fixed only where comparable observation effort, sampled volume, depth coverage and mass are available. Use the previously frozen climate thresholds and same-month distance-matching logic. Depth-dependent accessibility requires an independently specified predator capability/effort dataset, not a post hoc depth threshold or realized depth as if exogenous. No future biomass or penguin-demography extrapolation. Fix new endpoint/support/statistical protocol before reading effects.

## Actual source access
- BROKE-West area-integration files DOI 10.4225/15/57590ca3cfdd5; official download https://data.aad.gov.au/eds/1547/download. Browser run 47759646611 completed; rendered provider page explicitly requires email and then issues a one-time URL or S3 credentials. No form submitted. Need source archive, not a request to change analysis settings.
- Same voyage T7–11 observed swarms DOI 10.4225/15/5a98a0fd53ded; https://data.aad.gov.au/metadata/records/AAS_4050_SWARM, download https://data.aad.gov.au/eds/4608/download. Published field list provides depth, date/time, lat/lon, transect, internal wet mass density g/m3. No individual biomass/volume or complete effort roster documented in this small CSV. Can complement 2-km integration file only after source coordinate/time/transect join and consistency checks. Not independent of the 2006 integration data.
- KACTAS/KAOS source DOI 10.26179/39x3-9267, Cox et al. (2023) https://doi.org/10.1038/s41597-023-02187-y: acoustic swarm geometry and mass. https://data.aad.gov.au/eds/5603/download returned same provider HTML. Riaz et al. paired penguin data stated available from authors; no raw joint file acquired. Surveys from two seasons in one region, not circumpolar evidence. 
- Continue on mina prey-transfer lane; no merge into boids or frozen GCB without new evidence. Scope gate is not met simply by many detected swarms. 
