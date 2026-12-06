"""EN4-only support audit. See EN4_PROTOCOL.md. Does not access biological outcomes."""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import hashlib
import io
import json
import time
import urllib.request
from pathlib import Path

import icechunk
import numpy as np
import pandas as pd
import xarray as xr
from pyproj import Geod

SOURCE_COMMIT = "13f71112da43c1fd082273677757b41c550457ed"
COLONY_URL = f"https://raw.githubusercontent.com/davidiles/EMPE_Global/{SOURCE_COMMIT}/data/colony_attributes.csv"
ENDPOINT = "https://noc-msm-o.s3-ext.jc.rl.ac.uk"
BUCKET = "en4.2.2"
PREFIX = "en4.2.2_analysis_g10_monthly"
SNAPSHOT = "H814RNXYPFAQAESQAH00"
KEYS = ("thetao", "so", "thetao_obs_weights", "so_obs_weights")
MONTHS = tuple(y * 100 + m for y in range(2008, 2019) for m in range(1, 13))
RADII = (50, 100, 200)
GEOD = Geod(ellps="WGS84")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def hash_array(data):
    return sha(np.ascontiguousarray(data, dtype="<f8").tobytes())


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, allow_nan=False, default=str) + "\n")


def longest_run(mask):
    best = current = 0
    for item in mask:
        current = current + 1 if item else 0
        best = max(best, current)
    return best


def get_source(cache):
    path = cache / "colony_attributes.csv"
    if not path.exists():
        req = urllib.request.Request(COLONY_URL, headers={"User-Agent": "emperor-environment-support/1.0"})
        with urllib.request.urlopen(req, timeout=40) as response:
            raw = response.read(100001)
        assert len(raw) < 100000
        path.write_bytes(raw)
    raw = path.read_bytes()
    cols = ["site_id", "site_name", "lat", "lon", "ice_reg"]
    colonies = pd.read_csv(io.BytesIO(raw), usecols=cols)[cols]
    assert len(colonies) == 50 and colonies.site_id.is_unique
    assert np.isfinite(colonies[["lat", "lon"]]).all().all()
    assert colonies.lat.between(-90, -50).all() and colonies.lon.between(-180, 180).all()
    return colonies, {"url": COLONY_URL, "commit": SOURCE_COMMIT,
                      "sha256": sha(raw), "bytes": len(raw), "rows": len(colonies)}


def open_source():
    storage = icechunk.s3_storage(bucket=BUCKET, prefix=PREFIX, region="us-east-1",
                                 endpoint_url=ENDPOINT, anonymous=True, force_path_style=True)
    repository = icechunk.Repository.open(storage)
    session = repository.readonly_session(snapshot_id=SNAPSHOT)
    ds = xr.open_zarr(session.store, consolidated=False, chunks=None)
    assert all(k in ds for k in KEYS)
    depth = float(ds.depth.values[0])
    assert 0 <= depth <= 10
    lat = np.asarray(ds.latitude.values, float)
    lon = np.asarray(ds.longitude.values, float)
    assert np.allclose(np.diff(lat), 1) and np.allclose(np.diff(lon), 1)
    labels = pd.DatetimeIndex(ds.time.values)
    labels = np.asarray(labels.year * 100 + labels.month)
    ix = {month: int(np.flatnonzero(labels == month)[0]) for month in MONTHS}
    assert all(np.count_nonzero(labels == month) == 1 for month in MONTHS)
    unit = str(ds.thetao.attrs.get("units", "")).lower()
    assert unit in ("k", "kelvin")
    assert str(ds.so.attrs.get("units", "")) in ("1", "psu", "0.001", "1e-3")
    meta = dict(endpoint=ENDPOINT, bucket=BUCKET, prefix=PREFIX, snapshot=str(session.snapshot_id),
                depth_m=depth, dims=dict(ds.sizes),
                variables={k: dict(dims=list(ds[k].dims), chunks=ds[k].encoding.get("chunks"),
                                   attributes=ds[k].attrs) for k in KEYS},
                grid_sha256=hash_array(np.r_[lat, lon]))
    return ds, lat, lon, ix, meta


