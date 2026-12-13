# Figure 5: archived-input replay and source attribution (13 December 2026)

Scope: two-anchor 13-model direction/empirical Signy envelope diagnostic only. No new ecological estimand. The frozen archived-input scorer and the executed figure renderer are byte-identical to the local tested files. Original results and original manuscript versions preserved.

## Exact archived inputs

Obtain these ZIP files under the names below. The IDs refer to GitHub Actions artifacts in zuizui0223/mina. They are temporary, access-controlled by GitHub and not a permanent public data archive. Do not bypass permissions. If any artifact is unavailable or expired, stop; reconstruct from the original source workflow and verify content equivalence before proceeding. Do not substitute another CMIP6 member. The scorer verifies complete ZIP and internal member SHA256 values.

| Filename | Artifact ID | SHA256 |
|---|---:|---|
|original_surface_geometry.zip|15691847824|8d92c9a1a63f979853906767124fc18663396afbc9de963fc0805f7cae7d20fc|
|signy-adpe.zip|16634859217|f25dd2c3ecdaadd17fdcfe50f66d4436cad3b4c9b42701597ced5af6121aad4d|
|signy-chpe.zip|16635116988|f13f573448e432b785b9b1bcd1acb7638b8996726437047b87a19ccc655f8b6e|
|signy-gepe.zip|16635105664|1d4b26de9f86b41c604f6ace1d5362b856cf0af7413223bba2b561ca38ad3fc4|
|vertical-local-FGOALS-g3.zip|16645914593|aff70b0d9258c9d27548a7b375041e9849513163b02f4bb61e46fe661baabbcd|
|vertical-local-MPI-ESM1-2-LR.zip|16647151265|75d14e4b674e7a28413453f02aa6b5812948ef5f1709bae40549e28e09523ca4|
|vertical-local-CIESM.zip|16646074936|3e83df13a776f466b86b3de71aead1fc950992282c77c740d74c13115abe93a3|
|vertical-local-BCC-CSM2-MR.zip|16610557409|526ac7ef416b93147a773162b8d4c1fa178bcc7d93bd30e263253827304a3b41|
|vertical-local-CESM2.zip|16610329323|c0bb49ba61201e8bb288a1da2e3b93c26d0b483e23239e3047770c0175f50e69|
|vertical-local-EC-Earth3.zip|16610164219|1bfc3414410b2790a29729c1af20c6bce66c8f5b1d860574f080dea071abc645|
|vertical-local-EC-Earth3-Veg-LR.zip|16610462532|4e66c0c56d52739d2c19b92473b8a18e11a397ae67c049325207b5e164d04957|
|vertical-local-MRI-ESM2-0.zip|16610448887|f6ebfc48a654a932093332a9decd64afe351bef0390eb976fd179c74bbd7f947|
|vertical-local-CanESM5.zip|16633211685|3b00638aad56639c0e8e8e0f26af5169cf261a0e2efaa220121f031406128137|
|vertical-local-CanESM5-CanOE.zip|16633076967|d69547f825fb59e6f9e90d10918fece7d4435e06021aa6dd036fa3b062893fca|
|vertical-local-CESM2-WACCM.zip|16632867151|03a8439d49e705686e242c42f1879e724133f7ac3f098791f6174b95aad6a479|
|vertical-local-CMCC-CM2-SR5.zip|16633407283|177e918ef97b77e6b6c8617bf7e0c9d33c0ad291a1e53a34926914a09912fbe0|
|vertical-local-HadGEM3-GC31-LL.zip|16633592075|5fd68bf02e508c05115b44437529335bb3dd7e7b6d86118a8ec825e80a76717c|

Example with authenticated gh CLI and repository access (the command retrieves the original ZIP; gh run download may instead unpack the archive):
```sh
gh api repos/zuizui0223/mina/actions/artifacts/15691847824/zip > original_surface_geometry.zip
```

Run from a writable copy of this directory. Environment actually used: Python 3.13.5, numpy 2.3.5, pandas 2.2.3, scipy 1.17.0, pyproj 3.7.2, matplotlib 3.10.8.
```sh
python -m pip install numpy==2.3.5 pandas==2.2.3 scipy==1.17.0 pyproj==3.7.2 matplotlib==3.10.8
python score.py /absolute/path/to/archives
python render_fig5.py /absolute/path/to/archives
```

