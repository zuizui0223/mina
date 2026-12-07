# Palmer 2019–20 source timestamp/deployment clarification (draft only)

Source article: Veatch et al. (2025), https://doi.org/10.1038/s43247-025-02101-x
Source file: 2019-20_Palmer_penguins.csv in the author's public directory
http://modata.ceoe.udel.edu/public/Antarctica_2020/SWARM_Penguin_CSVs/
Verified file SHA256 31b39cb00e1ecf5b1299bf883bc3db8bf57ab0b38f7c3af5497adbe59ddfc031.

Subject: Time reference and tag deployment identifiers in the Palmer 2019–20 penguin tracking CSV

Dear data providers,

I am investigating whether the observed krill swarm configuration and penguin diving records can be compared at matching locations and times, as a secondary analysis of the public SWARM data.

In the published 2019–20 penguin CSV, I found that interpreting the “Seconds since 01-01-1970” column as standard Unix UTC time gives a timestamp exactly five hours later than the printed “Date” column for every one of the 164,214 rows. The original records have not been shifted or edited.

Could you please clarify:
- Which column represents the actual UTC timestamp? Is the printed Date column in a particular time zone, or was the epoch conversion performed using a local computer time zone?
- Does Tag ID identify a deployment, a bird, or a device reused across birds? If it denotes a reusable device, is a deployment crosswalk available?
- Does a nonmissing Dive Depth value represent an individual dive's maximum depth, a matched TDR sample, or another processed depth statistic?

I will retain the uncertainty and will not estimate biological associations until the relevant source definitions have been resolved. The original study and data providers would be credited.

Thank you very much for your time.

Kind regards,
[Name and affiliation]

Not sent. No personal information submitted. The newer USAP-DC dataset DOI 10.15784/602035 may provide documentation or independent timestamp cross-check, but byte-level equivalence to this public CSV is unverified.
