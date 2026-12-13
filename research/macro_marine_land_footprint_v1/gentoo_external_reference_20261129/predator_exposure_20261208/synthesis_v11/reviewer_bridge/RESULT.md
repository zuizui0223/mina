# Same-reference horizontal–vertical bridge: reviewer audit, 13 December 2026

**Executed post-result diagnostic.** The existing regional 13-model, 38-tile, four-block fields permit us to trace each fixed-layer T/S matching outcome to availability at sampled depths to 100 m, on the identical historical reference and horizontal support. This closes the logical gap between horizontal split and depth recovery for the supported regional subset, not for the full 27-model circumpolar frame. The design was written before these cross-classified outcomes were calculated, after previous outcomes were known. No independent confirmation or preregistration claim.

## Primary result (annual surface SD1; all historical references)

| Reference | Radius km | Scenario | Fixed-layer split % | Split recovered at deeper levels only % | All residual loss to 100 m % |
|---|---:|---|---:|---:|---:|
| Shallowest (0.506–6 m) |100|SSP245|7.6312|7.4921|22.1341|
| Shallowest |100|SSP585|1.9587|1.3779|36.1314|
| Shallowest |1000|SSP245|0.2667|0.2667|0|
| Shallowest |1000|SSP585|15.1466|15.1466|0.8765|
| Near 30 m (25–32.21 m) |100|SSP245|3.9832|3.4540|14.2024|
| Near 30 m |100|SSP585|2.2300|1.5627|29.5267|
| Near 30 m |1000|SSP245|0.6036|0.3467|0|
| Near 30 m |1000|SSP585|4.6252|3.0344|0|

Shallowest, high, 1000 km: 7/13 models have nonzero split mass; all split mass recovers deeper within the same domain in all seven (six have no split mass). The all-query split-to-deeper mass is 15.1466%, falling to 8.0859% without MRI and rising to 18.9819% with equal institution weights. MRI accounts for 50.72% of the recovered split mass; leave-one-model means 8.0859–16.4088%. This is not an estimate of displacement distance or a proof of downward preference: at the shallowest sampled level, there is no shallower candidate by construction. The independent directional contrast remains the previously executed near-30-m equal-adjacent-layer comparison. The direction bias is not shown to increase with emissions.

At 100 km in the shallow-reference comparison, at least one scalar has no match for 49.3302% (moderate) and 79.7845% (high); the unconditional split mass therefore decreases from 7.6312% to 1.9587%. Of the high-emissions split mass, 70.3493% recovers deeper (65.7474% omit MRI; 69.4312% institution equal). Recovery is not universal. The full 100-m column still lacks joint matches for 36.1314% of all historical references. For the near-30-m high 1000-km split cohort, all split mass recovers, but only 3.0344 of 4.6252 percentage points are deeper-only; do not conflate with shallowest-layer direction.

## Same paired references across scenarios

For the shallowest-layer 1000-km domain, 99.0519% of all reference mass retains individual T and S matches in both scenarios. Within that same cohort, fixed-layer split and deeper recovery both rise from 0.2692% to 15.2915%; six model contrasts positive, one negative, six tied. At 100 km paired support is only 20.0960%; conditional split rises 2.5208→9.2733%, deeper-only recovered split 2.5208→6.6837%. Five positive, three tied, five undefined model-level paired contrasts (zero common denominator). Conditional and unconditional statements differ. This is a radius-dependent physical availability diagnostic, not a universal response. The older 27-model surface paired result remains the principal circumpolar result.

## Execution and checks

15 distinct original ZIP hashes; 207 internal member hashes (shared inputs counted again across separate invocations); 3,952 tile rows, 104 model summaries, 8 ensemble summaries. 178,112 direct raw-centre Boolean comparisons; 3,952 exact Fig4 near-30-m fixed/cap100 comparisons (max 1.11e-16); 760 archived shallow-reference comparisons (max 2.22e-16). The previous 1000-km high shallow loss (16.0828%) and residual (0.8765%) replay. Full partition and count checks passed. Initial streaming invocation was unavailable, then a 20-s multi-model batch stopped after 10 completed checkpoints; remaining two finished separately. No estimand, threshold, wetness or model substitution. Only the primary SD1 bridge evaluated; wider sensitivity grids are not claimed to have been replayed.

From a writable copy of this folder, use the original 15 archives and paths in Fig4 REPRODUCE.md, including mina_v08_fig4/figure4_tile.csv under the archive root. Run `python score_bridge.py /path/to/archives MODEL` separately for each of the 13 models listed in the script, followed by `python aggregate_bridge.py`, `python sensitivity_bridge.py`, `python render_bridge.py`. The roster CSV is inherited from v0.10 Table S6. The latter two commands use the derived model/ensemble CSVs. Supplementary Fig. S5 PNG and SVG were generated and visually inspected. All raw climate fields and tracks excluded from this companion.

## Editorial disposition

Keep the author-approved accessible title framing, but explicitly distinguish the regional shallowest T/S references from surface SIC/SST/SSS queries. Rizzi et al. (2026; Ecological Indicators 188:115018, doi:10.1016/j.ecolind.2026.115018) already implements three-dimensional temperature analogue velocity; Gruenburg et al. (2025; Nature Climate Change 15:656–664, doi:10.1038/s41558-025-02300-6) demonstrates thermal depth shifts and links to observed species depth changes. No novelty claim for vertical climate change or 3D analogue methods as such. Our contribution is paired scalar-set noncoincidence, cross-classification of the same historical reference into shallow split versus deeper joint availability, and the depth-envelope/contextual application around breeding colonies. Neither a causal organismal response nor superior predictive performance over competing metrics has been demonstrated. GCB scope/priority risk remains, as do rights, full sensitivity replays, durable raw-source archive and author/overlap approval. No merge or submission.
