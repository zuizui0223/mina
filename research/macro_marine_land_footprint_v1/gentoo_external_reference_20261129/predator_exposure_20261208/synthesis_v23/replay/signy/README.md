# Signy depth samples and climate analogue availability

The new calculation uses earlier derived inputs. It holds the physical climatologies fixed and varies the deployment sample. Read DESIGN.md for the exploratory scope. No season labels select climate years. Source labels are copied as recorded, with blank values treated as unknown. The 2018 sample has no Adélie records, so a missing contrast means the comparison is unavailable.

## Reproduction

From this directory in a working copy, use Python with NumPy, pandas and Matplotlib.

```sh
python3 replay.py
python3 check.py
python3 plot.py
```

The first script verifies all 1,872 rows in the previous species table, then writes the contrasts and support counts. The second uses the minimum loss across allowed levels, a separate implementation of the cumulative-depth calculation. The third creates Figure S7 at the package root under figures. The input to the figure is the primary GOPT table and anonymous depth summaries. Version and file hashes are in tables/verification.json. The code needs no raw pressure or climate arrays.

## Inputs and attribution

- The four original climate, model and comparison files in inputs/ are byte-identical copies of the v0.21 figure 5 and model roster tables. See Tables S3, S6 and S7, the manuscript and the accompanying citations for the climate sources.
- Signy_q95.csv contains only season and stage labels, a sequence number for each deployment within a species and the two derived q95 depths (m). No locations or original tag identifiers are included. The numbers are local row identifiers and cannot link individuals. Counts are deployments.
- The derived Signy records were obtained from the [Adélie audit](https://github.com/zuizui0223/mina/actions/runs/49016924409) and [chinstrap and gentoo calculations](https://github.com/zuizui0223/mina/actions/runs/49016632884). The artifact IDs are 16634859217, 16635116988 and 16635105664 respectively. The archive digests and internal file manifests were checked against the external depth analysis. To reconstruct the input from an existing archive directory, run `python3 extract.py DIRECTORY` with the three ZIPs named external-depth-ADPE.zip, external-depth-CHPE.zip and external-depth-GEPE.zip. Original archive availability is not required for replay.
- Ratcliffe, Manco & Manthorpe (2025), UK Polar Data Centre, [Adélie TDR](https://doi.org/10.5285/bf62d713-93e5-487f-acba-1ec2da35c7e1) and [gentoo TDR](https://doi.org/10.5285/ff0cbcb7-bdad-4d03-bdf2-a54c54d67d9f). Trathan et al. (2025), [chinstrap TDR](https://doi.org/10.5285/da13e049-be2b-4345-bbdd-ab960cb24731). Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). This attribution covers the BAS-derived summaries. Other data retain their own terms.

## Reading Table S13

GOPT is Gourlay Point at Signy. BISC is Biscoe Point with the same transferred Signy limits. ADPE, CHPE and GEPE denote Adélie, chinstrap and gentoo. Columns ending in pct are percentages of historical reference mass. Gap and omission columns are in percentage points, chinstrap minus Adélie, using unrounded values. Positive, negative and tied model counts use a threshold of 1e-10 points on the absolute difference for ties. These are descriptive. Omissions hold group weights fixed. A zero count in a multisample summary indicates that a complete comparison was unavailable for that species. The available single-season rows still show their individual counts.

Time refers to q95 of pressure-derived depth samples deeper than 5 m. Dive refers to q95 of event maxima. Both use a 61-minute baseline. Exclusions refer to primary time-sample q95 above 200 m under either definition. Each deployment contributes its deepest allowed native level up to 100 m. All score curves are cumulative.

- TableS13_Signy.csv gives the main GOPT high-emissions setting at annual SD1 for all depth variants. Deployment coverage is in coverage.csv. Contrasts and models for all sites, tolerances, scenarios, sample definitions and depth variants appear in contrasts.csv and models.csv.
- Pooled uses all eligible deployments. Shared years are 2011, 2013 and 2015. The shared-year pooled estimator weights each deployment equally within species. The shared-year equal estimator weights each year equally. Both include records without stage labels. The season_2013 row includes Adélie crèche records.
- The common groups are 2011 guard, 2013 guard and 2013 incubation. The 2013 common pooled contrast uses just its two common stages at their observed species-specific proportions. The 2013 stage equal contrast gives each stage half the weight. The equal guard comparison uses both guard samples. The common_cells_equal weights are 1/3, 1/3, 1/3. The common_cells_year_equal weights are 1/2, 1/4, 1/4. The three-species comparison is possible in both 2013 groups.
