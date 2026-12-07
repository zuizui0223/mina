# Does a nearby opening shorten an Adélie penguin's chick-provisioning trip?

**The six informative Cape Crozier summers do not give a consistent answer.** With regional sea-ice concentration closely matched, the equal-season estimate of time away on far-opening days divided by time away on near-opening days was 1.025 (approximate 95% interval 0.613–1.714). Four seasons had longer trips on far days and two had shorter trips. The Signy GPS record supplied one independent pair, pointing in the opposite direction to the prediction. These observations leave substantial changes in either direction plausible.

## Which observations supported the comparison?

| Source | Verified chick-rearing trips | Daily satellite overlap | Primary contrasts |
|---|---:|---:|---|
| Cape Crozier, Ross Island, direction-recording weighbridge | 1,004 across 13 seasons, 1997/98–2009/10 | 439 trips, 109 birds, 117 departure days across 8 consecutive seasons, 2002/03–2009/10 | 28 disjoint pairs, 56 days, 181 trips from 75 birds in 6 seasons |
| Gourlay Peninsula, Signy Island, GPS | 7 bounded excursions across 2011/12 and 2013/14 | 5 trips, 4 tagged birds, 5 days in 2013/14. Two 2011/12 excursions fell in the sensor gap | 1 pair of guard-stage days, 2 birds, in December 2013 |
| Admiralty Bay (Copacabana), King George Island, Argos | Screened 58 adult chick-rearing tracks in 11 seasons, 9,832 fixes | Of 64 bounded candidate excursions using high-quality positions, none had gaps of at most 2 h throughout | 0 pairs |

At Crozier, 2006/07 and 2009/10 had valid ice charts and return data but no pair satisfying both the background-ice and distance criteria. The 2015/16 Signy archive supplied no eligible complete excursion under the same crossing rules. A zero here records the limits of sampling. No right-censored (>100 km or unresolved) distances were present among the 122 satellite-linked departure days at Crozier and Signy. Source-level and seasonal counts are in [trip_audit.csv](trip_audit.csv), [departure_days.csv](departure_days.csv) and [copacabana_audit.csv](copacabana_audit.csv).

## What was compared?

We predicted longer total trips when the nearest opening was farther away. At Crozier a trip extends from an outward crossing to the next registered inward crossing. At Signy a trip extends between bracketed crossings of a 1 km boundary, using an observed nest or a verified first-fix proxy. This includes travel, searching, feeding and any rest. A return does not establish prey delivery. We used log duration, giving each bird equal weight on its departure day. Pairs join dates in the same colony, breeding season and documented stage (the common provisioning window at Crozier), at most seven days apart.

A daily ASI microwave image covers the full colony neighbourhood. Regional concentration is the mean over observable ocean pixels in a 25–100 km annulus. The local measure is the geodesic distance to the nearest ocean pixel centre within 100 km with concentration below 15% on both departure day and the preceding day. Coast, missing observations and the gap between AMSR-E and AMSR2 are excluded. The modern sensors resolve the gridded pattern at 6.25 km spacing. Coastline masking leaves the nearest observable ocean centre at 6.92 km at Crozier and 4.10 km at Signy. Narrow leads, walkable fast ice and the bird's actual access route are unresolved. Calendar-day composites can also include measurements after departure. [Satellite archive and product documentation](https://seaice.uni-bremen.de/sea-ice-today/data-archive/)

The matching algorithm sought the largest set of nonoverlapping pairs satisfying the fixed limits of 5 percentage points in regional concentration and at least 6.25 km in opening distance. For Crozier the median absolute regional difference was **0.88 percentage points**, the median opening-distance difference **11.63 km** (range 6.36–28.92 km), and median calendar separation **3 days**. This is the observed exposure contrast behind the result. [Design fixed before joining exposures](DESIGN.md) · [Pair-level data](matched_pairs.csv)

## Results by breeding season

| Cape Crozier season | Pairs | Far/near trip time |
|---|---:|---:|
| 2002/03 | 5 | 1.14 |
| 2003/04 | 8 | 1.08 |
| 2004/05 | 4 | 1.68 |
| 2005/06 | 8 | 0.73 |
| 2007/08 | 1 | 0.47 |
| 2008/09 | 2 | 1.64 |

Ratios exceed one when birds returned later on far-opening days. First we averaged paired far-minus-near log durations within each season, then gave the six seasons equal weight. The two-sided exact sign-flip test of the season contrasts gave **p = 0.9375** (64 sign assignments, assuming independent symmetric season contrasts under the null). The interval is a small-sample t interval across seasonal log contrasts. Omitting one season at a time gave 0.93–1.20, crossing one. One season contributed a single pair. Repeated trips within a bird, overlapping birds across seasons, unobserved weather or prey, and shifting trip composition limit inference. [Season estimates](season_effects.csv) · [Sensitivity results](contrast_summary.csv)

