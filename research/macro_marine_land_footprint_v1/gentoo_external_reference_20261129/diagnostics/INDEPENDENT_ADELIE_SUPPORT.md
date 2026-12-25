# Independent Adélie census extension — support gate
2026-11-29. Extension of TREND_EXPOSURE_PROTOCOL, not a new population forecast.
Original Ross aerial source artifact 14831674059, SHA256 56dc00d1824415d270f9fec2865ae966d6bf76b8acbc65c53363371006109ebc; original XLSX SHA256 23a95d9e693dd095e085534f2c215b79880a72fe9cfb5a59337501192dae03e6. https://datastore.landcareresearch.co.nz/dataset/adelie-penguin-census-data/resource/5fd490e5-92c4-4f2c-a82e-c66db2320eb1 . BAS Signy artifact 14833956473 SHA256 44b8211a04e49646b3ec0214233bc9da147c97b031d13c174d8c93b4df919a74; inner ZIP SHA256 9d21c2c5cee3901ec465b1e3661f68299ad25bc9fa2eae4ead149e4eac23a80f, DOI 10.5285/daf2c4fd-c1e3-4e65-851f-d11f02c5b69d. Both original artifact ZIP CRC and SHA256 independently verified. Physical frame artifact 15249889624 SHA256 bac958ee1c96168e730a1f5c23c13614da6d3da322d04ee29ee504d857466e94 (CRC and digest verified); previous trend artifact 15312324846 SHA256 fcb206c95abb4f0b24628603ff3ecb9bc3a763778b1d495a2a8e992dd135b1f5 verified.
Use 2015–2025 nominal annual labels, at least 3 observed nonnegative annual pair counts and span >=4 years, no missing-year zero. Ross 18 eligible units, 91 site-years; Signy exactly five North Point subcolonies combined only in complete years, 2015–2019 five years, one index. Signy source has malformed free-text comment commas/quotes in earlier records; parsed leading columns with CSV reader, confirmed exact five unique names and all five integer counts for each included year. 2020 NA excluded. Ross year convention not independently crosswalked to MAPPPD seasons and aerial vs ground methods differ; no pooled demographic coefficient.
Ross coordinate crosswalk from Antarctica New Zealand 2023/24–2026/27 IEE Table 4 pp.33–34 (https://documents.ats.aq/EIES/EIA/02526en2023-2027%20Antarctica%20New%20Zealand%20IEE-FINAL.pdf). DMS rounded to nearest minute; check nominal grid and all +/-0.5 arcminute latitude/longitude perturbations (9 positions), no nearest-neighbor fill. Signy use original GPS for all five and centroid; all land in same tile. EPSG:3031 fixed 10 km grid. Outcome-free mapping:
|Ross unit|Latitude degrees/minutes S|Longitude degrees/minutes E|Nominal tile|Status|
|---|---|---|---:|---|
|Cape Royds|77 32|166 18|337782|outside|
|Cape Bird South|77 16|166 20|339182|ambiguous|
|Cape Bird Middle|77 14|166 25|339882|outside|
|Cape Bird North|77 13|166 28|339882|outside|
|Cape Crozier West|77 27|169 23|339175|outside|
|Cape Crozier East|77 29|169 33|339174|outside|
|Inexpressible Island|74 53|163 45|355996|matched|
|Terra Nova Bay|74 45|164 00|357395|matched|
|Wood Bay|74 19|165 04|360894|matched|
|Coulman Island South|73 31|169 54|369281|matched|
|Coulman Island Middle|73 26|169 54|369981|matched|
|Cape Jones|73 17|169 10|370684|matched|
|Mandible Cirque|73 06|169 23|372084|matched|
|Cape Wheatstone|72 37|170 14|376282|matched|
|Cape Cotter|72 24|170 18|377682|ambiguous|
|Cape Hallett|72 19|170 12|378382|matched|
|Cape Adare|71 18|170 09|386085|ambiguous|
|Duke of York|71 37|170 02|383984|matched|
Matched Ross 10 tiles, 31 observed site-years, 2 blocks (1:-7, 1:-8); Signy 1 tile 85517, -10:9, 5 complete years. Add to existing MAPPPD ADPE two distinct tiles 133786 and 161103, blocks -11:6 and -10:4, keeping sources separate. Total 13 tiles in 5 blocks, only two blocks with within-source pairs. Does not satisfy >=5 informative-block gate. No independence assumption for overlapping colonies or studies, no relocation or radius relaxation.
Follow-up descriptive-only: apply exact fixed all-coast held-block Q95 historical threshold and physical distance change to these 11 newly matched tiles for all 12 panels; compute Theil–Sen slopes within original source units; retain exact roster, exposure and slopes, summarize positive/negative slope counts and exposure by source. No within-region fitted model, no p-values, no pooled source or biological association claim. Independent support gate remains failed. No merge to main.
