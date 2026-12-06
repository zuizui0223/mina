# Original fast-ice source: bounded retrieval and local support audit

## Result

The original public AADC version 2.2 product was retrieved for the full calendar
years 2009–2017 using verified HTTP byte ranges. The extracted panel contains
50 colonies × 9 years × 24 source windows = **10,800 colony-windows**. All selected
native cells have recognized surface classes. This is completeness of the
classified product, **not a count of independent cloud-free observations**.

The fixed calendar-year marine-domain rule is satisfied for 435 of 450
colony-years and for all nine years at 46 of 50 colonies. Combining this with the
already audited ≥8 actual biological observation years and the fixed 100 km
ocean-product screen retains **27 colonies in all eight source ice regions**.
JASN, LAZA and STCB are removed from the previous 30-colony candidate set because
their fixed 3 km buffer has no marine cells in one or more source windows. No
response values were opened to make these choices; no missing index was imputed.

| Colony | Years with incomplete marine-domain support | Complete years / 9 |
|---|---|---:|
| Jason (JASN) | 2009, 2012–2015 | 4 |
| Lazarev (LAZA) | 2009–2014 | 3 |
| Mertz Glacier (MERT) | 2009, 2010 | 7 |
| Stancomb (STCB) | 2012, 2013 | 7 |

MERT already fails the ≥8 actual observation-year rule. The other 46 colonies
have complete fast-ice product support under the fixed definition. These
numbers are data-support results, not estimates of population effects or power.

## Model input and frozen definition

`colony_calendar_fastice_features.csv` is the model interface. Its keys are
`site_id` and `year`. The single primary covariate is `fastice_fraction`.

For each of the source mosaic windows, count the native cell centres within
3 km geodesic distance of the fixed public colony coordinate. Divide the number
of cells classified as fast ice (4, 5 or 6) by the number of marine cells
(0, 4, 5 or 6). The calendar-year feature is the duration-weighted mean of these
window fractions over windows with a marine domain. It is a fraction of native
grid cells, with equal weights within the small buffer; it is not an exact
square-kilometre area or a daily breakup measurement.

| Field | Meaning |
|---|---|
| `fastice_fraction` | The one primary calendar-year covariate defined above; empty if no marine-supported window exists |
| `support_complete` | 1 only when all 24 windows are present, every local label is recognized, every window has ≥1 marine cell, and geometry is verified |
| `n_time_steps` | 24 source mosaic windows |
| `valid_time_fraction` | Fraction of calendar duration with ≥1 local marine cell |
| `valid_space_time_fraction` | Recognized classified cell-days divided by all buffer cell-days |
| `marine_space_time_fraction` | Marine cell-days divided by all buffer cell-days |
| `land_or_shelf_fraction` | Classified land, island or ice-shelf cell-days divided by all buffer cell-days |
| `min_marine_cells`, `max_marine_cells` | Local spatial-domain size across source windows |
| `*_diagnostic` | Core-only class 4, manual edge, automatic edge and nearest-cell checks; not additional primary models |

The strict support flag does not depend on an optimized coverage threshold.
Land/shelf-only windows are recognized classifications but provide no marine
denominator. Their local marine fraction must not be replaced by zero.

The source time variables explicitly represent mosaic **start** dates. Interval
ends are the next start, with the last interval closed at January 1 of the next
year, using the source's contiguous 24-map/year description. There are 23
15-day intervals and a final 20-day interval in ordinary years; the final
interval is 21 days in 2012 and 2016 under this explicit calendar-continuity
convention. The file has no CF time-bounds variable. This convention is recorded
so it cannot silently be interpreted as observed daily states.

The annualization is a fixed adaptation for this study. Fraser et al. (2021)
define persistence using the fraction of a time series covered by fast ice;
the public emperor habitat-study methods use a 3 km colony buffer. Neither
source supplies this exact annual marine-buffer index. The definition, inputs,
interpretation and limitations are frozen in `calendar_metric_protocol.json`.
The existing April–November extraction remains a source-support diagnostic in
`colony_annual_fastice_support.csv`; it is not the primary annual model input.

## Surface labels and uncertainty

The native and official AAD reader definitions agree:

| Code | Surface |
|---:|---|
| 0 | Pack ice or ocean: observed absence of fast ice, **not missing** |
| 1 | Continent |
| 2 | Islands |
| 3 | Ice shelf |
| 4 | Fast-ice interior |
| 5 | Manually delineated fast-ice edge |
| 6 | Automatically delineated fast-ice edge |

The official reader example uses `>= 4` to display fast ice. This supports
including 4–6 in the primary binary feature. Core-only class 4 and separate
edge fractions are retained as diagnostics of boundary coding. They are not
confidence limits or a calibrated uncertainty distribution.

The HDF5 native int8 fill value is −127. A nonstandard `FillValue=0` attribute
also appears in the file. Applying that attribute as a missing-value mask would
incorrectly erase observed ocean/pack ice. Only unrecognized labels, including
−127 if present, count as missing here; none occurred in the extracted patches.

