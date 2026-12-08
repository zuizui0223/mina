# Full-coast SIC-only extension and AADC data gate — 2026-12-08

Executed local analysis on archived hash-verified CMIP6 fields and parent joint matching outputs; no new joint search. 1,346 eligible coastal tiles, 27 models, 16 institutions; 436,104 tile-model-scenario-period-scale records. Existing 306-tile SIC results reused (99,144 rows); joint and gap comparison maximum absolute errors 1.11e-16 and 2.22e-16 respectively. All 1,040 newly calculated tiles reproduce original marine support counts exactly. Full field file SHA256 ca823ea86cab97fd478c9ec95dc502cefbec9ece2abef563dbe535ddd0d5e337. Full code and result tables delivered in conversation bundle predator_east_20261208.zip; not committed as raw inputs here.

Same DJF reference, 2–100 km historical query and 2–1000 km future target, common marine mask, fixed matching tolerances as parent. Loss means proportion of historical local centre-month vectors without analogue, not proportion of habitat, birds or colonies lost. Gap is joint loss minus SIC-only loss, necessarily nonnegative on common support.

## Late-century results, standard scale, equal tile and model weighting
| Group | tiles | SSP245 SIC % | SSP245 joint % | SSP585 SIC % | SSP585 joint % | SSP585 gap pp |
|---|---:|---:|---:|---:|---:|---:|
| All coast |1346|1.86|42.79|7.74|64.59|56.85|
| East Antarctica 30–150 E |339|3.22|56.63|12.82|81.47|68.65|
| Original Pygoscelis labels |108|0.31|33.31|2.72|53.94|51.22|
| BAS snow petrel 1995–2020 |32|2.52|53.59|9.98|77.56|67.59|
| IASB non-emperor all-history |288|0.67|35.93|3.82|57.74|53.92|
| Union of source rosters and Pygoscelis labels |330|0.78|37.18|4.19|59.11|54.92|

At scale 0.5/1/2, late SSP585 all-coast gap 68.49/56.85/42.15 pp; East 71.43/68.65/60.59 pp. Geographic benchmark not an availability or occupancy model.

## Equal mixed-block comparison
For each model, compare tile-equal means on recorded and other tiles within shared original 250-km blocks, then equal block means. Other means unlabelled in the selected data, not confirmed absence. SSP585 late, gap difference recorded minus other:
| Group | mixed blocks | recorded/other tiles | delta pp | positive models |
|---|---:|---:|---:|---:|
| Original Pygoscelis |13|108/760|-0.457|10/27|
| BAS snow modern |11|32/304|+0.303|16/27|
| IASB all-history |34|285/907|-0.225|15/27|
| Union |34|327/865|-0.209|15/27|

No general recorded-specific excess. These are descriptive summaries, not independent GCM tests or effort-conditioned nulls. A broad coast-wide metric discrepancy is evident, but biology needs sampling-aware comparisons or independently documented constraints. Do not promote a sea-ice association effect; the earlier petrel directional anchor was unsupported.

## AADC source gate: exact missing input
Public source DOI 10.26179/5n29-r073, dataset EDS 5959, UUID b766a3e4-ae94-40c0-b340-9e544d8f5dc3, status Approved/public, 40 objects, 62,493,374 bytes. Official metadata API and object inventory acquired in successful run 48052016165, artifact 16163229450 (SHA256 e84ba433ca4b8ac86b92fff74eb89608fea40e91df6d5ff5a202e38cb5e860be); dataset_5959.json SHA a7cc59455ed16453564d087107ebef5dc195e281457929351ee1f8083fbb50b7, objects_5959.json SHA c9f6f34ccffe66507beaa2af8eeccf29064af22608be362cabbe5f7011c6ba58.
Required source paths under 2_Site and search effort and occupancy data/: geog_sites_all.xlsx (533501 bytes), occupancy_certainty.xlsx (21242), occupancy_penguin.xlsx (817591), occupancy_seabird.xls (5259776); also README, LICENSE, source geographic site shapefile where needed. The official download application explicitly requests email address and sends download URL; no personal information submitted, no access credentials sought, no raw occupancy data acquired. User can download the full archive from https://data.aad.gov.au/eds/5959/download and provide it. Until source schema/geometry/detectability are audited, no eight-species contemporary occupancy analysis or effort-conditioned null can be reported. Earlier BAS and IASB outcomes remain exploratory and separate.

Parent v0.7 and main unchanged; no submission or automatic merge.
