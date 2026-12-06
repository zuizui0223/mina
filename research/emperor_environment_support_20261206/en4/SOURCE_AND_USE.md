# EN4 source, attribution and interpretation

## Source identity

This diagnostic uses EN.4.2.2, g10 bias-correction family, via the public NOC
Icechunk mirror at snapshot `H814RNXYPFAQAESQAH00`. The complete endpoint, grid,
variable metadata, exact source-colony commit, code/protocol digests and monthly
field digests are recorded in `source_metadata.json` and
`retrieval_receipts.json`. The original Met Office format uses `temperature` and
`salinity` names; the hosted dataset exposes `thetao` and `so`. Temperature is
converted from kelvin to Celsius. The uppermost layer is 5.021589756 m, not a
skin-SST observation.

Original source reference: Good, S. A., Martin, M. J., and Rayner, N. A. (2013).
EN4: Quality controlled ocean temperature and salinity profiles and monthly
objective analyses with uncertainty estimates. *Journal of Geophysical
Research: Oceans*. https://doi.org/10.1002/2013JC009067

Provider documentation inspected on 2026-12-06:

- [EN.4.2.2 analysis-file format](https://www.metoffice.gov.uk/hadobs/en4/en4-2-2-analysis-file-format.html).
- [EN4 FAQ](https://www.metoffice.gov.uk/hadobs/en4/FAQ.html).
- [Exact edition and correction families](https://www.metoffice.gov.uk/hadobs/en4/download-en4-2-2.html).
- [Terms, attribution and bias-correction references](https://www.metoffice.gov.uk/hadobs/en4/terms_and_conditions.html).

EN.4.2.2 data were obtained through the NOC mirror of
https://www.metoffice.gov.uk/hadobs/en4/ and are © British Crown Copyright, Met
Office, provided under a Non-Commercial Government Licence. Preserve provider
and host acknowledgments and the g10 correction references for subsequent
scientific use. This repository contains support summaries and geometry, not
the native environmental fields or profiles.

## What the support summaries measure

The product's observation-influence field expresses the contribution of
observations relative to the persistence background in the objective analysis.
Values near one indicate stronger observation influence; values near zero
indicate greater background influence. Values above one can occur because of
the analysis procedure. The fixed threshold of 0.1 is inherited from this
project's previous diagnostic; the provider does not certify it as a universal
quality threshold.

The provider discourages trend analysis where observation weights are low and
explains that long-term absence of observations leads the analysis back toward
its 1971–2000 climatology. Positive influence need not come from a measured
profile inside a particular colony's 100-km domain. The present calculation does
not identify original instruments, exact profile locations, or independent
observations relative to GLORYS assimilation.

The reported 80% spatial fraction uses nominal area of native EN4 grid cells
whose centres lie in a radius, restricted to a fixed union of cells with valid T
and S in at least one of the 132 months. It is not 80% of the exact coastal ocean
polygon. Land masks and spatial smoothing differ between EN4 and GLORYS. The
nearest-centre check deliberately does not select another wet cell when the
nearest native centre is masked.

## Reproduction

Run `en4_support.py --cache PATH_OUTSIDE_REPOSITORY --out THIS_DIRECTORY` with
Python, numpy, pandas, scipy, pyproj, xarray, Icechunk and zarr 3. Exact snapshot
and month list are fixed in the script. The implementation was executed with
Icechunk 2.4.1, xarray 2026.12.0, zarr 3.4.2, numpy 2.3.5 and pandas 2.2.3.
The cache makes the support calculation repeatable without fetching the same
monthly fields again. No biological outcome endpoint is retrieved or fitted.