def geometry(colonies, lat, lon):
    # Latitude subset spans the complete 200-km domains, with a >100-km margin.
    ilat = np.flatnonzero((lat >= -83) & (lat <= -60))
    yy, xx = np.meshgrid(lat[ilat], lon, indexing="ij")
    yy, xx = yy.ravel(), xx.ravel()
    dist = np.stack([GEOD.inv(np.full(len(xx), row.lon), np.full(len(xx), row.lat), xx, yy)[2] / 1000
                     for row in colonies.itertuples()])
    nearest = np.argmin(dist, axis=1)
    selected = np.any(dist <= max(RADII), axis=0)
    selected[nearest] = True
    pick = np.flatnonzero(selected)
    inverse = np.full(len(xx), -1, dtype=int)
    inverse[pick] = np.arange(len(pick))
    # Angular-grid area on the mean-radius sphere; used only for nominal-cell weighting.
    earth_r = 6371.0088
    area = earth_r**2 * np.deg2rad(1) * (np.sin(np.deg2rad(yy[pick] + .5)) - np.sin(np.deg2rad(yy[pick] - .5)))
    assert (area > 0).all()
    return dict(ilat=ilat, yy=yy[pick], xx=xx[pick], pick=pick, distance=dist[:, pick],
                nearest=inverse[nearest], area=area,
                native_flat_indices=(ilat[:, None] * len(lon) + np.arange(len(lon))[None, :]).ravel()[pick])


def acquire_month(month, ds, ix, geo, cache):
    path = cache / f"en4_{SNAPSHOT}_{month}_surface_south.npz"
    if path.exists():
        with np.load(path, allow_pickle=False) as z:
            assert str(z["snapshot"]) == SNAPSHOT and int(z["month"]) == month
            assert np.array_equal(z["ilat"], geo["ilat"])
            arrays = {k: z[k].copy() for k in KEYS}
        fresh = False
    else:
        arrays = {}
        for key in KEYS:
            array = ds[key].isel(time=ix[month], depth=0, latitude=geo["ilat"]).transpose("latitude", "longitude").values
            arrays[key] = np.asarray(array, dtype=np.float64)
        temporary = path.with_suffix(".tmp.npz")
        np.savez_compressed(temporary, snapshot=SNAPSHOT, month=month, ilat=geo["ilat"], **arrays)
        temporary.replace(path)
        fresh = True
    assert all(a.shape == (len(geo["ilat"]), 360) for a in arrays.values())
    selected = {k: v.ravel()[geo["pick"]] for k, v in arrays.items()}
    temp = selected["thetao"] - 273.15
    sal = selected["so"]
    tw = selected["thetao_obs_weights"]
    sw = selected["so_obs_weights"]
    vt = np.isfinite(temp) & (temp >= -5) & (temp <= 30)
    vs = np.isfinite(sal) & (sal > 0) & (sal <= 45)
    valid = vt & vs
    # Preserve the original repository's finite-weight / >=0.1 rule.
    wt = np.isfinite(tw)
    ws = np.isfinite(sw)
    tobs = valid & wt & (tw >= .1)
    sobs = valid & ws & (sw >= .1)
    masks = dict(valid_ts=valid, observed_t=tobs, observed_s=sobs, observed_ts=tobs & sobs)
    receipt = dict(month=month, cache_sha256=sha(path.read_bytes()), cache_bytes=path.stat().st_size,
                   hashes={k: hash_array(a) for k, a in arrays.items()}, downloaded=fresh)
    return month, masks, receipt


