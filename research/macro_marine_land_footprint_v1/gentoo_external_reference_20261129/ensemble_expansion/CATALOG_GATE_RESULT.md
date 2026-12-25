# Expanded CMIP6 catalog gate completed — 2026-12-01
Frozen protocol 447917db5cd600c9bc0dc10de5fd0962be0fd281. GCB v0.1 and DDI v0.9 preserved.

The original QC catalog (82,128,517 bytes, SHA256 e319cd2bf1daf9b5aa531f92c022d5322ee6bce0b566ac81dfae31dbae203fd9) was actually downloaded. Initial run 46581518805 failed before climate values because the selected store set for a source/member had conflicting institution IDs. The pre-outcome repair 1a10284ffb4f303e444516dbc1b123384587d478 explicitly requires same-institution nine-store coverage for additional models and logs alternative native/mixed institution candidates; retains all three exact old model/member versions. MPI-ESM1-2-HR is held because its complete native member spans institutions, not because of a projected climate outcome. INM-CM4-8 and INM-CM5-0 have some complete same-member non-native grid support but do not meet the primary gn condition. No source outputs used in selection.

[Run 46581627170](https://github.com/zuizui0223/mina/actions/runs/46581627170) success; artifact 15454259117 (82,565 bytes, SHA256 eae51a0c9d9307654e95ba0feee5756095143970100715c6f15293a26f6bfc47). Contains complete catalog roster, selected stores, exact metadata receipts and hashes. Original metadata gate archive independently hash-verified, all original 27 metadata hashes and versioned paths match. 28 selected source IDs from 17 providing institutions; 252/252 metadata checks passed. These are availability-selected candidates, not independent models or verified projections.

| Source ID | Prespecified member |
|---|---|
| ACCESS-CM2 | r1i1p1f1 |
| BCC-CSM2-MR | r1i1p1f1 |
| CESM2 | r4i1p1f1 |
| CESM2-WACCM | r1i1p1f1 |
| CIESM | r1i1p1f1 |
| CMCC-CM2-SR5 | r1i1p1f1 |
| CNRM-CM6-1 | r1i1p1f2 |
| CNRM-CM6-1-HR | r1i1p1f2 |
| CNRM-ESM2-1 | r1i1p1f2 |
| CanESM5 | r1i1p1f1 |
| CanESM5-CanOE | r1i1p2f1 |
| EC-Earth3 | r1i1p1f1 |
| EC-Earth3-Veg | r1i1p1f1 |
| EC-Earth3-Veg-LR | r1i1p1f1 |
| FGOALS-f3-L | r1i1p1f1 |
| FGOALS-g3 | r1i1p1f1 |
| GFDL-CM4 | r1i1p1f1 |
| GFDL-ESM4 | r1i1p1f1 |
| HadGEM3-GC31-LL | r1i1p1f3 |
| IPSL-CM6A-LR | r1i1p1f1 |
| MIROC-ES2L | r1i1p1f2 |
| MIROC6 | r1i1p1f1 |
| MPI-ESM1-2-LR | r1i1p1f1 |
| MRI-ESM2-0 | r1i1p1f1 |
| NESM3 | r1i1p1f1 |
| NorESM2-LM | r1i1p1f1 |
| NorESM2-MM | r1i1p1f1 |
| UKESM1-0-LL | r1i1p1f2 |

Multiple candidate native members include CanESM5 and MIROC6 (50 each), MPI-ESM1-2-LR (10), MIROC-ES2L (7), CNRM-CM6-1 and IPSL-CM6A-LR (6 each), UKESM1-0-LL (5); these are catalog counts, not executed multi-member runs.

Stage B script 0ee3f71aff3497c2006889aec7bcb966ff58326d; workflow 362710f4116e912c7537d7f62612b15948199320, [run 46581986946](https://github.com/zuizui0223/mina/actions/runs/46581986946) launched, roster job verified catalog archive and inner checksums. 28 per-model jobs, at most six concurrent, preserve diagnostics/failure artifacts. For old three models reuse exact checksum-verified annual native archives; for new models verify all coordinate geometry, historical wet support, exact months and scenario grids before constructing annual means. Historical signed bias/MAE/RMSE/spatial correlation computed against observed/reanalysis climatology, not independent hindcast validation. At this checkpoint stage B not complete; no ensemble outcomes or updated novelty numbers. Final common support and roster must be assessed before stage C. No CEMP request sent or manuscript changes.
