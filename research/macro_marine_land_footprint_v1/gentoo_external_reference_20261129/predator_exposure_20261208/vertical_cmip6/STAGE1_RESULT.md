# Stage 1 completed vertical ensemble — 12 December 2026
Frozen stage1 design and execution code c3f14561c926cd1f89dabb06d5cb3f0274b2c75b, run 48959248777. All eight new jobs concluded: seven successful and ACCESS-CM2 failed calendar coverage assertion before deep scoring (no date imputation or substitution). Eight verified models including previous FGOALS-g3, seven institutions, all 38 original regional breeding tiles, four blocks, bathymetry-aware common shallow support. Remaining 12 of 20 fixed-depth candidate models not scored (ACCESS included in this count); three other complete-catalog models require sigma/density coordinate reconstruction; four of 27 lack exact-member stores. Not a representative Antarctic ensemble. Shallow model fields exactly replay original surface values for five of the seven new models, EC-Earth3 and EC-Earth3-Veg-LR maximum T difference <.000738C and S <.000083; all 16 original primary scenario/model surface-loss means replay within 2.22e-16. 2432 wet-depth tile rows including prior pilot; 60984 independent Boolean checks in seven new jobs.
## Common 38-tile roster, late SSP585, original annual SD1
| Model | Shallow loss % | <=50m loss % | <=100m loss % |
|---|---:|---:|---:|
| BCC-CSM2-MR |0.3763|0|0|
| CESM2 |0|0|0|
| CIESM |0.1969|0|0|
| EC-Earth3 |5.1215|0|0|
| EC-Earth3-Veg-LR |0|0|0|
| FGOALS-g3 |16.8500|0|0|
| MPI-ESM1-2-LR |0|0|0|
| MRI-ESM2-0 |99.8747|0|0|
Equal model mean 15.3024% -> 0%; five models with positive shallow loss all fully recover, three zero-loss models have undefined recovery fraction. MRI contributes 81.5841% of aggregate shallow failure mass; do not infer homogeneous effects. Among recovered weighted mass 93.2031% matches within 100km of anchor at some depth <=100m; mean shallowest matching depth 22.5108m, mean minimum horizontal radius 21.0801km (not necessarily same node). Moderate 0.4526% -> 0%, two nonzero-loss models both recover. Institution-equal high 17.1227% -> 0%.
| High-emissions tolerance | Shallow % | <=50m % | <=100m % |
|---|---:|---:|---:|
| Annual .5SD |26.8021|0.3510|0.0791|
| Annual 1SD |15.3024|0|0|
| Annual 2SD |0.4736|0|0|
| Absolute |43.2057|1.4033|0.9607|
At .5SD and absolute all eight nonzero-loss models recover some mass; 4/8 and 3/8 fully recover within 50m respectively. Aggregate recovery 98.6906% and 96.7521%. Equal-model conditional fractions 98.4149% and 96.2055%. More candidate nodes mathematically cannot reduce availability; separate fixed-level comparison MRI-ESM2-0 1m 99.8747%, 30.5m approx .03%, 40m 0% on identical horizontal target support. Depth levels differ across models; reference is historical shallow climate, not prey-depth climate. No actual organism movement or future habitat/biomass prediction. No manuscript edit/merge. 
## Execution receipts
Artifact IDs/digests: MPI-ESM1-2-LR 16610418474 7edbfd0423318ffd8d542e9649dd29b8d06f0626d79644cf7d72184a7d716648; CIESM 16610283648 38b6a10c3b44eccd48cd3fbf98f25b4cc976b0cdc4178edf66004236982f5da1; EC-Earth3 16610164219 1bfc3414410b2790a29729c1af20c6bce66c8f5b1d860574f080dea071abc645; EC-Earth3-Veg-LR 16610462532 4e66c0c56d52739d2c19b92473b8a18e11a397ae67c049325207b5e164d04957; MRI-ESM2-0 16610448887 f6ebfc48a654a932093332a9decd64afe351bef0390eb976fd179c74bbd7f947; BCC-CSM2-MR 16610557409 526ac7ef416b93147a773162b8d4c1fa178bcc7d93bd30e263253827304a3b41; CESM2 16610329323 c0bb49ba61201e8bb288a1da2e3b93c26d0b483e23239e3047770c0175f50e69; failed ACCESS 16610786161 42ef123b953519dec669d70584223ddfb7c5f0c9e591859c433fa55dbc11053c. Internal archive SHA256SUMS verified. Local aggregate companion vertical_cmip6_stage1_20261212.zip SHA256 b10d92fb49793e9831276234de846635454f79caff6d4db6c06601af565904c3, integrity verified, no raw deep fields redistributed. Further work diagnose ACCESS time coordinate before any retry, expand fixed-depth roster without changing outcomes or thresholds. Source rights/external reproducibility remain open.