**The source's manual-edge position uncertainty is approximately 5.48 pixels,
which exceeds a 3 km buffer on this 1 km grid.** The source also explains that
manual delineation can use adjacent time windows when clouds prevent a clear
view, and that some persistent fast ice may be misclassified as ice shelf.
Complete classified coverage therefore does not establish fine-scale substrate
accuracy. There is no per-colony, per-year calibrated error covariance in these
files. The proposed covariate is a coarse local environment adjustment for a
lagged index association; it cannot support an exact breakup date, a direct
breeding-substrate interpretation or an unqualified causal effect.

The zero-domain locations are not evidence by themselves of erroneous colony
coordinates. LAZA changes from all ice shelf in 2009–2013 to a partly marine
buffer, and MERT changes from all shelf in 2009 to marine support in subsequent
years. The product updates ice-shelf masks over time. Approximate static colony
coordinates, annual colony movement, changing shelf fronts and classification
error remain possible explanations. No coordinate shift or radius reselection
was used to rescue a failed site.

## Geometry and bounded access

Each full annual file is approximately 431 MB, dominated by contiguous latitude,
longitude and area arrays. The useful compressed labels and x/y/time arrays are
near the end of the file. For 2009, bytes 423012133–431228725 contain these
datasets and trailing metadata; the span is 8,216,593 bytes. HTTP Range responses
were required to be status 206 with exact `Content-Range`, length and a stable
ETag. A response with status 200 was refused before reading a full body.

The nine years, metadata and selected native-coordinate verification required
**82,862,761 body bytes** across 152 verified ranges, below the 200 MB total and
20 MB per-file caps. No full annual file or large coordinate array was fetched.
Raw binary ranges remain outside the repository. Public resolver URLs, ETags,
byte offsets and per-range SHA-256 hashes are preserved in `yearly/` receipts;
temporary signed redirect URLs are never persisted.

Native x/y centres, not a rounded raster extent, determine the cell indices.
The AAD R reader documents a Hughes ellipsoid, but its transform differed from
actual file coordinates by up to approximately 80 m at a five-point check. A
WGS84 polar-stereographic transform (`lat_0=-90`, `lat_ts=-70`, `lon_0=0`) matched
the actual native latitude/longitude arrays within float32 precision. It is used
as an **empirically validated working transform**, not asserted to be a datum
declaration in the original file.

All 50 selected native central cells were checked against the source latitude
and longitude arrays. Maximum projected discrepancy is 0.4354 m; maximum
colony-coordinate to native-cell-centre distance is 631.4 m. The exact native
x/y arrays were identical in all nine annual files. The validation table and
projection diagnostics are retained. This removes an indexing/projection
ambiguity; it does not remove the much larger source classification uncertainty.

The downloaded README's references to 70° N and “unreleased” are stale: the
actual annual-file metadata and publication specify `lat_ts=-70`, and the current
public distribution serves the files successfully under CC BY 4.0.

## Reproduction and verification

`extract_fastice_support.py` uses h5py, numpy and pyproj. It reads only the fixed
colony roster and environmental source files. Provide an external cache and the
pinned source roster:

```sh
python extract_fastice_support.py \
  --cache /path/to/external/cache \
  --roster /path/to/colony_attributes.csv \
  --years 2009 2010 2011 2012 2013 2014 2015 2016 2017 \
  --workers 3
python verify_fastice_support.py --cache /path/to/external/cache
```

`verify_fastice_support.py` uses the standard library to independently recompute
all 450 calendar aggregates from class counts, check contiguous dates and all
10,800 windows, verify the 50 native-coordinate checks, and validate the bytes
and SHA-256 of every downloaded range. It also creates per-colony and per-region
support tables and the combined metadata-only gate. It completed with PASS.
Synthetic boundary checks confirm that all-ocean is a valid zero, all-land and
native fill are not zero marine fast ice, land is removed from the denominator,
and edge-only classifications are included but distinct from core class 4.

`verification_report.json` records source-object receipts and hashes for the
frozen protocol, scripts and principal output files. The parent observation
audit separately pins the biological source roster to Git commit
`13f71112da43c1fd082273677757b41c550457ed` and does not treat latent filled years as
actual observations.

## Primary sources

- [Original AADC record, DOI 10.26179/5d267d1ceb60c](https://data.aad.gov.au/metadata/records/AAS_4116_Fraser_fastice_circumantarctic)
- [Public AADC file distribution](https://data.aad.gov.au/dataset/f88a75e3-257f-4904-99ef-764e5cf9a064)
- [Fraser et al. 2020: source methods and uncertainty](https://essd.copernicus.org/articles/12/2987/2020/)
- [Fraser et al. 2021: persistence and ice-region definitions](https://tc.copernicus.org/articles/15/5061/2021/)
- [Official AAD reader: surface classes and `>=4` example](https://australianantarcticdivision.github.io/raadtools/reference/readfastice.html)
- [Emperor habitat data methods: 3 km buffer](https://datadryad.org/dataset/doi:10.5061/dryad.tmpg4f547)
