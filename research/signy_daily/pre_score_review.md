# Signy B | Pre-score evidence review, 20 December 2026

The [plan](../signy_behaviour_plan/README.md) stands. No scoring, change of clock, product substitution or manuscript edit. No requests sent.

## Conditional design failure before inference

[Actions run 50559085360](https://github.com/zuizui0223/mina/actions/runs/50559085360) at f9789023ca4041f8620dbcde776617a715b70b04 replicated 109 subsets, 407 pairs, 90 deployments, 89 later dates, 60 cells, 24 blocks and 253 distinct cell-day transitions changing by at least 2 m. Manifest SHA-256 a4c73ed0ad45c164dec92d0c25b8e9a266b0dbea9dd0017ec9baf31e3ac924e3 also matched [run 50559022908](https://github.com/zuizui0223/mina/actions/runs/50559022908).

The frozen model has one indicator per season. A season missing after multiplying deployment and block multiplicities necessarily produces an all-zero column in the weighted design. The support check uses the same sorted ID and later-date block indices, PCG64 seed 20261218, deployment then block draws and 9,999 iterations as model.py. Collapsing to unique deployment × season × block preserves whether any row has positive weight. Only the presence of each season is checked. No response, slope, interval or actual matrix rank was evaluated.

| Season | Draws missing season |
| --- | ---: |
| 2011/12 | 1,054 |
| 2013/14 | 191 |
| 2015/16 | 1 |
| 2018/19 | 3 |

Counts overlap. In total 1,229 draws lost at least one season. At most 8,770/9,999 (87.71%) could be full rank, below the 9,500 required. Even the first season alone forces failure. This is conditional on unchanged supplied dates, wet pairs and deployment IDs. If verified timestamps or a reference field change the support, reconstruct and recheck before scoring. With unchanged support report insufficient bootstrap support. Do not drop a season, change the resampling scheme or relax the threshold to obtain a result.

## Time and product provenance

[GPS v2](https://data.bas.ac.uk/full-record.php?id=GB/NERC/BAS/PDC/02019) and [TDR v2](https://data.bas.ac.uk/full-record.php?id=GB/NERC/BAS/PDC/02020) describe timestamps. The [archive check](https://github.com/zuizui0223/mina/actions/runs/50556593846) found no explicit UTC or GMT declaration in the header notes or common deployment metadata. Its first-column pattern check cannot identify the time basis and some TDR files have DateTime in a later column. Synchronised clocks could share a nonzero offset. Do not assume a conversion.

[GDEX d010049](https://gdex.ucar.edu/datasets/d010049/) identifies GLORYS12V1 from Copernicus. Noon coordinates and matching field names do not establish which [Copernicus release](https://data.marine.copernicus.eu/product/GLOBAL_MULTIYEAR_PHY_001_030/services) supplied these fields. Review documentary provenance or compare all decoded mlotst values, masks, grids and times in the daily subsets against 202311. Keep the supporting record and bind it to the manifest as required by [primary.py](../signy_gdex/primary.py). Do not treat a matching hash from a GDEX rerun as evidence of cross-provider agreement.

## Unsent questions

**[UK Polar Data Centre](https://data.bas.ac.uk/request.php?id=GB/NERC/BAS/PDC/02019) — Time basis of Signy chinstrap v2 records**

Could you confirm whether the published DateTime fields in both GPS (PDC 02019) and TDR (PDC 02020) CSV files for Signy chinstrap penguins are in UTC for 2011/12, 2013/14, 2015/16 and 2018/19? If the basis varies, could you specify the offset by instrument or deployment, and any clock corrections already applied before release? We need to assign dive maxima to UTC days. A citable metadata note or processing reference would be very helpful.

**NCAR GDEX datahelp@ucar.edu — Daily GLORYS12V1 provenance for d010049**

Can you identify the upstream distribution and release of the daily GLORYS12V1 files in d010049 for the four austral summers 2011/12, 2013/14, 2015/16 and 2018/19? We are checking whether daily mlotst values, masks and UTC averaging windows match cmems_mod_glo_phy_my_0.083deg_P1D-m version 202311. Is there an ingestion manifest, version crosswalk or checksum record documenting this and any repacking or replacement of historical files?