def summarize(colonies, geo, rows, out):
    masks = {key: np.stack([rows[month][0][key] for month in MONTHS])
             for key in ("valid_ts", "observed_t", "observed_s", "observed_ts")}
    union = masks["valid_ts"].any(axis=0)
    monthly, summary, nearest_rows, annual = [], [], [], []
    for c, colony in enumerate(colonies.itertuples()):
        near = int(geo["nearest"][c])
        ndist = float(geo["distance"][c, near])
        assert ndist == float(np.min(geo["distance"][c]))
        for j, month in enumerate(MONTHS):
            nearest_rows.append(dict(site_id=colony.site_id, ice_reg=colony.ice_reg, month=month,
                                     nearest_distance_km=ndist, within80km=ndist <= 80,
                                     native_lat=float(geo["yy"][near]), native_lon=float(geo["xx"][near]),
                                     native_index=int(geo["native_flat_indices"][near]),
                                     **{key: bool(value[j, near]) for key, value in masks.items()}))
        for radius in RADII:
            disc = geo["distance"][c] <= radius
            cells = disc & union
            weight = geo["area"] * cells
            denominator = float(weight.sum())
            base = dict(site_id=colony.site_id, site_name=colony.site_name, ice_reg=colony.ice_reg,
                        radius_km=radius, native_centres=int(disc.sum()), union_ts_centres=int(cells.sum()),
                        nominal_union_ts_area_km2=denominator)
            fractions = {key: (value @ weight / denominator if denominator > 0 else np.full(len(MONTHS), np.nan))
                         for key, value in masks.items()}
            for key, value in fractions.items():
                assert np.all(np.isnan(value) | ((value >= -1e-12) & (value <= 1 + 1e-12))), key
            for j, month in enumerate(MONTHS):
                rec = {**base, "month": month}
                for key in masks:
                    rec[key + "_centres"] = int(np.count_nonzero(masks[key][j] & cells))
                    rec[key + "_area_fraction"] = fractions[key][j]
                    rec[key + "_fraction_ge80pct"] = bool(fractions[key][j] >= .8 - 1e-12)
                monthly.append(rec)
            rec = {**base, "months": len(MONTHS), "nearest_native_km": ndist,
                   "nearest_native_within80km": ndist <= 80,
                   "nearest_native_valid_months": int(masks["valid_ts"][:, near].sum()),
                   "nearest_native_observed_months": int(masks["observed_ts"][:, near].sum())}
            for key, value in fractions.items():
                passed = value >= .8 - 1e-12
                rec[key + "_months_ge80pct"] = int(passed.sum())
                rec[key + "_fraction_months_ge80pct"] = float(passed.mean())
                rec[key + "_complete_calendar_years_ge80pct"] = int(passed.reshape(11, 12).all(axis=1).sum())
                rec[key + "_longest_run_months_ge80pct"] = longest_run(passed)
                rec[key + "_mean_area_fraction"] = float(np.mean(value)) if denominator > 0 else np.nan
                rec[key + "_min_area_fraction"] = float(np.min(value)) if denominator > 0 else np.nan
            summary.append(rec)
            for yi, year in enumerate(range(2008, 2019)):
                rec = {**base, "year": year}
                for key, value in fractions.items():
                    selected = value[12 * yi:12 * (yi + 1)]
                    rec[key + "_months_ge80pct"] = int(np.count_nonzero(selected >= .8 - 1e-12))
                    rec[key + "_mean_area_fraction"] = float(np.mean(selected)) if denominator > 0 else np.nan
                annual.append(rec)
    mf, sf, nf, af = map(pd.DataFrame, (monthly, summary, nearest_rows, annual))
    assert len(mf) == 50 * 3 * 132 and len(sf) == 150 and len(nf) == 50 * 132 and len(af) == 50 * 3 * 11
    assert not mf.duplicated(["site_id", "radius_km", "month"]).any()
    assert not nf.duplicated(["site_id", "month"]).any()
    mf.to_csv(out / "monthly_support.csv", index=False, float_format="%.12g")
    sf.to_csv(out / "site_radius_support.csv", index=False, float_format="%.12g")
    nf.to_csv(out / "nearest_native_support.csv", index=False, float_format="%.12g")
    af.to_csv(out / "annual_support.csv", index=False, float_format="%.12g")
    pd.DataFrame(dict(native_index=geo["native_flat_indices"], latitude=geo["yy"], longitude=geo["xx"],
                      nominal_area_km2=geo["area"], union_valid_ts=union)).to_csv(out / "native_cell_geometry.csv", index=False)
    descriptions = []
    for radius, sub in sf.groupby("radius_km", sort=True):
        have = sub.union_ts_centres > 0
        descriptions.append(dict(radius_km=int(radius), sites=50, sites_with_geometric_centres=int((sub.native_centres > 0).sum()),
                                 sites_with_any_union_ts_centres=int(have.sum()),
                                 sites_valid_ts_80pct_all132=int((sub.valid_ts_months_ge80pct == 132).sum()),
                                 sites_observed_ts_80pct_atleast106months=int((sub.observed_ts_months_ge80pct >= 106).sum()),
                                 sites_observed_ts_80pct_atleast8_complete_years=int((sub.observed_ts_complete_calendar_years_ge80pct >= 8).sum()),
                                 observed_ts_months_ge80pct_min=int(sub.observed_ts_months_ge80pct.min()),
                                 observed_ts_months_ge80pct_max=int(sub.observed_ts_months_ge80pct.max()),
                                 sites_no_observed_ts_80pct_months=int((sub.observed_ts_months_ge80pct == 0).sum())))
    return descriptions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    colonies, colony_receipt = get_source(args.cache)
    ds, lat, lon, ix, metadata = open_source()
    geo = geometry(colonies, lat, lon)
    protocol = Path(__file__).with_name("EN4_PROTOCOL.md")
    source = dict(colonies=colony_receipt, en4=metadata, months=list(MONTHS), radii_km=list(RADII),
                  protocol_sha256=sha(protocol.read_bytes()), script_sha256=sha(Path(__file__).read_bytes()),
                  selected_native_centres=len(geo["pick"]), biology_values_read=False)
    write_json(args.out / "source_metadata.json", source)
    print("EN4_GEOMETRY", json.dumps(dict(sites=50, selected_native_centres=len(geo["pick"]), depth_m=metadata["depth_m"], months=132)), flush=True)
    rows, receipts, failures = {}, [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(acquire_month, m, ds, ix, geo, args.cache): m for m in MONTHS}
        for future in concurrent.futures.as_completed(futures):
            month = futures[future]
            try:
                m, masks, receipt = future.result()
                rows[m] = (masks, receipt)
                receipts.append(receipt)
                if len(rows) % 12 == 0 or len(rows) == 1:
                    print("EN4_MONTHS_COMPLETED", len(rows), "/", len(MONTHS), "elapsed_s", round(time.monotonic() - start, 1), flush=True)
            except Exception as exc:
                failure = dict(month=month, error_type=type(exc).__name__, error=str(exc)[:1500])
                failures.append(failure)
                print("EN4_MONTH_FAILURE", json.dumps(failure), flush=True)
    write_json(args.out / "retrieval_receipts.json", sorted(receipts, key=lambda x: x["month"]))
    if failures:
        write_json(args.out / "result.json", dict(status="SOURCE_HOLD", complete_months=len(rows), failures=failures,
                                                  biological_values_read=False, models_fitted=False))
        raise RuntimeError(f"{len(failures)} monthly source failures; no coverage decision")
    results = summarize(colonies, geo, rows, args.out)
    result = dict(status="EN4_OBSERVATION_WEIGHT_SUPPORT_EXECUTED", utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  source=source, summary=results, complete_months=len(rows), elapsed_seconds=time.monotonic() - start,
                  biological_values_read=False, models_fitted=False,
                  limits="EN4 objective-analysis observation weights, not local in situ observation counts. Native 1-degree centre/nominal-area support, not OSI coastal-ocean coverage. No biological eligibility decision.")
    write_json(args.out / "result.json", result)
    print("EN4_RESULT", json.dumps(dict(status=result["status"], complete_months=len(rows), summary=results)), flush=True)
    manifest = "".join(f"{sha(p.read_bytes())}  {p.name}\n" for p in sorted(args.out.iterdir())
                       if p.is_file() and p.name != "SHA256SUMS")
    (args.out / "SHA256SUMS").write_text(manifest)


if __name__ == "__main__":
    main()
