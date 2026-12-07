# Does wider loss of historical marine conditions predict provisioning trips?

**7 December 2026. Exploratory comparison for the GCB directional manuscript.** At Île des Pétrels the six-season association with foraging duration was weak and positive, and including the compound indicator increased held-season prediction error. At Hukuro Cove the indicator was zero in all four observed seasons although trip duration changed. A regional December climate diagnostic therefore has limited demonstrated value for predicting how long a parent stays away from its chick. The value zero denotes zero reference-vector mass meeting the compound-unmatched criterion.

## Measured support and findings

We matched the source colony coordinates and observed breeding-season start years to the December fields. The main panel covers ten colony-seasons, seven distinct start years and two independent regional field programmes. A third account from Pétrels was kept separate because of overlapping seasons, sampling and selection of extreme years.

| Study and site | Biological support | Spearman correlation of duration with compound index | Held-season mean absolute error of log hours, mean / sea ice / sea ice + compound |
|---|---|---:|---:|
| Michelot et al., Île des Pétrels | 6 seasons, 129 bird-season deployments, 389 trips. Equal weight per bird's mean within season | 0.273 | 0.494 / 0.647 / 0.766 |
| Watanabe et al., Hukuro Cove | 4 seasons, 507 trips. Published season estimates from the authors' mixed model | Undefined, index always zero | 0.255 / 0.191 / 0.191 |

At Pétrels, the index was positive in three seasons. Adding it improved two of six held-season errors. For example, in 2014/15 and 2015/16, both with a zero index, mean durations were 59.4 and 15.3 h. Only two returning birds with four recorded trips represented the low-success 2016/17 season in this source, compared with 73 birds and 248 trips in 2015/16. Selection for several observed return trips limits inference about birds that failed to return. At Hukuro the source field estimates ranged from 11.8 to 19.7 h. Four zero values leave the direction of the compound association unidentified. Local SIC–duration rank correlations were 0.371 and −0.800 respectively; four Hukuro seasons cannot establish a transferable slope.

The earlier Ropert-Coudert et al. case comparison reported 105.6, 19.2 and 84.0 hours in 2013/14, 2015/16 and 2016/17. At its published coordinates the corresponding compound-unmatched fractions were 12.5%, 0% and 25%. The authors selected two catastrophic seasons and one high-success season. The six-season sample above supplies counterexamples to a simple rule. The two Pétrels sources differ in the returning-trip criterion, biological coverage and effective sample size. Their 2016/17 means were 31.6 h (2 birds) and 84 h (29 birds). We retained both source definitions.

![Observed and held-season predicted durations at the two colonies](held_seasons.png)

The plots show the seasons with observations, with separate hour scales in the two panels. The two predictions coincide at Hukuro. [Phenology, sampling and matched climate](survey_seasons.csv) · [Held-season predictions](held_seasons.csv) · [Scores](scores.json).

## Ecology of the spatial scale

The Watanabe field team documented a polynya near Hukuro throughout the 2016/17 breeding season, after local fast ice broke up. Their chick-rearing estimate of 11.8 h was the shortest of four seasons. On the coarse OSI SAF grid, the 2–100 km mean around the same published coordinates was 91.5% SIC in December. We then checked January on the identical 23 cells. It was 95.2%; all cells supplied valid measurements. The other three January means were 99.8%, 98.9% and 90.8%. Shifting the month alone does not explain the apparent disagreement. A small opening near the coast and high regional ice cover can coexist. The monthly concentration product measures ice-covered area and cannot discriminate a particular travel route, local stable fast ice or an opening's persistence. The actual duration and direct field report supply a scale-specific biological interpretation without identifying a causal contribution of temperature, salinity or the polynya from these few seasons. [January comparison](january_check.csv) · [January source checksums](january_sources.json).

For the manuscript, use the continent-wide scenario comparison to describe changing environments around fixed breeding geography. Present these historical colonies as a test of the biological interpretation of that map. A separate mechanistic prediction is that during chick provisioning, the travel time or distance to persistent open water matters at sites that still register high regional SIC. This can be evaluated with independent dates and tracks and temporally resolved local ice maps. Future trip times, prey supply, and chick loss cannot be assigned from the present physical projections.

