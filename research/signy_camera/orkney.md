# Video evidence at 40 to <50 m
Exploratory reanalysis of [Oosthuizen et al. 2025](https://doi.org/10.1016/j.jembe.2025.152115), [fixed source](https://github.com/ChrisOosthuizen/PenguinWiggles/tree/54d33724231ad45ab8a0eed0ed41f274935690f3). Independent of the 770 Signy dives and Palmer acoustic data. No login needed for inputs. No video files interpreted anew.

From the root of that source revision run Rscript with the absolute path of orkney.R. The workflow noaa-camera.yml also runs noaa.py independently and uploads summary tables. The published result_df_quant cohort defines eligible dives. We linked 1 Hz zero-offset corrected depth and video PCE_1hz by id and inclusive dive interval, excluding surface X. All 2458 individual totals agree with video_pce_IN (17513 events, 37 birds). In low visibility directed head strikes can be scored as captures. Ingestion is unconfirmed. No estimate of prey preference, selectivity, or climate response.

|Depth (m, upper exclusive)|Seconds|Events|Dives with events / entering|Birds with events / entering|
|---|---:|---:|---:|---:|
|30–40|13551|1443|262/827|33/35|
|40–50|14363|2613|370/732|34/34|
|50–60|10993|2242|297/560|33/34|

Dives and birds can contribute to multiple bands. The 40–50 m band was selected previously. Monroe (2022) contributed 1019 events and Powell (2023) 1594. One bird contributed 598. Excluding seconds with any dark frames leaves 2612 events. Restricting to 41–<49 m leaves 2057. These are descriptions of annotated periods only.

Independent coverage check from Hinke et al. (2021), https://doi.org/10.25921/jzzg-wk59. Five observers per bird share a depth trace. The two Cape Shirreff video series never reached 40 m even after median offset adjustment (30.4 and 34.0 m). This provides no test of feeding in that band.
