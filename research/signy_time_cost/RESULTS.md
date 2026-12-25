# Empirical time budget of deeper diving versus longer travel at Signy

[Protocol](PROTOCOL.md) · [Code](analyse.py) · [Successful GitHub Actions run 50599069242](https://github.com/zuizui0223/mina/actions/runs/50599069242) · [Primary aggregate](results/primary.json)

The 161 paired deployments and metadata were read via the checksummed BAS replay (325 verified files). This is an exploratory comparison of additional time inferred from observed movements; no claim of equal energetic cost, food return or an observed behavioural choice between counterfactual strategies.

## Complete dive cycles

Within each deployment, fit durations versus dive depth using medians in supported 10 m bins (at least ten cycles). Take medians of interpolated contrasts for observed depths where both endpoints are supported, then weight deployments equally. All time values in seconds per dive cycle, including following surface interval. Intervals are season-stratified deployment bootstrap percentiles.

| Species | Deployments | Seasons | +20 m cycle time (95% interval) | +20 m descent/ascent component | +25% cycle time (95% interval) |
|---|---:|---:|---:|---:|---:|
| Adélie | 28 | 3 | 36.28 [34.48,39.82] | 23.43 | 10.32 [8.89,12.63] (32 deployments) |
| Chinstrap | 100 | 4 | 30.45 [28.93,33.42] | 19.65 | 9.74 [9.51,10.49] (102 deployments) |
| Gentoo | 8 | 2 | 45.17 [30.03,48.38] | 21.87 | 9.58 [−1.17,24.84] (9 deployments) |

For +20 m, bottom-time contrasts were +7.60, +4.76, +5.27 seconds, and surface interval contrasts +7.28, +6.55, +10.16 seconds, respectively. Components are separate deployment-weighted medians and need not sum to the cycle median. These are associations across observed depths and context, not experimentally measured costs or physiology. Supported starting depths differ among species.

## Paired return excursions

The 1-km colony return, 1-hour duration, 5-km extent, pressure coverage and continuous GPS criteria plus data support at a 25% greater dive depth and positive radial speed on both legs yielded 23 chinstrap excursions from 19 deployments over 3 seasons, and one Adélie excursion. No Gentoo trip qualified. At primary settings, 16 chinstrap excursions lacked depth-curve support and four more lacked valid speed samples; one Adélie excursion lacked depth support.

Chinstrap deployment-weighted median starting radius was 14.31 km; tenth-deepest qualifying dive was 57.63 m; 119 eligible cycles. Radial speed medians were 0.835 m/s outbound, 0.702 m/s inbound. Additional round-trip radius time was 153.63 min [136.13,172.27]; the alternative trajectory-speed proxy gave 126.58 min [107.47,136.93]. These are extrapolated time budgets, not realized additional trips. An extra dive cycle is evaluated at 1.25 × the tenth-deepest observed cycle depth.

| Number of cycles hypothetically changed | Extra ascent/descent time (min) | Extra full-cycle time (min) | Median paired full-cycle/radius time ratio |
|---|---:|---:|---:|
| 1 | 0.21 | 0.29 | 0.00186 |
| 10 | 2.09 | 2.87 | 0.01862 |
| 25% | 7.11 | 8.18 | 0.05911 |
| 50% | 13.94 | 16.24 | 0.113997 |
| All qualifying cycles | 27.71 | 32.48 | 0.22799 |

Ten-cycle full-time interval 2.12–3.86 min; all-cycle interval 20.84–54.16 min. The median of paired time ratios (not ratio of medians) was 0.01862 [0.01358,0.02400] for ten cycles and 0.22799 [0.13351,0.35118] for all qualifying cycles. The alternative trajectory-speed proxy gave corresponding 0.02326 [0.01721,0.02990] and 0.27172 [0.16856,0.50671]. Ten cycles are an illustrative repeated-use threshold, not a guarantee of successful feeding, and the all-cycle scenario assumes every qualifying cycle incurs the same extra time at the tenth-deepest baseline.

| Sensitivity | Trips | Deployments | 10-cycle time (min) | Additional radius time (min) | Median paired ratio |
|---|---:|---:|---:|---:|---:|
| Primary | 23 | 19 | 2.87 | 153.63 | 0.0186 |
| GPS gap ≤5 min | 20 | 16 | 2.99 | 171.64 | 0.0153 |
| GPS gap ≤20 min | 26 | 20 | 3.05 | 148.43 | 0.0210 |
| GPS match ≤120 s | 23 | 19 | 2.69 | 153.63 | 0.0178 |
| Surface interval ≤120 s | 26 | 21 | 3.15 | 153.63 | 0.0174 |
| Surface interval ≤600 s | 23 | 19 | 2.82 | 153.63 | 0.0191 |

Full results: [5-minute movement gaps](results/gap5.json), [20-minute gaps](results/gap20.json), [120-second matching](results/gps120.json), [120-second surface interval](results/surface120.json), [600-second interval](results/surface600.json). Artifact ZIP SHA-256 c98e5531506dc2917bd4c32055853d82f3558eb7d1b078b761c6d5015b171f30 verified locally. Initial workflow referenced old band script; corrected before obtaining new time results. Final run success. Synthetic profile/cycle tests checked segmentation, duration and unsupported interpolation.

## Ecological interpretation

The key empirical asymmetry is the scale of the extra time: around 3 minutes for ten deeper dives versus around 2.6 hours for an extra quarter of the observed radius in eligible chinstrap excursions. Extra dive cost accumulates if repeated throughout a trip, but even the illustrative all-qualifying-cycle calculation yielded about 32 minutes at the median. This makes a local change in dive depth a plausible time-saving option when prey are available at depth. If G_D and G_R are the gains from additional depth and radius on the same trip, depth yields more gain per extra time when G_D/G_R exceeds t_D/t_R. The paired time results give break-even ratios (about 0.019 for ten cycles and 0.228 for all cycles), *not* measured gain/time. The published R3 Adélie fractions 36.4/8.2 and 2.4/2.5 are not matched to these chinstrap excursions; do not multiply them by these costs. The original requested joint efficiency test cannot be completed from this comparison: the trip geometry differs from the original deployment-level reference geometry, and only one Adélie trip has paired support. The prior Palmer krill analysis also did not establish vertical prey tracking. These results justify a conditional central-place and optimal-diving hypothesis, not actual optimality or the prediction of future feeding success.

Suggested text: "For chinstrap penguins completing 23 tracked return excursions at Signy (19 deployments, three seasons), extending the depth of ten dives by 25% at the tenth-deepest dive benchmark would add a median 2.9 minutes using observed depth–cycle duration relationships. Extending radius by 25% would add 154 minutes of round-trip travel using observed radial movement rates. This difference suggests that diving deeper could preserve provisioning time if prey remain available close to the colony. The extra time grows with repeated dives, and the most profitable route still depends on prey encounter and capture rates." Manuscript 08r3 unchanged.