## Inputs and reproducibility

* [Michelot et al., 2021](https://doi.org/10.1371/journal.pone.0244298), [individual summaries in supporting file S2](https://doi.org/10.1371/journal.pone.0244298.s002). All 129 rows of S1 Table in that file, all six reported seasons. Birds may recur between years. Source coordinate −66.66°, 140.01°.
* [Watanabe et al., 2020](https://doi.org/10.1126/sciadv.aba4828), Table 1, Hukuro Cove at −69.21°, 39.63°. Printed trip counts 91, 92, 64 and 260. Model-based season estimates cover late December to early February.
* [Ropert-Coudert et al., 2018](https://doi.org/10.3389/fmars.2018.00264), Table 1. Selected field cases at 66°40′ S, 140°01′ E.
* At Béchervaise the [nest-linked duration series](https://doi.org/10.4225/15/599fa6f9a297b) covers October 1991 to February 2005, ending with the final reference December in 2004. The Australian Antarctic Data Centre lists the spreadsheet and requests a contact email for delivery. The [2006–2018 weighbridge archive](https://doi.org/10.26179/1205-2s58) is explicitly unprocessed. Its crossing records alone do not establish which adults were provisioning live chicks or which crossings constituted complete trips. Both releases remain outside the primary sets.
* December sea ice comes from [EUMETSAT OSI SAF OSI-450-a1 v3.1](https://doi.org/10.15770/EUM_SAF_OSI_0023), and salinity and near-surface potential temperature from [Copernicus Marine GLORYS12V1](https://doi.org/10.48670/moi-00021), archived 202311 edition, on the original sampling geometry and [product terms](https://marine.copernicus.eu/user-corner/service-commitments-and-licence). The temperature is the nearest native ocean layer to the surface (−0.494 m). A grid cell is a 25-km equal-area ocean sample. The primary indicator is the fraction of reference states requiring relaxation of at least two bounds locally and having no strict match within 1,000 km. The three standard tolerances are 10 points SIC, 0.25 °C and 0.1 salinity units. Zero still permits loss of local analogues, recovery farther away or a single-variable mismatch. No 1,000-km movement assumption is made.
* All local source centres passed the original support rules. There were 25, 23 and 24 valid local cells at the three respective reported coordinates. The separate P70 reconstruction matched archived December SIC, temperature and salinity and six grid/diagnostic columns at every year/scale to numerical tolerance (24 years, 72 year–scales). [Control replay](control_replay.json) · [Input receipt](physical_support.json) · [Physical year–scale estimates](physical_seasons.csv).
* See the [design](DESIGN.md) for the choice of season, endpoints, prior access to published comparisons and held-season model. Years are the independent climate contrasts within sites; birds and trips characterize sampling within seasons. Holdout here uses other years on either side and does not establish forward forecast skill. The January check is post hoc and does not change any fitted model. No demographic outcome was fitted.

To reproduce from primary sources, use Python with NumPy, pandas, SciPy, numcodecs, requests, pyproj, h5py, BeautifulSoup and lxml, GitHub CLI access to the cited artifacts, and a clone containing source revision `2b6f9324`. Run each script from this folder. Use an empty output directory and a reusable scratch directory. The source archive and climate receipts give the hashes for later replay.

```sh
python build_climate.py /path/to/mina /path/to/scratch /path/to/results
python assess_duration.py /path/to/scratch /path/to/results
python verify_control.py /path/to/mina /path/to/scratch /path/to/results
python january_check.py /path/to/scratch /path/to/results
python validate_aggregates.py /path/to/results
python plot_seasons.py /path/to/results
```

The figure requires Matplotlib. The GitHub push check independently reconstructs all 30 predictions from the recorded data. Fresh downloading of the historical raw fields also depends on the archive services. The primary extraction and control were completed locally; an initial GitHub extraction timed out at the sea-ice host. Only source-level aggregates are distributed here.
