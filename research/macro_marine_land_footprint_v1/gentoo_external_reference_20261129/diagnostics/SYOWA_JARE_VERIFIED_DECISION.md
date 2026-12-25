# Syowa JARE source-table extension — verified decision
2026-11-29. Original PDF acquisition and render workflow 46271619671, commit 2c600cd05f3d5725205c99648faf225c1daf3311; artifact 15314128351 SHA256 cadc19ccd14686662a40f2db4f21dfbefb5b83985a70007558d7041e412d942f independently checked; ZIP CRC passed. All five original PDFs successfully read. Original text and rendered images preserved. Visual comparison of JARE56 PDF page 295 (printed 282), JARE58 page 289 (278, including JARE57 comparison column), JARE59 pages 285–286 (274–275), JARE61 page 301 (291), JARE64 page 107 (105) confirms reported counts, SDs and site names. Original images resolve the indexed OCR name variants to ルンパ, matching official coordinates. 
## Source and limitations
Records https://nipr.repo.nii.ac.jp/records/13582 (2015), https://nipr.repo.nii.ac.jp/records/15109 (2016 comparison, 2017 original), https://nipr.repo.nii.ac.jp/records/15582 (2018), https://nipr.repo.nii.ac.jp/records/16539 (2020), https://nipr.repo.nii.ac.jp/records/2000693 (2023). PDF hashes in receipt.json. Use table captions identifying total nest-count survey near 1 December, not adult census in November. JARE59 narrative calls December survey incubating penguin counts while table says total nests; JARE61 column heading says mean individuals but table caption and narrative specify nest survey. Exclude 2018 in sensitivity; do not substitute adult counts. JARE57 count method/date not recoverable from comparison column; exclude 2016 in sensitivity. JARE58 uses drone photos for Mizukuguri and Hukuro Ura, excluded in method sensitivity. Remaining ground/photo methods are nominally comparable, not guaranteed to have identical observation scope. Report averages as decimal reported counts, not exact integers. A/B/C are distinct labeled rookeries, not independent marine exposure units. Official site coordinates proxy for component rookeries. No 2019, 2021, 2022, 2024, 2025 tables yet admitted. No interpolation; zero only when reported. 
## Visually verified count means
| Rookery | Tile | 2015 | 2016 | 2017 | 2018 | 2020 | 2023 |
|---|---:|---:|---:|---:|---:|---:|---:|
|まめ島|120896|199.2|154.7|156.7|199.8|249.7|297.4|
|オングルカルベンA|120196|61.9|61.7|95.7|100.6|92.6|176.8|
|オングルカルベンB|120196|0|49.3|71.2|78.8|75.3|64.9|
|ルンパA|121595|110.2|77.1|122.8|98.5|144.8|96.4|
|ルンパB|121595|34.2|30.7|59|52.7|64.2|48.7|
|ルンパC|121595|963|658|1075|1121|1338|1823|
|水くぐり浦|122295|498|350|751|763|643|1188|
|袋浦|122295|190.1|144|207|212.2|240.3|325.2|
|オングルカルベンC|120196|0|NA|NA|1|60.9|72.6|
|オングルカルベンE|120196|NA|NA|NA|0|NA|NA|
|弁天島|120195 (outside)|NA|NA|NA|1|154.6|NA|

55 observed rookery-seasons; 9 eligible rookeries (52 observations) under frozen >=3 seasons and >=4 year span. Benten and Ongul E fail support. All 9 slopes positive (Theil–Sen on log1p counts), 8/9 when excluding 2016 or excluding 2016 and 2017 drone observations, 9/9 when excluding 2018 as well. Fixed eight complete rookeries totals 2056.6,1525.5,2538.4,2626.6,2847.9,4020.4. Endpoint +95.5%; annual log1p Theil–Sen +0.083761; no_2016 +0.079064; no_2018 +0.094478; no_2016/drone +0.082636; no_2016/drone/2018 +0.083761. This is a fixed observed subset, not whole Syowa population.
## Future exposure (same physical estimand)
Locally verified original future archive 15249889624 SHA256 bac958ee1c96168e730a1f5c23c13614da6d3da322d04ee29ee504d857466e94, ZIP CRC; 1401 tiles x12 panels; held-block Q95 threshold 0.4148342151263905. Four eligible tiles in block 5:7, no climate extrapolation to outside frame. 48 tile-panel rows, zero SIC clipping.
|Tile|Mean eligible rookery slope|ACCESS late SSP585|BCC late SSP585|CESM2 late SSP585|
|---|---:|---:|---:|---:|
|120196|.281768|.349841|.083744|1.200571|
|120896|.079225|.350719|.094106|1.207364|
|121595|.061251|.382316|.107658|1.290297|
|122295|.087686|.373519|.211431|.930250|
Late SSP585 0/4,0/4,4/4 flagged respectively. Number of 12 scenarios flagged by tile: 1,2,2,2. This is regional model disagreement, not evidence of climate safety, vulnerability, or a relation to past slopes. 
Combined previous selected roster 14 tiles/6 blocks plus four Syowa tiles/one distinct block = 18 tiles/7 blocks (conditional on source and coordinate proxy). Within-source pair-comparable blocks now three, below >=5 gate; neighboring tiles may share physical fields. Do not pool unlike measurement methods, count rookeries as climate replicates, or fit a general demographic coefficient. Main unchanged. No new trend-association claim. 
Replay: take above count table, restrict to eligible units, calculate scipy.stats.theilslopes(np.log1p(counts), years).slope, average by tile. For exposure use exact replay in INDEPENDENT_ADELIE_DECISION.md with roster [120196,120896,121595,122295]. All 2016 counts are comparison-column values, not an independent 2017 observation.
