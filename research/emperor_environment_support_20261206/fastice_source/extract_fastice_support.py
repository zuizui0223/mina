#!/usr/bin/env python3
"""Extract native fast-ice classification support using compressed-file tails.

Biological outcomes are never opened. Only the fixed public colony roster is
read. The working projection is verified against actual native lat/lon cells;
it is not asserted to be a datum declaration in the original NetCDF metadata.
"""
from __future__ import annotations
import argparse
import concurrent.futures
import csv
import datetime as dt
import hashlib
import json
import math
import urllib.parse
import urllib.request
from pathlib import Path

import h5py
import numpy as np
import pyproj

from probe_fastice_ranges import RangeFile, BLOCK, attrs


ROOT = Path(__file__).resolve().parent
WORKING_CRS = "+proj=stere +lat_0=-90 +lat_ts=-70 +lon_0=0 +datum=WGS84 +units=m +no_defs"
API = "https://data.aad.gov.au/eds/api/dataset/f88a75e3-257f-4904-99ef-764e5cf9a064"
PER_FILE_CAP = 20_000_000
TOTAL_CAP = 200_000_000


def write_csv(path, records):
    if not records:
        raise ValueError("No records to write")
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def prefetch_blocks(remote, blocks):
    """Bounded parallel prefetch for independent, small coordinate requests."""
    needed = [n for n in sorted(set(blocks)) if not (remote.cache / f"block_{n:08d}.bin").exists()]
    if not needed:
        return
    total_needed = sum(min(BLOCK, remote.size - n * BLOCK) for n in needed)
    if remote.transferred + total_needed > remote.budget:
        raise RuntimeError("Coordinate verification would exceed file transfer cap")
    remote._block(needed[0])  # Acquire the normal, authorized public redirect.
    remaining = needed[1:]
    effective_url = remote._effective_url
    known_etags = {r.get("etag") for r in remote.receipts if r.get("etag")}

    def get(number):
        first = number * BLOCK
        last = min(first + BLOCK, remote.size) - 1
        expected = f"bytes {first}-{last}/{remote.size}"
        req = urllib.request.Request(effective_url, headers={"Range": f"bytes={first}-{last}", "Accept-Encoding": "identity"})
        with urllib.request.urlopen(req, timeout=30) as response:
            if response.status != 206 or response.headers.get("Content-Range") != expected:
                raise RuntimeError("Refused nonconforming coordinate-range response")
            body = response.read(last - first + 2)
            if len(body) != last - first + 1 or response.headers.get("ETag") not in known_etags:
                raise RuntimeError("Coordinate range length or remote version changed")
            receipt = dict(url=remote.url, range=f"bytes={first}-{last}", status=206,
                           content_range=expected, bytes=len(body), sha256=hashlib.sha256(body).hexdigest(),
                           etag=response.headers.get("ETag"), received_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        return number, body, receipt

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(get, number) for number in remaining]
        for future in concurrent.futures.as_completed(futures):
            number, body, receipt = future.result()
            (remote.cache / f"block_{number:08d}.bin").write_bytes(body)
            remote.receipts.append(receipt)
            remote.transferred += len(body)
            remote.receipts_path.write_text(json.dumps(remote.receipts, indent=2) + "\n")


def file_info(year, cache):
    inventory = json.loads((ROOT / "public_file_inventory_raw.json").read_text())
    item = next(i for i in inventory if i["name"] == f"fastice_v2_2/FastIce_70_{year}.nc")
    url = API + "/object/download?prefix=" + urllib.parse.quote(item["name"], safe="")
    folder = cache / ("fastice_range_cache" if year == 2009 else f"fastice_{year}_range_cache")
    return RangeFile(folder, url=url, size=item["size"], budget=PER_FILE_CAP)


def ensure_data_tail(remote):
    with h5py.File(remote, "r") as handle:
        fast = handle["Fast_Ice_Time_series"]
        if fast.dtype != np.dtype("int8") or fast.shape[1:] != (4700, 5625):
            raise ValueError("Unexpected native grid/schema")
        offsets = {name: handle[name].id.get_offset() for name in ("x", "y", "time", "date_alt")}
        offsets["first_label_chunk"] = fast.id.get_chunk_info_by_coord((0, 0, 0)).byte_offset
        start = min(offsets.values())
    if remote.size - start > PER_FILE_CAP:
        raise RuntimeError("Compressed data tail is larger than the authorized cap")
    remote.ensure_bulk(start, remote.size - 1)
    return start


