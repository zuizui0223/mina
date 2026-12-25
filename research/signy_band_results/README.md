# Signy dive maxima and the 40–50 m band at Palmer Deep Canyon

Exploratory companion to [GCB 05](../../manuscript/GCB-05/), Figure 2d–f. We chose the interval after seeing the Palmer depth distribution and survey limits. The two sites and periods differ. We compare depth ranges only.

## Suggested Results text

At Signy Island, 111 of 150 deployments recorded at least ten separate dives with maximum depths of at least 40 m and less than 50 m within 50 km of the first fix. This depth band contained the largest share of projected recoveries near Palmer Deep Canyon under high emissions and krill swarm centres on all 12 survey days there. The observations establish overlap in depth across sites, leaving prey encounters during individual dives unresolved.

## Deployment counts

| Species | Eligible | Reached ≥40 m | Maximum 40 to <50 m | Reached ≥50 m | Median count in band |
|---|---:|---:|---:|---:|---:|
| Adélie | 34 | 27 | 25 | 24 | 40 |
| Chinstrap | 105 | 91 | 81 | 88 | 54 |
| Gentoo | 11 | 11 | 5 | 11 | 9 |
| All | 150 | 129 | 111 | 123 | 41 |

Each threshold column requires ten or more qualifying events per deployment. The same deployment may qualify in several columns. The median counts include zeroes. Counts depend on recording duration. A deployment may represent a previously sampled bird.

## Sensitivity

Requiring at least 20 maxima in the band retained 96 deployments. Narrowing the interval to 41 to <49 m retained 108 with at least ten. The 2-minute GPS limit retained 103. At 25 and 100 km the 5-minute counts were 91 and 126 respectively.

## Methods and reproduction

The [analysis code](../signy_band/check.py) and [workflow](../../.github/workflows/signy-band.yml) use the [BAS readers and source checks](../mina_b8_replay/) from the existing Signy analysis. See Biology Supplement Table B1 for filtering. Select complete pressure excursions >5 dbar lasting at least 10 s with gaps ≤10 s. Assign the peak to the nearest speed-screened fix within five minutes. Use distances >2 to ≤50 km from the initial near-island fix. Keep the deepest eligible peak per interval bounded by shallow periods (≤2 dbar for ≥10 s). Convert corrected pressure to metres at 60.7309° S using the UNESCO pressure–depth formula. Count maxima at 40 to <50 m, excluding deeper maxima. This records depths reached and cannot determine foraging activity or time spent there.

The original >50 dbar check uses pressure directly and must reproduce 114, 124 and 132 qualifying deployments at 25, 50 and 100 km. See [band.csv](band.csv) for all summaries. Raw locations and identities are excluded.

## Interpretation and provenance

In 148 deployments with eligible events, the median within-deployment share of maxima in this band was 6.93%. The 74.0% deployment result measures repeated use over the recording period. It is neither a share of dives nor a probability of a prey encounter. Two retained deployments without eligible events count as zero toward the repeat threshold. The pressure check gives 124 deployments above 50 dbar, whereas conversion gives 123 reaching 50 m. Keep those definitions distinct.

[Successful replay](https://github.com/zuizui0223/mina/actions/runs/50232542790) on commit 33ab3ba07642beb96cac81f68a83c824d76f9b51. The archived summary contains no individual locations. Columns previous, reach40, band, reach50 and inner count deployments with at least ten corresponding maxima. any_band and twenty_band change this minimum to one and twenty. SIA, SIC and SIG represent Adélie, chinstrap and gentoo penguins. The deployment totals need not represent unique birds.