![Seasonal ratios of total trip time for far and near opening days](departure_seasons.png)

Numbers in parentheses give the number of date pairs. The diamond and horizontal line show the equal-season Crozier ratio and its approximate 95% interval. Individual seasons have too few pairs for precise interval estimates.

At Signy, the near-opening day (20 December 2013, 12.19 km, regional ice 14.69%) had a 27.47 h excursion. The far-opening day (16 December, 19.11 km, regional ice 12.65%) had a 20.99 h excursion. The ratio of 0.76 compares two different guard-stage birds. It shows the feasibility of matching across regions and supplies little precision about the effect there.

## Measurement and robustness

- **Date alignment.** Using the preceding date's exposure at Crozier gave 0.90 (29 pairs, six seasons). Counting a single day below 15% as an opening gave 1.10 (21 pairs, five seasons). These comparisons rematch dates and can use different years and contrasts.
- **Which individual left?** Eleven of Crozier's fixed 28 pairs included at least one of the same birds on both days. Comparing only those repeat observations within individuals gave an equal-season ratio of 0.80 across five seasons (13 bird-by-pair comparisons). This subset also lacks a consistent delay as the opening recedes. [Shared-bird comparisons](shared_bird_pairs.csv)
- **Gate timestamp discrepancies.** Of 1,880 workbook rows, 1,293 met the provisioning/chick filters. In 289 of those records the clock-derived duration disagreed with the reported duration by approximately a day. The primary analysis used the 1,004 with a positive duration agreeing within 0.13 h. A diagnostic retaining all 1,293 and using the source's positive tabulated duration gave 1.01 at Crozier (32 pairs, six seasons, approximate 95% interval 0.77–1.33). It does not identify which date field is correct. [Duration sensitivity](source_duration_sensitivity.csv)
- **Spatial and stage support.** The two independent sites used different behaviour instruments. There is no universal exposure threshold implied by the 15% ice and 6.25 km contrast rules. The broad and local metrics come from the same image and the search circle overlaps the regional annulus. Matching controls that regional mean to a tolerance, while bird identity, prey patches and actual route conditions can still differ.

## Interpretation for a climate-change paper

At Hukuro Cove, comparison across four breeding seasons and observations of swimming, walking and diving link the ice-free season to shorter trips. Our comparison asks a different question within seasons, while holding regional ice approximately constant. The published four-season summary does not resolve the daily departure contrast; we did not verify a Hukuro file linking individual departure dates to those 507 trips. At Crozier the original weighbridge study analysed foraging efficiency and regional ice. Here the added test is the distance to a persistent opening at comparable regional cover, with return time as the endpoint. [Hukuro original study](https://doi.org/10.1126/sciadv.aba4828) · [Hukuro data record](https://ads.nipr.ac.jp/dataset/A20200529-001) · [Crozier original study](https://doi.org/10.1371/journal.pone.0085291)

Climate scenarios can describe changes in the frequency or distance of observable openings where a model or regional downscaling resolves the coastal geometry and reproduces the historical distribution. This analysis supplies the observed range against which to check transfer. It supplies no stable conversion from kilometres of opening displacement to hours away, meals delivered, chick survival or colony growth. A monthly regional mean cannot reconstruct the daily distance by itself. A direct mechanism check would align the first verified water entry and the return route with high-resolution ice imagery and measure the ice-crossing segment separately from the entire excursion. No future behavioural projections were fitted here.

## Separate emperor penguin result, verified 7 December 2026

The frozen analysis of annual breeding-colony adult attendance has a final decision. All ten fits passed diagnostics (maximum R-hat 1.010459, minimum key effective sample size 1,512.56). The study covered 27 colonies in eight regions, 2009–2018, with 111 aerial and 272 satellite observations. For a one-within-colony-SD increase in the previous year's conditions, the estimated conditional change in the positive latent attendance transition was −1.59% for temperature (95% credible interval −14.61% to +13.22%) and −5.25% for salinity (−13.35% to +3.66%). The salinity mean stayed negative in all eight leave-one-region-out analyses, and every interval included zero. Temperature split four positive and four negative. In-sample model checks were similar with and without temperature and salinity. The final manuscript decision retains this independent, inconclusive result in the supplement. It concerns adult attendance, whereas the Adélie data here measure trips. [Final decision, pinned revision](https://github.com/zuizui0223/mina/blob/3c6717698a81ff5bcaef5155a44485f329836754/research/emperor_environment_support_20261206/model/empirical_result/DECISION_AND_GCB_TEXT.md) · [Original model run](https://github.com/zuizui0223/mina/actions/runs/47729767048)

[Source attribution, screening and reproduction commands](REPRODUCE.md)
