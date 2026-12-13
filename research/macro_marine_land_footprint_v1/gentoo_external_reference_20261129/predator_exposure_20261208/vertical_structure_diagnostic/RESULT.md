# Vertical structure diagnostic — executed 13 December 2026

Frozen post-result diagnostic: design 5b381f74ac072fa1c15a58d711be47b8c1a490a7 (enumeration clarified at e656b87ffff12fe36e43d9bbfdc9e6e67ada065c). Reuse original 13 depth models, regional 38 tiles and BISC/GOPT anchors, 100 km, same historical near-30-m references and equal-opportunity adjacent-layer candidate masks. Both scenarios and four tolerance settings, seven algebraic fields. No new dynamics run or animal-data analysis. Hold future reference-layer field fixed, replace only adjacent offsets with historical offsets, then cross-classify the same reference queries. No physical attribution from hybrids.

## Primary equal-model results: annual SD1, 100 km
All D and signed contributions are percentage points of ALL historical queries on the original support; D = lower-only minus upper-only recovery. The conditional overlap is the ratio of aggregate masses, not the ratio of D values.

| Domain | Scenario | D future offsets | D historical offsets | Actual lower-only retained as lower-only (%) | T offset term | S offset term | T offset-change term | S offset-change term |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Regional 38 tiles | SSP245 |18.1752|16.3458|89.08|14.5660|3.6092|2.0932|-0.2638|
| Regional 38 tiles | SSP585 |11.1066|8.4429|60.73|9.4049|1.7017|2.8982|-0.2345|
| BISC | SSP245 |16.9071|14.9038|87.20|13.5016|3.4054|1.9231|0.0801|
| BISC | SSP585 |8.6538|5.9295|66.67|7.0513|1.6026|1.7228|1.0016|
| GOPT | SSP245 |13.9194|15.1753|91.35|11.8786|2.0408|-1.2297|-0.0262|
| GOPT | SSP585 |13.8148|11.0937|59.47|6.7766|7.0382|-0.0785|2.7996|

Under SSP585, D remains positive on average when only historical offsets are used, at all four tolerances in each domain, and with institution-equal weighting, MRI omission and exact equal-offset six-model restriction at SD1. Historical-offset model signs (+/0/-): regional 9/3/1, BISC 6/6/1, GOPT 8/5/0. The exact equal-offset subset has historical D 15.6097/13.5417/9.1837 pp (regional/BISC/GOPT), exceeding actual D 12.4157/12.6736/3.5147. Thus changes in offsets do not necessarily amplify D. Omitting MRI at GOPT changes actual D to 7.7664 and historical D to 8.6168 pp; the full T/S terms 6.7766/7.0382 become 7.5964/0.1701 pp. T/S dominance is NOT general; thresholds and regional model contributions matter.

The fraction of actual SSP585 lower-only references that still have any lower match with historical offsets is 61.02% regionally (60.73% lower-only plus 0.29% both), 66.67% BISC and 59.47% GOPT. These overlap fractions quantify identical references, not proportion of a causal effect explained. The offset-change terms sum exactly to actual-minus-historical D, including cases newly gained, lost or reversed.

## Selected actual lower match
For each actual lower-only reference choose the nearest lower-layer candidate by standardized Chebyshev distance (deterministic native-cell tie order). At its same horizontal reference-layer cell, all primary high-emissions mismatches belong to warm-only, fresh-only, or warm-and-fresh categories (other signs zero). Among lower-only mass, warm-only/fresh-only/warm-and-fresh percentages: regional 60.53/16.42/23.05; BISC 57.41/31.48/11.11; GOPT 48.86/39.77/11.36. Signed mean reference-layer T/S residuals and actual lower offsets, conditional on these selected candidates: regional +1.0103 C/-0.2167, offsets -0.5801 C/+0.1301; BISC +0.7568/-0.2134, offsets -0.3710/+0.1247; GOPT +0.9488/-0.2465, offsets -0.8263/+0.0962. These are not area-wide water-column gradient estimates or proof that every possible matching candidate behaves identically. Matching-candidate selection conditions the diagnostics. Consistent in sign with the existing surface split signature, but the near-30-m references are not the exact same query set as circumpolar surface references.

## QA and reproduction
20 pinned input archives, 4,160 tile/domain/scenario/tolerance rows, 312 model summaries, 96 weighting summaries. 382,144 explicit Boolean checks and 3,588 archived endpoint comparisons passed (max error 2.220446049250313e-16). All field partitions and factorial identities passed. Executed scorer blob d5a38c51a86a05df5bf71b459453fd91d153b71e; aggregate blob 789143b3545b132f252e1d035f7a4be7ac9a2526. Use original archives from Fig4/Fig5 and two prior replay companions listed in scorer. Run python score_vertical_structure.py /path/to/archives MODEL (each of the original 13), copy v0.10 TableS6_CMIP6_model_roster.csv alongside aggregate script, then python aggregate_vertical_structure.py. Derived tables and QA are supplied separately in conversation. No raw telemetry or global arrays redistributed. This is a post-result same-source explanation, not independent climate-model replication. No mixing, circulation, meltwater, parcel displacement, physiological accessibility or biological response mechanism is identified. Keep v0.14 intact; new candidate only if the original primary claim remains unchanged.