def build_geometry(remote, colonies, radius_km):
    forward = pyproj.Transformer.from_crs(4326, WORKING_CRS, always_xy=True)
    inverse = pyproj.Transformer.from_crs(WORKING_CRS, 4326, always_xy=True)
    geod = pyproj.Geod(ellps="WGS84")
    geometry = []
    with h5py.File(remote, "r") as handle:
        x, y = handle["x"][:], handle["y"][:]
        if not (np.allclose(np.diff(x), 1000, atol=1e-6) and np.allclose(np.diff(y), -1000, atol=1e-6)):
            raise ValueError("Expected monotone native axes were not found")
        coordinate_blocks = set()
        for colony in colonies:
            lon, lat = float(colony["lon"]), float(colony["lat"])
            px, py = forward.transform(lon, lat)
            ix, iy = int(np.argmin(abs(x - px))), int(np.argmin(abs(y - py)))
            if not (x.min() <= px <= x.max() and y.min() <= py <= y.max()):
                raise ValueError(f"Colony outside native grid: {colony['site_id']}")
            geometry.append(dict(colony, row=iy, column=ix))
            for name in ("latitude", "longitude"):
                ds = handle[name]
                first = ds.id.get_offset() + (iy * ds.shape[1] + ix) * ds.dtype.itemsize
                coordinate_blocks.update((first // BLOCK, (first + ds.dtype.itemsize - 1) // BLOCK))
        prefetch_blocks(remote, coordinate_blocks)
        validation, patches = [], {}
        for colony in geometry:
            iy, ix = colony["row"], colony["column"]
            native_lat = float(handle["latitude"][iy, ix])
            native_lon = float(handle["longitude"][iy, ix])
            px, py = forward.transform(native_lon, native_lat)
            error = math.hypot(px - x[ix], py - y[iy])
            _, _, distance = geod.inv(float(colony["lon"]), float(colony["lat"]), native_lon, native_lat)
            if error > 2.0 or distance > 1000:
                raise ValueError(f"Native-coordinate validation failed: {colony['site_id']}")
            validation.append(dict(site_id=colony["site_id"], site_name=colony["site_name"], ice_reg=colony["ice_reg"],
                                   latitude=float(colony["lat"]), longitude=float(colony["lon"]),
                                   native_row_zero_based=iy, native_col_zero_based=ix,
                                   native_center_latitude=native_lat, native_center_longitude=native_lon,
                                   working_projection_error_m=error, colony_to_cell_center_m=distance))
            padding = math.ceil(radius_km * 1.1) + 2
            ys = slice(max(0, iy - padding), min(len(y), iy + padding + 1))
            xs = slice(max(0, ix - padding), min(len(x), ix + padding + 1))
            xx, yy = np.meshgrid(x[xs], y[ys])
            lon_grid, lat_grid = inverse.transform(xx, yy)
            _, _, distances = geod.inv(np.full(xx.shape, float(colony["lon"])),
                                      np.full(xx.shape, float(colony["lat"])), lon_grid, lat_grid)
            mask = distances <= radius_km * 1000
            if not mask.any():
                raise ValueError("No native cell centres inside diagnostic buffer")
            patches[colony["site_id"]] = (ys, xs, mask, iy, ix)
    write_csv(ROOT / "colony_native_grid_validation.csv", validation)
    summary = dict(working_crs=WORKING_CRS, selection_basis="Empirical match to actual native lat/lon, not a declaration inferred from metadata",
                   n_colonies=len(validation), max_projection_error_m=max(v["working_projection_error_m"] for v in validation),
                   max_colony_to_cell_center_m=max(v["colony_to_cell_center_m"] for v in validation),
                   radius_km=radius_km, index_convention="zero-based row Y, column X; native axes used, no image flipping",
                   coordinate_read_cumulative_bytes=remote.transferred,
                   x_axis_sha256=hashlib.sha256(x.tobytes()).hexdigest(),
                   y_axis_sha256=hashlib.sha256(y.tobytes()).hexdigest())
    (ROOT / "geometry_validation_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return x, y, patches, summary


def season_days(start, end, year):
    first, last = dt.datetime(year, 4, 1), dt.datetime(year, 12, 1)
    return max(0, (min(end, last) - max(start, first)).days)


def calendar_features(temporal):
    """One frozen calendar-year covariate, with explicit support/edge diagnostics.

    AAD's reader plots classes >=4 as fast ice. The main feature uses classes
    4--6 and excludes classified land/shelf from the denominator. Class-4-only
    is retained as a boundary-coding diagnostic, not an alternative model.
    Calendar duration weights follow source mosaic start dates, closing the
    last window at the next January 1; the product declares contiguous maps.
    """
    groups = {}
    for row in temporal:
        groups.setdefault((row['site_id'], row['year']), []).append(row)
    results = []
    for (sid, year), rows in sorted(groups.items()):
        rows.sort(key=lambda r: r['window_start'])
        weights = np.array([r['window_days'] for r in rows], dtype=float)
        days = (dt.datetime(year + 1, 1, 1) - dt.datetime(year, 1, 1)).days
        if len(rows) != 24 or weights.sum() != days:
            raise ValueError('Calendar feature requires all 24 contiguous source windows')
        cells = rows[0]['n_buffer_cells']
        if any(r['n_buffer_cells'] != cells for r in rows):
            raise ValueError('Buffer cells changed within year')
        counts = np.array([[r[f'n_class_{c}'] for c in range(7)] for r in rows])
        marine = counts[:, 0] + counts[:, 4:7].sum(axis=1)
        fast = counts[:, 4:7].sum(axis=1)
        classified = counts.sum(axis=1)
        unknown = cells - classified
        usable = marine > 0
        usable_days = float(weights[usable].sum())
        def marine_mean(numerator):
            if usable_days == 0:
                return None
            fraction = np.divide(numerator, marine, out=np.zeros_like(weights), where=usable)
            return float(np.sum(weights * fraction) / usable_days)
        complete = len(rows) == 24 and bool(np.all(usable)) and bool(np.all(unknown == 0))
        results.append(dict(
            site_id=sid, year=year, ice_reg=rows[0]['ice_reg'],
            fastice_fraction=marine_mean(fast), support_complete=int(complete),
            n_time_steps=len(rows), radius_km=rows[0]['radius_km'], n_buffer_cells=cells,
            calendar_days=days, valid_time_fraction=usable_days / days,
            valid_space_time_fraction=float(np.sum(weights * classified) / (days * cells)),
            marine_space_time_fraction=float(np.sum(weights * marine) / (days * cells)),
            land_or_shelf_fraction=float(np.sum(weights * counts[:, 1:4].sum(axis=1)) / (days * cells)),
            min_marine_cells=int(marine.min()), max_marine_cells=int(marine.max()),
            n_windows_without_marine_support=int((~usable).sum()),
            n_windows_with_unrecognized_cells=int((unknown > 0).sum()),
            fastice_core4_fraction_diagnostic=marine_mean(counts[:, 4]),
            manual_edge5_fraction_diagnostic=marine_mean(counts[:, 5]),
            auto_edge6_fraction_diagnostic=marine_mean(counts[:, 6]),
            nearest_cell_fastice_fraction_diagnostic=float(np.sum(weights * np.isin(
                [r['nearest_cell_class'] for r in rows], [4, 5, 6])) / days),
            geometry_verified=1))
    return results


def extract_year(year, cache, colonies, x_ref, y_ref, patches, radius_km):
    remote = file_info(year, cache)
    tail_start = ensure_data_tail(remote)
    temporal, annual = [], []
    with h5py.File(remote, "r", rdcc_nbytes=64 * 1024 * 1024) as handle:
        x, y = handle["x"][:], handle["y"][:]
        if not (np.array_equal(x, x_ref) and np.array_equal(y, y_ref)):
            raise ValueError("Native axes differ across annual files; geometry must be reverified")
        t = handle["time"][:]
        t_attrs = attrs(handle["time"])
        if t_attrs.get("units") != "days since 2000-1-1 0:0:0" or t_attrs.get("calendar") != "proleptic_gregorian":
            raise ValueError("Unexpected time units/calendar")
        dates = [dt.datetime(2000, 1, 1) + dt.timedelta(days=int(n)) for n in t]
        alternative = handle["date_alt"][:].tolist()
        if len(dates) != 24 or dates[0] != dt.datetime(year, 1, 1) or any(d.year != year for d in dates):
            raise ValueError("Expected complete calendar year was not present")
        if [int(d.strftime("%Y%m%d")) for d in dates] != alternative:
            raise ValueError("Source time variables disagree")
        ends = dates[1:] + [dt.datetime(year + 1, 1, 1)]
        weights = np.array([season_days(start, end, year) for start, end in zip(dates, ends)], dtype=float)
        season_total = (dt.datetime(year, 12, 1) - dt.datetime(year, 4, 1)).days
        if weights.sum() != season_total:
            raise ValueError("April-November period is not completely covered by source intervals")
        fast = handle["Fast_Ice_Time_series"]
        for colony in colonies:
            sid = colony["site_id"]
            ys, xs, mask, iy, ix = patches[sid]
            native = fast[:, ys, xs]
            selected = native[:, mask]
            n_pixels = selected.shape[1]
            counts = np.stack([(selected == code).sum(axis=1) for code in range(7)], axis=1)
            classified = counts.sum(axis=1)
            land = counts[:, 1:4].sum(axis=1)
            fast_counts = counts[:, 4:7].sum(axis=1)
            marine = counts[:, 0] + fast_counts
            unknown = n_pixels - classified
            centre = native[:, iy - ys.start, ix - xs.start]
            for i, (start, end) in enumerate(zip(dates, ends)):
                row = dict(site_id=sid, ice_reg=colony["ice_reg"], year=year,
                           window_start=start.strftime("%Y-%m-%d"), window_end_exclusive=end.strftime("%Y-%m-%d"),
                           window_days=(end-start).days,
                           overlap_days_april_november=int(weights[i]), radius_km=radius_km,
                           n_buffer_cells=n_pixels, nearest_cell_class=int(centre[i]),
                           n_classified_cells=int(classified[i]), n_marine_cells=int(marine[i]),
                           n_fastice_cells=int(fast_counts[i]), n_land_or_shelf_cells=int(land[i]),
                           n_unrecognized_or_fill_cells=int(unknown[i]))
                for code in range(7): row[f"n_class_{code}"] = int(counts[i, code])
                temporal.append(row)
            eligible_days = weights[marine > 0].sum()
            marine_fraction = np.divide(fast_counts, marine, out=np.zeros_like(weights), where=marine > 0)
            annual.append(dict(site_id=sid, site_name=colony["site_name"], ice_reg=colony["ice_reg"],
                               year=year, radius_km=radius_km, n_buffer_cells=n_pixels,
                               n_windows_overlapping_april_november=int((weights > 0).sum()),
                               source_season_days=season_total,
                               classified_cell_day_fraction=float(np.sum(weights * classified) / (season_total * n_pixels)),
                               marine_supported_day_fraction=float(eligible_days / season_total),
                               land_or_shelf_cell_day_fraction=float(np.sum(weights * land) / (season_total * n_pixels)),
                               fastice_persistence_marine=float(np.sum(weights * marine_fraction) / eligible_days) if eligible_days > 0 else None,
                               fastice_persistence_all_buffer=float(np.sum(weights * fast_counts) / (season_total * n_pixels)),
                               n_season_windows_with_unrecognized_cells=int(((unknown > 0) & (weights > 0)).sum()),
                               nearest_cell_fastice_day_fraction=float(np.sum(weights * np.isin(centre, [4, 5, 6])) / season_total)))
        data_metadata = dict(global_attributes=attrs(handle), labels=dict(shape=list(fast.shape), dtype=str(fast.dtype),
                            chunks=list(fast.chunks), native_fill=int(fast.fillvalue), attributes=attrs(fast)),
                            time_attributes=t_attrs, dates=[d.strftime("%Y-%m-%d") for d in dates])
    year_dir = ROOT / "yearly"
    year_dir.mkdir(exist_ok=True)
    write_csv(year_dir / f"colony_time_support_{year}.csv", temporal)
    write_csv(year_dir / f"colony_annual_support_{year}.csv", annual)
    receipt = dict(year=year, url=remote.url, source_file_bytes=remote.size, compressed_tail_start=tail_start,
                   compressed_tail_bytes=remote.size-tail_start, cumulative_transfer_bytes=remote.transferred,
                   n_requests=len(remote.receipts), metadata=data_metadata, http_range_receipts=remote.receipts,
                   n_colonies=len(annual), any_unknown_labels=any(r["n_season_windows_with_unrecognized_cells"] > 0 for r in annual))
    (year_dir / f"source_receipt_{year}.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({k: receipt[k] for k in ["year", "n_colonies", "cumulative_transfer_bytes", "any_unknown_labels"]}), flush=True)
    return temporal, annual, receipt


def run(cache, roster, years, radius_km, workers):
    with roster.open(newline="", encoding="utf-8") as source:
        colonies = list(csv.DictReader(source))
    if len(colonies) != 50 or len({r["site_id"] for r in colonies}) != 50:
        raise ValueError("Unexpected colony roster")
    remote = file_info(2009, cache)
    ensure_data_tail(remote)
    x, y, patches, geometry = build_geometry(remote, colonies, radius_km)
    remote.close()
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(extract_year, year, cache, colonies, x, y, patches, radius_km) for year in years]
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
    temporal = sorted([r for res in results for r in res[0]], key=lambda r: (r["site_id"], r["year"], r["window_start"]))
    annual = sorted([r for res in results for r in res[1]], key=lambda r: (r["site_id"], r["year"]))
    receipts = sorted([res[2] for res in results], key=lambda r: r["year"])
    total_transfer = sum(r["cumulative_transfer_bytes"] for r in receipts)
    if total_transfer > TOTAL_CAP:
        raise RuntimeError("Total authorized transfer cap exceeded")
    write_csv(ROOT / "colony_time_fastice_support.csv", temporal)
    write_csv(ROOT / "colony_annual_fastice_support.csv", annual)
    calendar = calendar_features(temporal)
    write_csv(ROOT / "colony_calendar_fastice_features.csv", calendar)
    summary = dict(years=years, n_colonies=50, n_colony_years=len(annual), n_colony_time_windows=len(temporal),
                   radius_km=radius_km, geometry=geometry, total_transferred_bytes=total_transfer,
                   transfer_cap_bytes=TOTAL_CAP, n_colony_years_with_80percent_classified_days=sum(r["classified_cell_day_fraction"] >= .8 for r in annual),
                   n_colony_years_with_80percent_marine_temporal_support=sum(r["marine_supported_day_fraction"] >= .8 for r in annual),
                   n_colony_years_with_unknown_labels=sum(r["n_season_windows_with_unrecognized_cells"] > 0 for r in annual),
                   n_calendar_colony_years_complete=sum(r['support_complete'] for r in calendar),
                   calendar_metric='Duration-weighted mean native-grid fraction of fast ice (classes4--6) among marine cells (classes0,4--6) within fixed3km geodesic buffer; classified land and shelf excluded. No area weighting across the few native cells.',
                   calendar_support_rule='support_complete=1 only with24 source windows, all buffer cell labels recognized, at least1 marine cell in every window, and geometry verified; land/shelf-only windows are not treated as missing observations or zero marine fast ice.',
                   calendar_time_convention='Source time is mosaic start. End is next start, with final end January1 of next year, following continuous24-map/year description. This weights longer final-year windows explicitly; no daily breakup is inferred.',
                   missing_value_policy="0 is observed pack ice/ocean, not missing; 1–3 are land/island/ice shelf; 4–6 are fast ice/edges. Only unrecognized values including native -127 fill are missing. Nonstandard FillValue=0 attribute is not applied.",
                   scope="Source support and diagnostic 3-km local persistence only. No biological response values opened and no effect or association fitted.",
                   limitations="Public colony coordinates are approximate and static. A zero marine-supported day fraction can reflect coordinate or habitat mismatch. Breakup day is not directly observed; source values are 15/20-day mosaics, not daily ice states.")
    (ROOT / "fastice_extraction_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--roster", type=Path, required=True)
    parser.add_argument("--years", type=int, nargs="+", default=[2009])
    parser.add_argument("--radius-km", type=float, default=3)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if any(year < 2009 or year > 2017 for year in args.years) or len(set(args.years)) != len(args.years):
        raise SystemExit("Only distinct full years 2009–2017 are authorized by this extractor")
    run(args.cache, args.roster, args.years, args.radius_km, args.workers)
