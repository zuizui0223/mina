# Independent tracked marine-use comparison and petrel breeding-status audit — executed 2026-12-08
Exact archived BAS Signy GPS artifact 15584601503 SHA256 955a2406200b4b427696ca2f2e4ff1f29cfe389ab307c63f85698d66286496aa; RAATD artifact 15584467423 SHA256 606bde0c5b7704865cc42e0ba89c4393ae3306ca73fbd246bf84962e3e495365. 196 source-gated histories, 190 retained (74 BAS/116 RAATD), 24953 matched hourly fixes. All 27 GCMs/16 institutions, 33711 common marine centres, 178524 deployment-model-scenario-scale-cap-cutoff rows. No raw tracks committed. Existing source analyzed earlier for different endpoints; no independent GCM replication.
## Primary late SSP585, 1000km, 25km, scale1
| group | retained | seasons | SIC used/avail % | joint used/avail % | gap delta pp | positive models |
|---|---:|---:|---:|---:|---:|---:|
| Signy ADPE creche |7|1|0/0|51.30/49.55|+1.76|10/27|
| Signy ADPE guard |12|2|0/0|48.59/46.79|+1.80|10/27|
| Signy ADPE incubation |5|1|0/0|49.08/46.84|+2.24|8/27|
| Signy CHPE creche |3|1|0/0|50.62/50.94|-0.32|9/27|
| Signy CHPE guard |17|3|0/0|54.19/51.67|+2.52|11/27|
| Signy CHPE incubation |23|3|0/0.001|54.06/50.59|+3.47|14/27|
| Signy GEPE guard |3|1|0/0|44.44/46.45|-2.01|5/27|
| Signy GEPE incubation |4|1|0/0|44.91/46.45|-1.54|5/27|
| Hukuro ADPE unknown |12|1|20.17/34.12|71.63/78.50|+7.07|14/27|
| Pointe Geologie ADPE unknown |104|3|4.98/7.26|76.50/78.21|+0.57|14/27|
7/10 panels model-mean positive; none >14/27 positive GCMs. Many structural ties at Signy. 15km sensitivity Hukuro attrition 12→4; 300km re-gated sensitivity reverses some directions. General excess of gap at used vs available locations unsupported. Signy joint loss at used positions 44–54% despite nearly zero SIC loss. GPS-away and SSM are not identified foraging behavior. PR221 dive-source audit: Crozier 2022/23 only 10/27 excursions >=half F minutes locatable; Signy A43 18 eligible 3km patches. No new dive-based estimate; coarse spatial support requires separate gate.
## Petrel same-source metadata correction
Original CSV lacks stage but public FEtarrouxST2.docx (SHA256 97325606ee26dad1f304ea9c1aeec12f56ee8c71033ad888756719c3211a6f29, NPDC DOI 10.21334/npolar.2020.8a2f44d4) has stage, nest fate at departure, completion and dates. 133/133 exact unique track matches. 87 alive complete, 28 alive incomplete, 18 failed. Original all-data replay max abs difference 1.11e-16. Alive-complete restriction: 78 birds/79 bird-seasons, 15438 retained points, 3 seasons; 17041/20818 DJF state2/3 points within1000km. 
| group | SIC used/avail % | joint used/avail % | gap delta pp | positive models |
|---|---:|---:|---:|---:|
| All |24.01/28.92|86.90/87.44|+4.37|23/27|
| Alive all |20.82/26.85|86.47/87.30|+5.21|23/27|
| Alive complete |21.22/26.53|86.70/87.28|+4.74|23/27|
| Alive complete incubation |20.75/28.97|83.96/86.64|+5.54|19/27|
| Alive complete brooding |21.71/22.44|88.23/87.53|+1.42|17/27|
| Failed |36.77/37.72|88.79/87.83|+1.90|14/27|
Alive complete institution-equal +5.22pp, 0.5/1/2 tolerance +5.99/+4.74/+2.65pp, 15km +4.64pp; season means +8.87/+5.61/-0.27pp. Joint used minus avail -0.57pp, SIC -5.31pp. No unanimous season result, no stage effect causal or fitness claim. Alive at departure not throughout trip. Correct earlier statement of missing stage at dataset level. Final QA statement failed after numeric output due variable shadowing; corrected script and QA readback, no rerun. 
## Decision
Multivariate discrepancy at used locations extends beyond petrel. Additional excess relative to available waters not general across sites; restricted petrel result persists, single colony same-source sensitivity. Do not promote trait mechanism or greater absolute joint exposure, biological risk or future response. AADC 5959 remains pending authorized download. Preserve negative outcomes; parent manuscript and main unchanged.
Local complete reproducible bundle predator_tracking_replication_20261208.zip, SHA256 c12ce7dffccd65302c79a675493bf5a2cb975ac9e70248dacecc450e8bd3bd73, 21 members, ZIP integrity checked; scripts, all aggregate results, anonymous support and QA delivered in conversation, not committed raw.