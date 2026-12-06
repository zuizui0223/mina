# Outcome-blind EN4 support audit — 2026-12-06

This is a separate observational-support diagnostic for the emperor environment
feasibility audit. No penguin abundance, counts, or model outcome files are opened.

## Frozen inputs and summaries

- Colony `lat`/`lon`, `site_id`, `site_name`, and `ice_reg` from the 50-row
  `davidiles/EMPE_Global` `colony_attributes.csv` at commit
  `13f71112da43c1fd082273677757b41c550457ed`. Do not use image-average coordinates.
- EN4.2.2 g10 monthly objective analysis, Icechunk snapshot
  `H814RNXYPFAQAESQAH00`, bucket `en4.2.2`, prefix
  `en4.2.2_analysis_g10_monthly`, endpoint
  `https://noc-msm-o.s3-ext.jc.rl.ac.uk`. Use the uppermost layer, verified to be
  at most 10 m, for January 2008 through December 2018 (132 months).
- Read potential temperature, practical salinity, and their two observation
  weights. Convert kelvin to Celsius. Existing validity bounds are temperature
  -5 to 30 C and salinity greater than 0 and at most 45. Observation support is
  both variable weights at least 0.1; this is the existing repository threshold.
  No alternative thresholds are searched.
- Report native EN4 centres within 50, 100, and 200 km by exact WGS84 distance.
  The spatial denominator for each radius is the fixed union of centres with
  valid T and S in at least one of the 132 months. Nominal 1-degree cell areas
  weight the summaries, without interpolating or choosing alternative wet cells.
  Report all geometric centres and the union-water count separately.
- For each month report the valid-T/S area fraction, each variable's
  observation-supported fraction, and joint observation-supported fraction.
  Count months reaching 80% of this fixed EN4 union-water area, and calendar years
  reaching it in every one of their 12 months. Also report the longest consecutive
  run of supported months. These are support summaries, not a biological panel
  gate or evidence of independence between regions.
- As a distinct point-representation check, record the nearest native EN4 centre
  to each colony, its WGS84 distance, and whether it is within 80 km. Do not move
  to a more distant wet centre. Summarize its monthly validity and observation
  support. This is colony-to-EN4 correspondence, not the previous OSI-to-EN4 map.

## Limits

Observation weights measure the contribution of observation increments in an
objective analysis. They are not counts or fractions of local in situ
observations, and a positive weight does not establish observations inside the
colony's domain. Conversely, low weight is not proof that no observations exist.
The 1-degree centre/nominal-area diagnostic cannot establish 80% coverage of the
actual coastal ocean or replace the independent OSI/GLORYS common-support audit.
No raw environmental values are written to the repository; only masks, geometry,
aggregate support counts, source metadata and checksums are retained. Reusable
raw-field caches are outside the repository.
