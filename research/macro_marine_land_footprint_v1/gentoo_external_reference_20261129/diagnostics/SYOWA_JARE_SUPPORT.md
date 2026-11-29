# Syowa JARE original-report support audit
2026-11-29. No new historical trend or ecological association fitted. The annual winter expedition reports provide a new acquisition route distinct from the previously inaccessible legacy NIPR text site. JARE-64 report https://nipr.repo.nii.ac.jp/records/2000693 (2023–24, published 2025-05-07), printed pp.104–105, table III.3.2.4.1-2: December 2023 mean occupied-nest counts, site names and observer SD. Original PDF text visible in web index; visual verification failed with HTTP429, so values not yet admitted as verified analysis input. Report states five visited locations due to ice/safety constraints. Missing locations must not be interpreted as absence. JARE-59 https://nipr.repo.nii.ac.jp/records/15582 and JARE-61 https://nipr.repo.nii.ac.jp/records/16539 original report records located; tables not yet verified. The ADS JARE66 record https://ads.nipr.ac.jp/data/meta/A20260323-004 covers 2025 only, data acquisition still open.

Coordinate-only support from NIPR AMB1001 official ten-site list https://www.nipr.ac.jp/antarctic/science-plan10/kihon-biology01.html; projected EPSG:3031, fixed 10km raster, column floor((x+3500000)/10000), row floor((3500000-y)/10000), tile=row*700+col. Verified future artifact 15249889624 SHA256 bac958ee1c96168e730a1f5c23c13614da6d3da322d04ee29ee504d857466e94; 16812 records, 1401 tiles x 12 panels. No nearest-tile replacement.
|Site|Latitude|Longitude|Tile|Block|
|---|---:|---:|---:|---|
|まめ島|-69.0252|39.47823|120896|5:7|
|オングルカルベン|-69.0171|39.42498|120196|5:7|
|弁天島|-69.0404|39.24244|120195|outside|
|ルンパ|-69.1447|39.39478|121595|5:7|
|シガーレン|-69.1691|39.43687|121595|5:7|
|水くぐり浦|-69.1977|39.61371|122295|5:7|
|袋浦|-69.2127|39.62942|122295|5:7|
|イットレホブデホルメン|-69.2099|39.44497|121595|5:7|
|鳥の巣湾|-69.4932|39.56156|123693|5:6|
|ネッケルホルマネ|-69.3828|39.4668|122993|5:6|
9 locations, 6 tiles, 2 blocks. These are eligible coordinates only, not eligible trend units. Subcolony rosters must be harmonized and actual annual nest-count values visually verified, count method and split-year season reconciled before slope calculations. Require >=3 observed seasons spanning >=4 years as in TREND_EXPOSURE_PROTOCOL. No changed window, no imputed missing years, no relaxed spatial match. The 2023 report contains only five nominal sites, so do not assume all ten monitored each year. At most two potential blocks, not two confirmed independent demographic replicates.

Other audited sources: SOE_seabird_candidate_sp_AP AADC annual population counts metadata ends 2003 and marked obsolete; Windmill Islands Southwell et al. 2021 DOI 10.1007/s00442-021-04958-z confirms long-term population study, annual raw recent nests not recovered; reproductive success DOI 10.26179/wzem-0b04 concerns sampled nests rather than whole-colony abundance. Mac Robertson Land DOI 10.26179/s2qa-s344 regional abundance endpoints 2009/10 and 2019/20, not repeated 2015–2025 region-wide series (annual Béchervaise nest counts may be useful if actually obtained). CCAMLR CEMP public repo tree includes geographic site files, no annual A3 raw count series found. No new positive biological result or main merge. Prior independent matched roster remains 14 tiles in 6 blocks.
