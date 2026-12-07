# v0.7 archive verification and source correction — 2026-12-07

Package run 47747133248, job 146391399447 succeeded. Artifact 16028233027 (2,024,767 bytes), SHA256 7d626ecb49c0648ba007bedcc02fea1d1c61b22a2cfca730c45a0413a7463117, expiry 2027-01-06 04:08:40 UTC. All 8 figure files byte-identical; physical replay receipt unchanged; 0 empirical refits; prior bibliography retained.

Archived empirical marginal process SD (r_sigma) readback:
- full mean 0.350801728224244; 95% CrI [0.260762835923045, 0.44568903513115]; Rhat 0.999997; ESS 16656.66.
- ice mean 0.351125193857993; 95% CrI [0.260753086508039, 0.446892966123818]; Rhat 1.000135; ESS 15419.58.
These separate marginal summaries neither establish equivalence nor held-out predictive skill.

Source verification: LaRue et al. (2024), Proc. R. Soc. B 291:20232067, https://doi.org/10.1098/rspb.2023.2067, https://pmc.ncbi.nlm.nih.gov/articles/PMC10932703/ (CC BY 4.0 article); Dryad published dataset https://doi.org/10.5061/dryad.m63xsj48v, dated 14 Feb 2024. The paper reports camera, ground and aerial counts from MAPPPD. The Dryad README documents the source workbook's vantage field. Our original eligibility does not filter on vantage. Consequently refer to 111 direct adult-count records in the source aerial channel, not 111 proven aerial surveys. No change to model, roster or any estimates. Exact vantage breakdown was not audited. Pinned GitHub input workbooks were used, not an independently hash-verified Dryad edition. Maxar imagery has separate restrictions; no images redistributed. Dataset and code licence-specific clearance remains outstanding.

The archived v0.7 package predates this terminology correction; the repository text is corrected. Do not confuse the original archive with any repackaged revision. No new source observations, biological fits or public release.
