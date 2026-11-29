"""Re-extract V26d/V27 marine climatologies directly at reference and control coordinates."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

ICE_PINS = "58c9bacc331b8aefb35027ee248a09076cf96e4f71f681543444da1850347bd8"
ICE_ARCHIVE = "9007f1d426d9fe2914782f7044d46fda8ec2f44c7ba6cac6cb55079e4de52f73"
STORE = ("https://s3.waw3-1.cloudferro.com/mdl-arco-time-025/arco/GLOBAL_MULTIYEAR_PHY_001_030/"
         "cmems_mod_glo_phy_my_0.083deg_P1M-m_202311/timeChunked.zarr")
MONTHS = [(year, month) for year in range(1995, 2015) for month in (8, 9, 10, 11)]
BASELINE = (1993, 9)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def member(archive, digest, name):
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != digest:
            raise ValueError(f"Artifact digest mismatch: {archive}")
    with zipfile.ZipFile(archive) as z:
        names = [item for item in z.namelist() if Path(item).name == name]
        if len(names) != 1:
            raise ValueError(f"Expected one {name} in {archive}")
        return z.read(names[0])


def save_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def read_sites(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        sites = list(csv.DictReader(f))
    ids = [s["site_id"] for s in sites]
    if not ids or len(set(ids)) != len(ids) or any(not x.strip() for x in ids):
        raise ValueError("Expected at least one site, with nonempty unique site_ids")
    for s in sites:
        s["lat"], s["lon"] = float(s["lat"]), float(s["lon"])
        if not (-90 <= s["lat"] < 0 and -180 <= s["lon"] <= 180):
            raise ValueError(f"Invalid southern hemisphere coordinates {s}")
    return sites


def get_ice(key, pin, cache):
    y, m = key
    name = f"ice_conc_sh_ease2-250_cdr-v3p1_{y:04d}{m:02d}.nc"
    url = ("https://thredds.met.no/thredds/fileServer/osisaf/met.no/reprocessed/ice/"
           f"conc_450a1_files/monthly/{y}/{name}")
    if pin["publisher_url"] != url:
        raise ValueError(f"Unexpected publisher URL {key}")
    path = cache / name
    receipt = {"year": y, "month": m, "expected_sha256": pin["sha256"], "attempts": []}
    if path.exists() and sha256(path.read_bytes()) == pin["sha256"]:
        return path, dict(receipt, verified=True, route="verified_cache")
    ftp = f"ftp://osisaf.met.no/reprocessed/ice/conc/v3p1/monthly/{y}/{name}"
    for source in (url, ftp, url):
        try:
            req = urllib.request.Request(source, headers={"User-Agent": "mina-OSI-source-audit/1.0"})
            with urllib.request.urlopen(req, timeout=30) as remote:
                raw = remote.read(25_000_001)
            if len(raw) > 25_000_000 or sha256(raw) != pin["sha256"]:
                raise ValueError("Original source size or hash mismatch")
            temp = path.with_suffix(".part")
            temp.write_bytes(raw)
            temp.replace(path)
            return path, dict(receipt, verified=True, route=source, bytes=len(raw))
        except (OSError, ValueError) as exc:
            receipt["attempts"].append({"route": source, "error": str(exc)[:320]})
            time.sleep(1)
    return None, dict(receipt, verified=False)


def native_ice(path, pin):
    import xarray as xr

    with xr.open_dataset(path) as ds:
        if str(ds.attrs["product_version"]) != "3.1":
            raise ValueError("Unexpected OSI product version")
        lat = ds.lat.values.reshape(-1)
        lon = ds.lon.values.reshape(-1)
        flag = ds.status_flag.values[0].reshape(-1)
        sic = ds.ice_conc.values[0].reshape(-1)
        attrs = ds.status_flag.attrs
        meanings = str(attrs.get("flag_meanings", "")).split()
        masks = np.asarray(attrs.get("flag_masks", []), dtype=int).reshape(-1).tolist()
    grid = sha256(np.ascontiguousarray(np.column_stack((lat, lon))).tobytes())
    if grid != pin["native_grid_geo_sha256"] or len(lat) != 432 * 432:
        raise ValueError("Unexpected OSI native grid")
    flags = np.where(np.isfinite(flag), flag, 32767).astype(np.int64)
    valid = (np.isfinite(sic) & np.isfinite(flag) & ((flags & 3) == 0)
             & (sic >= 0) & (sic <= 100))
    return lat, lon, sic, valid, flags, {"meanings": meanings, "masks": masks, "grid_sha256": grid}


def frozen_ice_pixels(sites, lat, lon, valid, geod):
    from scipy.spatial import cKDTree

    def xyz(a, b):
        a, b = np.deg2rad(a), np.deg2rad(b)
        return np.column_stack((np.cos(b)*np.cos(a), np.cos(b)*np.sin(a), np.sin(b)))

    flat = np.flatnonzero(np.isfinite(lat) & np.isfinite(lon))
    tree = cKDTree(xyz(lon[flat], lat[flat]))
    origins = xyz([r["lon"] for r in sites], [r["lat"] for r in sites])
    hits = tree.query_ball_point(origins, 2*math.sin(101/(2*6371.0)))
    pixels = []
    for site, subset in zip(sites, hits):
        candidates = flat[np.asarray(subset, dtype=int)]
        if candidates.size:
            _, _, d = geod.inv(np.full(candidates.size, site["lon"]),
                               np.full(candidates.size, site["lat"]),
                               lon[candidates], lat[candidates])
            candidates = candidates[np.isfinite(d) & (d <= 100_000) & valid[candidates]]
        pixels.append(candidates)
    return pixels


def extract_ice(sites, source, legacy, cache, out, geod):
    pin_rows = json.loads(member(source, ICE_PINS, "original_monthly_120_source_receipts.json"))
    pins = {(int(r["year"]), int(r["month"])): r for r in pin_rows}
    if len(pins) != 120 or any(k not in pins for k in [BASELINE] + MONTHS):
        raise ValueError("Incomplete original OSI receipt archive")
    raw = member(legacy, ICE_ARCHIVE, "baseline_199309.nc")
    if sha256(raw) != pins[BASELINE]["sha256"]:
        raise ValueError("Original 1993-09 baseline bytes mismatch")
    path = cache / "baseline_199309.nc"
    path.write_bytes(raw)
    lat, lon, _, valid, _, meta = native_ice(path, pins[BASELINE])
    pixels = frozen_ice_pixels(sites, lat, lon, valid, geod)
    values = np.full((len(MONTHS), len(sites)), np.nan)
    counts = np.zeros(values.shape, dtype=int)
    climate_masked = np.full(values.shape, np.nan)
    ice_receipt = {"pins_archive_sha256": ICE_PINS, "baseline_archive_sha256": ICE_ARCHIVE,
                   "baseline_source_sha256": pins[BASELINE]["sha256"],
                   "status_flag_definition": meta, "months": []}
    mask = 0
    for label, bit in zip(meta["meanings"], meta["masks"]):
        if label.lower() == "max_ice_climo" or (
                "climatolog" in label.lower() and ("outside" in label.lower() or "maximum" in label.lower())):
            mask |= bit
    ice_receipt["outside_climatology_bitmask_if_declared"] = mask or None
    # Parallelize only I/O. NetCDF/HDF5 reads below must occur on one thread.
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(get_ice, k, pins[k], cache) for k in MONTHS]
        for j, (k, job) in enumerate(zip(MONTHS, jobs)):
            path, receipt = job.result()
            ice_receipt["months"].append(receipt)
            save_json(out/"source_receipt.json", ice_receipt)
            if path is None:
                continue
            _, _, sic, valid, flags, monthly_meta = native_ice(path, pins[k])
            if monthly_meta != meta:
                raise ValueError(f"OSI grid or flag semantics changed {k}")
            for i, ids in enumerate(pixels):
                used = ids[valid[ids]]
                counts[j, i] = len(used)
                if len(ids) >= 3 and len(used)/len(ids) >= 0.8:
                    values[j, i] = float(sic[used].mean())
                    if mask:
                        climate_masked[j, i] = np.mean((flags[used] & mask) != 0)
            if (j+1) % 20 == 0:
                print(f"OSI read {j+1}/{len(MONTHS)}", flush=True)
    return values, counts, climate_masked, [len(x) for x in pixels], ice_receipt


def hydro_neighbours(site, lat, lon, geod):
    # This bounding rectangle strictly contains the 25-km circle on WGS84.
    # Use a wrapped longitude difference, including around the antimeridian.
    y, x = site["lat"], site["lon"]
    yi = np.flatnonzero(abs(lat-y) <= .35)
    far_lat = min(90, abs(y)+.35)
    half_width = min(180, .35/max(1e-12, math.cos(math.radians(far_lat))))
    xi = np.flatnonzero(abs((lon-x+180) % 360-180) <= half_width)
    yy, xx = np.meshgrid(yi, xi, indexing="ij")
    yy, xx = yy.ravel(), xx.ravel()
    if not len(yy):
        return []
    _, _, meters = geod.inv(np.full(yy.size, x), np.full(yy.size, y), lon[xx], lat[yy])
    return sorted((float(d), int(i), int(j)) for d, i, j in zip(meters, yy, xx) if d <= 25_000)


class LocalHydro:
    """Verify every requested Zarr object before allowing xarray's fill-value handling."""

    def __init__(self, path):
        self.path = Path(path)
        manifest = os.environ.get("GLORYS_SOURCE_HASHES", self.path.parent/"hydro_source_hashes.json")
        self.hashes = json.loads(Path(manifest).read_text())
        self.checked = set()
        self.verify([".zmetadata", ".zgroup"])
        self.metadata = json.loads((self.path/".zmetadata").read_text())["metadata"]
        for name in ("time", "elevation", "latitude", "longitude"):
            arr = self.metadata[name+"/.zarray"]
            count = (arr["shape"][0] + arr["chunks"][0] - 1) // arr["chunks"][0]
            self.verify(f"{name}/{n}" for n in range(count))

    def verify(self, keys):
        needed = set(keys)-self.checked
        for k in sorted(needed):
            pin = self.hashes.get(k)
            if isinstance(pin, dict):
                pin = pin.get("sha256")
            path = self.path/k
            if not pin or not path.is_file():
                raise ValueError(f"Required native GLORYS object missing or unreceipted: {k}")
            with path.open("rb") as f:
                actual = hashlib.file_digest(f, "sha256").hexdigest()
            if actual != pin:
                raise ValueError(f"Local native GLORYS object digest mismatch: {k}")
        self.checked.update(needed)

    def require_data(self, name, times, depth, points):
        arr = self.metadata[name+"/.zarray"]
        dims = self.metadata[name+"/.zattrs"]["_ARRAY_DIMENSIONS"]
        if dims != ["time", "elevation", "latitude", "longitude"]:
            raise ValueError(f"Unexpected GLORYS dimensions: {dims}")
        tc, dc, yc, xc = arr["chunks"]
        sep = arr.get("dimension_separator", ".")
        blocks = {(y//yc, x//xc) for y, x in points}
        keys = {name+"/"+sep.join(map(str, (t//tc, depth//dc, by, bx)))
                for t in times for by, bx in blocks}
        self.verify(keys)


def extract_hydro(sites, geod):
    import fsspec
    import pandas as pd
    import xarray as xr

    local_path = os.environ.get("GLORYS_SOURCE_DIR")
    local = LocalHydro(local_path) if local_path else None
    source = str(local.path) if local else fsspec.get_mapper(STORE)
    with xr.open_zarr(source, consolidated=True) as ds:
        depth = int(np.argmin(abs(ds.elevation.values)))
        z = float(ds.elevation.values[depth])
        if abs(z + 0.49402499198913574) > .00001:
            raise ValueError("Unexpected native GLORYS surface level")
        lat, lon = ds.latitude.values.astype(float), ds.longitude.values.astype(float)
        t = pd.DatetimeIndex(ds.time.values)
        date_index = [(int(v.year), int(v.month)) for v in t]
        if any(date_index.count(k) != 1 for k in MONTHS + [(2011, 9)]):
            raise ValueError("Missing or duplicate GLORYS native month")
        candidates = [hydro_neighbours(s, lat, lon, geod) for s in sites]
        unique = sorted({(y, x) for window in candidates for _, y, x in window})

        def indices(points):
            return {"latitude": xr.DataArray([y for y, _ in points], dims="cell"),
                    "longitude": xr.DataArray([x for _, x in points], dims="cell"),
                    "elevation": depth}

        baseline_time = date_index.index((2011, 9))
        if local:
            local.require_data("so", [baseline_time], depth, unique)
        mask = {}
        for j in range(0, len(unique), 12_000):
            points = unique[j:j+12_000]
            a = np.asarray(ds.so.isel(time=baseline_time, **indices(points)).load())
            mask.update(zip(points, np.isfinite(a) & (a >= 20) & (a <= 42)))
        mapping = []
        for window in candidates:
            match = next(((d, y, x) for d, y, x in window if mask[y, x]), None)
            mapping.append({} if match is None else {
                "wet_y": match[1], "wet_x": match[2], "wet_lat": lat[match[1]],
                "wet_lon": lon[match[2]], "hydro_distance_km": match[0]/1000})
        points = sorted({(m["wet_y"], m["wet_x"]) for m in mapping if m})
        lookup = {p: i for i, p in enumerate(points)}
        output = np.full((len(MONTHS), len(sites), 2), np.nan)
        month_indices = [date_index.index(k) for k in MONTHS]
        select = xr.DataArray(month_indices, dims="month")
        if points:
            if local:
                for name in ("so", "thetao"):
                    local.require_data(name, month_indices, depth, points)
            paired = np.stack([np.asarray(ds[name].isel(time=select, **indices(points))
                                          .transpose("month", "cell").load(), dtype=float)
                               for name in ("so", "thetao")], axis=-1)
            good = (np.isfinite(paired).all(axis=-1) & (paired[:,:,0] >= 20)
                    & (paired[:,:,0] <= 42) & (paired[:,:,1] >= -4) & (paired[:,:,1] <= 25))
            paired[~good] = np.nan
            for i, m in enumerate(mapping):
                if m:
                    output[:,i,:] = paired[:,lookup[m["wet_y"], m["wet_x"]],:]
    meta = {"url": STORE, "depth_m_elevation": z, "mask_month": "2011-09",
            "candidate_cells_within_25km": len(unique), "distinct_eligible_cells": len(points),
            "eligible_sites": sum(bool(m) for m in mapping),
            "decoded_array_sha256_float64_le": sha256(output.astype("<f8").tobytes())}
    if local:
        meta["verified_local_object_hashes"] = {
            k:(local.hashes[k] if isinstance(local.hashes[k], str) else local.hashes[k]["sha256"])
            for k in sorted(local.checked)}
    return output, mapping, meta


def as_number(x):
    return float(x) if np.isfinite(x) else None


def execute(args, out):
    from pyproj import Geod

    cache = Path(os.environ.get("OSI_SOURCE_DIR", str(out.parent / "v34_osi_native_cache")))
    cache.mkdir(parents=True, exist_ok=True)
    sites = read_sites(args.sites)
    geod = Geod(ellps="WGS84")
    ice, counts, masked, frozen, receipt = extract_ice(
        sites, args.pins, args.legacy, cache, out, geod)
    with (out/"ice_monthly.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["site_id", "year", "month", "valid_ice_cells", "native_ice_cells",
                         "fraction_max_ice_climo_if_declared", "siconc"])
        for i, site in enumerate(sites):
            for j, (year, month) in enumerate(MONTHS):
                writer.writerow([site["site_id"], year, month, counts[j,i], frozen[i],
                                 as_number(masked[j,i]), as_number(ice[j,i])])
    hydro, mapping, receipt["hydro"] = extract_hydro(sites, geod)
    save_json(out/"source_receipt.json", receipt)
    fields = ("site_id", "lat", "lon", "native_ice_cells", "wet_y", "wet_x", "wet_lat", "wet_lon",
              "hydro_distance_km", "sic_valid_months", "hydro_valid_months", "joint_valid_months",
              "complete", "siconc", "sos", "tos")
    with (out/"reference_climate.csv").open("w", newline="") as f, (out/"monthly.csv").open("w", newline="") as mf:
        climatologies = csv.DictWriter(f, fieldnames=fields)
        climatologies.writeheader()
        monthly = csv.writer(mf)
        monthly.writerow(["site_id","year","month","valid_ice_cells","native_ice_cells",
                          "outside_climatology_fraction_if_declared","siconc","sos","tos"])
        full = 0
        for i, site in enumerate(sites):
            v = np.column_stack((ice[:,i], hydro[:,i,:]))
            valid = np.isfinite(v)
            joint = int(valid.all(axis=1).sum())
            complete = joint == len(MONTHS)
            full += int(complete)
            means = v.mean(axis=0) if complete else [np.nan]*3
            climatologies.writerow({**{k:site[k] for k in ("site_id","lat","lon")}, **mapping[i],
                "native_ice_cells": frozen[i], "sic_valid_months": int(valid[:,0].sum()),
                "hydro_valid_months": int(valid[:,1:].all(axis=1).sum()), "joint_valid_months": joint,
                "complete": int(complete), **dict(zip(("siconc","sos","tos"), map(as_number, means)))})
            for j, (y,m) in enumerate(MONTHS):
                monthly.writerow([site["site_id"], y, m, counts[j,i], frozen[i], as_number(masked[j,i]),
                                  *[as_number(a) for a in v[j]]])
    verified = sum(r["verified"] for r in receipt["months"])
    if verified != len(MONTHS):
        raise RuntimeError(f"Only {verified}/{len(MONTHS)} original OSI months hash verified")
    return {"status":"EXTRACTED", "sites":len(sites), "joint_complete_sites":full,
            "climate_months":len(MONTHS), "osi_files_verified":verified,
            "site_input_sha256":sha256(args.sites.read_bytes())}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("sites", "pins", "legacy", "out"):
        p.add_argument(arg, type=Path)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    try:
        status = execute(args, args.out)
    except Exception as e:
        save_json(args.out/"status.json", {"status":"SOURCE_OR_EXECUTION_HOLD",
                                           "error_type":type(e).__name__, "error":str(e)})
        raise
    save_json(args.out/"status.json", status)
    print("V34_ENVIRONMENT="+json.dumps(status), flush=True)


if __name__ == "__main__":
    main()
