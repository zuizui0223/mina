# GCB 07 | Where did penguins feed during deeper dives?

Exploratory follow-up, 20 December 2026. [Verified replay](https://github.com/zuizui0223/mina/actions/runs/50552726136) · [Analysis](effort.R) · [Source and cohort](orkney.md)

## Suggested manuscript text

**Abstract**

In independent video records from the South Orkney Islands, 28 of 34 chinstrap penguins entering this depth band made apparent prey captures there on multiple dives. Nearly half of the apparent captures in the band occurred on dives reaching at least 50 m.

**Results**

Of 2,613 apparent captures at 40 to <50 m, 1,190 (45.5%) occurred on 240 of the 560 dives that entered the band and reached at least 50 m. A classification based on maximum depth alone would have assigned these events to deeper water. Across all dives entering the band, 28 of 34 birds showed apparent captures there on at least two dives, 18 on at least five and 12 on at least ten. Shifting depth alignment by one second in either direction retained 2,602–2,610 events and 33 birds per shift.

**Discussion**

The distinction between reaching a depth and feeding there matters in both directions. Dive maxima alone cannot establish feeding, and birds that dive beyond a layer may feed within it. The observations place projected recovery depths within a broader feeding range. They leave open whether prey will occur in future matching water.

## Effort and individual variation

Apparent captures per minute of recorded in-dive time in each half-open depth band. Pooling weights by time. The bird mean and median use each bird entering that band once.

| Depth (m) | Birds | Seconds | Events | Pooled | Bird mean | Bird median | Pooled after omitting one bird |
|---|---:|---:|---:|---:|---:|---:|---:|
|30–<40|35|13551|1443|6.39|7.33|2.47|5.41–6.84|
|40–<50|34|14363|2613|10.92|8.38|3.64|9.77–11.48|
|50–<60|34|10993|2242|12.24|9.94|4.93|10.95–13.07|

At Monroe (2022), pooled rates in ascending depth order were 7.35, 8.93 and 7.29. At Powell (2023), they were 5.00, 12.73 and 17.20. Site and year cannot be separated.

## Paired comparisons

Within each of the 34 birds entering all three bands, divide events by recorded minutes per band and subtract the neighbouring rate from the focal rate. Average differences equally over birds. Percentile intervals from 10,000 resamples of birds within site-year preserve each bird's entire record (seed 20261220). Dives and seconds are repeated observations. Intervals describe variation among sampled birds conditional on the two site-years. The band and comparisons were exploratory, with no multiplicity correction.

| Dives contributing | Focal minus neighbour | Positive birds | Mean difference [95% interval] |
|---|---|---:|---:|
|All eligible|30–<40|22/34|+2.05 [−0.09, 4.12]|
|All eligible|50–<60|13/34|−1.56 [−4.46, 0.74]|
|Only 560 dives entering all three bands|30–<40|23/34|+2.89 [0.57, 5.57]|
|Only 560 dives entering all three bands|50–<60|13/34|−2.87 [−5.79, −0.66]|

The restricted comparison selects deep dives and changes the mix of descent, bottom and ascent phases. It cannot identify depth preference. The ±1 s checks pair event times to neighbouring depth samples only within a dive. They are sensitivity scenarios, not measured clock errors. Capture annotations include inferred strikes. No contemporaneous prey or temperature–salinity data were joined.

## Reproduction

The [workflow](../../.github/workflows/camera-effort.yml) reuses the verified 2,458 dives and checks 17,513 events against the published records. Run from the pinned PenguinWiggles working directory with GITHUB_WORKSPACE set to the absolute path of the mina checkout. Run Rscript "$GITHUB_WORKSPACE/research/signy_camera/effort.R". Tables are bird_band.csv, paired.csv, rates.csv and timing.csv.
