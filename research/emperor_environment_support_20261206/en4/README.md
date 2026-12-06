# EN4 observation-influence audit: completed, 2026-12-06

All 132 original monthly surface fields for January 2008–December 2018 were
retrieved from the pinned EN4.2.2 g10 Icechunk snapshot. Biological values were
not opened and no response model was fitted.

## Result

| Radius | Sites with native EN4 centres | Sites with valid T/S in at least one month | Sites whose valid T/S support covers at least 80% of their fixed EN4 water-cell domain in all 132 months | Sites with both observation weights >=0.1 over >=80% of this domain in >=106/132 months | Sites meeting this observation criterion in at least 8 complete calendar years |
|---|---:|---:|---:|---:|---:|
| 50 km | 43/50 | 43/50 | 43/50 | 43/50 | 43/50 |
| 100 km | 50/50 | 50/50 | 50/50 | 50/50 | 50/50 |
| 200 km | 50/50 | 50/50 | 50/50 | 50/50 | 50/50 |

At 100 km, 39 sites meet the joint observation-influence criterion in every
month. The other 11 sites have 116–129 supported months of 132; the minimum is
9 complete calendar years. The number of native EN4 water-cell centres per
100-km domain is 3–11 (median 7), with at least five centres at 45 sites.

The seven 50-km domains without any native grid centre are CROZ, HALY, HASW,
ROTS, SNOW, TAYG and THUR. This is a resolution limitation, not a count of
observed ocean conditions. All colonies have a nearest native grid centre
within 80 km, but that centre is masked in all months at ROTS and THUR. Other
original native centres within their 100-km domains remain available; no
nearest-wet replacement is used in the point diagnostic.

| Source `ice_reg` label | Sites | Range of 100-km observation-supported months |
|---|---:|---:|
| Amundsen Sea | 6 | 120–132 |
| Australia | 4 | 132 |
| Bellingshausen Sea | 7 | 129–132 |
| Dronning Maud Land | 5 | 132 |
| East Indian Ocean | 4 | 132 |
| Victoria Oates Land | 8 | 116–132 |
| Weddell Sea | 7 | 121–132 |
| West Indian Ocean | 9 | 132 |

These are source classification labels, not proof of eight independent
ecological replicates. The exact pinned table assigns seven sites to
Bellingshausen Sea and five to Dronning Maud Land, correcting the earlier
chat's 6/6 allocation.

## Decision and limits

The previously encountered EN4 support failures in different sites/calendars
cannot be assumed to apply to these emperor sites in 2008–2018. This direct
screen does **not** support automatic rejection on the basis of low EN4
observation influence. However, EN4 remains an objective analysis on a 1-degree
grid. Its positive observation influence is not a measurement inside the
100-km colony domain. The calculation uses the union of valid EN4 water cells
and does not establish spatial coverage of the true coastal ocean. It cannot
rescue a failed OSI–GLORYS common-mask criterion or establish independence from
GLORYS-assimilated observations. It also does not verify annual emperor survey
support, resolve latent-index uncertainty, or validate a biological response.

## Files and verification

- `site_radius_support.csv`: the 150 colony-radius summaries.
- `monthly_support.csv`: all 19,800 colony-radius-month records.
- `annual_support.csv`: 1,650 calendar-year summaries.
- `nearest_native_support.csv`: 6,600 nearest-centre month checks.
- `native_cell_geometry.csv`: 1,243 selected native centres and fixed water mask.
- `source_metadata.json`, `retrieval_receipts.json`, `result.json`: source pins,
  raw-field hashes, and execution receipt.
- `EN4_PROTOCOL.md`, `SOURCE_AND_USE.md`, `en4_support.py`: frozen scope,
  interpretation, attribution and exact implementation.
- `verify_support.py`, `QA.json`: independent replay using the full original
  latitude rectangle and cosine-latitude areas rather than the selected-cell
  mapping. All 79,200 variable-fraction checks, 6,600 nearest-centre checks and
  150 summary rows passed; maximum fraction difference 4.96e-13 (CSV rounding).

The source-field caches remain outside the repository. Neither source-field
values nor penguin outcomes are included in these results.