The scorer replays 208 physical, 1872 species, 26 support and 2944 cap-curve rows. All rows and floating values compared exactly to the prior companion CSVs on this environment. Checks count 63257. Expected output SHA256:
```
a33e1a9467a323be782bff1c17d3066e3489b630378a65e7f0fa833b77187a08  physical.csv
813e7338ccaf050b086969b28c96837d53e16e96641c3bf48c8a2e21d970f3fa  species.csv
81f1ad5091effb59bc54849ba2365d6834799c73c787720345ac6012e13b1f7c  support.csv
43496c1b0cb4a34587a0291f220514d5abbc12aa7263a4262c022d66dbe7be3d  cap_curve.csv
139d40d9fd070462f45961b6ade8f1ccbeee10f005d8e3a537d5849cc11dbacd  qa.json
3b4b7cf04570ed90b86f7498250eced2ae065dca0d07a182ab81f955590a3f92  figure5_depth_summary.csv
f69117e527ba4e006f33217807eae0425e6490e8967931080f4a8a577edc6333  figure5_physical.csv
fbb021e25011a37345f4378dea30bab5b3859bb708a0d9a38932b695977e6e22  figure5_species.csv
```
Numerically identical output may serialize differently under another software version. Figure graphics are PNG 450 dpi (3262 x 3735) and SVG with editable text, visually inspected after fixing label/legend overlap. Figures are rendered locally, not committed as binary files. The renderer consumes only derived archive data, never live downloads. Figure's circles are individual GCM outputs and diamonds are equal-model means, not uncertainty estimates. The unclipped q95 panel shows median, interquartile and 5th–95th percentiles across deployments; unusually deep Adélie values are retained rather than silently removed, and sensor-artifact sensitivity remains in EXTERNAL_DEPTH_RESULT.md. The analysis uses a 100 m cap, not an estimate of physiological diving limits.

## Verified Signy TDR data terms

Official UK Polar Data Centre records checked 13 December 2026. Each has no access constraints and is supplied under Open Government Licence v3.0; attribution required. These TDR datasets are distinct from the GPS datasets. Cite the data and preserve attribution in derived releases.

- Ratcliffe, N., Manco, F., & Manthorpe, S. J. (2025). TDR tracks of Adelie penguins at Signy Island, South Orkneys Islands, 2011–2016 (Version 1.0) [Data set]. NERC EDS UK Polar Data Centre. https://doi.org/10.5285/bf62d713-93e5-487f-acba-1ec2da35c7e1 — official record https://data.bas.ac.uk/full-record.php?id=GB%2FNERC%2FBAS%2FPDC%2F02018
- Trathan, P. N., Lowther, A., Manco, F., Ratcliffe, N., & Manthorpe, S. J. (2025). TDR tracks of chinstrap penguins at the South Orkneys Islands, 2011–2019 (Version 2.0) [Data set]. NERC EDS UK Polar Data Centre. https://doi.org/10.5285/da13e049-be2b-4345-bbdd-ab960cb24731 — official record https://data.bas.ac.uk/full-record.php?id=GB%2FNERC%2FBAS%2FPDC%2F02020
- Ratcliffe, N., Manco, F., & Manthorpe, S. J. (2025). TDR tracks gentoo penguins at Signy Island, South Orkneys Islands, 2011–2016 (Version 1.0) [Data set]. NERC EDS UK Polar Data Centre. https://doi.org/10.5285/ff0cbcb7-bdad-4d03-bdf2-a54c54d67d9f — official record https://data.bas.ac.uk/full-record.php?id=GB%2FNERC%2FBAS%2FPDC%2F02024

Contains public sector information licensed under the Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). No endorsement implied. No raw or identifiable telemetry redistributed by this commit. This review covers the three specified TDR records only; the original GPS, RAATD, SWARM, CMIP6 model/member terms, underlying geometry, other data sources, formal repository licensing, permanent public reproduction, and manuscript overlap still require a complete audit before submission. Full raw-source replay was not performed.
