"""Independent full-rectangle replay of EN4 support from raw cached fields.

The primary script selects a union of colony-radius cells before calculation.
This verifier uses every cell in the original latitude rectangle and cosine
latitude weights, rather than the selected-cell mapping or nominal-area table.
No source-field redownload or biological data access is performed.
"""
import argparse
import hashlib
import json
from pathlib import Path

import icechunk
import numpy as np
import pandas as pd
import xarray as xr
from pyproj import Geod

SNAPSHOT = "H814RNXYPFAQAESQAH00"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    metadata = json.loads((a.out / "source_metadata.json").read_text())
    assert digest(a.cache / "colony_attributes.csv") == metadata["colonies"]["sha256"]
    sites = pd.read_csv(a.cache / "colony_attributes.csv", usecols=["site_id", "lat", "lon"])
    source = icechunk.s3_storage(bucket="en4.2.2", prefix="en4.2.2_analysis_g10_monthly", region="us-east-1",
                                 endpoint_url="https://noc-msm-o.s3-ext.jc.rl.ac.uk", anonymous=True, force_path_style=True)
    session = icechunk.Repository.open(source).readonly_session(snapshot_id=SNAPSHOT)
    ds = xr.open_zarr(session.store, consolidated=False, chunks=None)
    lat = np.asarray(ds.latitude.values, dtype=np.float64)
    lon = np.asarray(ds.longitude.values, dtype=np.float64)
    grid_hash = hashlib.sha256(np.ascontiguousarray(np.r_[lat, lon], dtype="<f8").tobytes()).hexdigest()
    assert grid_hash == metadata["en4"]["grid_sha256"]
    years = range(2008, 2019)
    months = [100 * y + m for y in years for m in range(1, 13)]
    valid = []
    tw = []
    sw = []
    for month in months:
        with np.load(a.cache / f"en4_{SNAPSHOT}_{month}_surface_south.npz") as z:
            ilat = z["ilat"]
            t = (z["thetao"] - 273.15).reshape(-1)
            s = z["so"].reshape(-1)
            good = np.isfinite(t) & np.isfinite(s) & (t >= -5) & (t <= 30) & (s > 0) & (s <= 45)
            valid.append(good)
            tw.append(good & np.isfinite(z["thetao_obs_weights"].reshape(-1)) & (z["thetao_obs_weights"].reshape(-1) >= .1))
            sw.append(good & np.isfinite(z["so_obs_weights"].reshape(-1)) & (z["so_obs_weights"].reshape(-1) >= .1))
    valid, tw, sw = map(np.stack, (valid, tw, sw))
    both = tw & sw
    union = valid.any(axis=0)
    latitude = np.repeat(lat[ilat], len(lon))
    longitude = np.tile(lon, len(ilat))
    saved = pd.read_csv(a.out / "monthly_support.csv").set_index(["site_id", "radius_km", "month"])
    point = pd.read_csv(a.out / "nearest_native_support.csv").set_index(["site_id", "month"])
    gd = Geod(ellps="WGS84")
    checks = 0
    max_error = 0.
    nearest_checks = 0
    for site in sites.itertuples():
        distances = gd.inv(np.full(len(longitude), site.lon), np.full(len(latitude), site.lat), longitude, latitude)[2] / 1000
        nearest = np.argmin(distances)
        q = point.loc[site.site_id].reindex(months)
        assert np.allclose(q.nearest_distance_km, distances[nearest], atol=1e-8, rtol=0)
        assert np.array_equal(q.valid_ts.to_numpy(), valid[:, nearest])
        assert np.array_equal(q.observed_ts.to_numpy(), both[:, nearest])
        nearest_checks += len(months)
        for radius in (50, 100, 200):
            choose = (distances <= radius) & union
            weights = np.cos(np.deg2rad(latitude[choose]))
            rows = saved.loc[(site.site_id, radius)].reindex(months)
            assert (rows.native_centres == np.count_nonzero(distances <= radius)).all()
            assert (rows.union_ts_centres == np.count_nonzero(choose)).all()
            for key, mask in (("valid_ts", valid), ("observed_t", tw), ("observed_s", sw), ("observed_ts", both)):
                expected = mask[:, choose] @ weights / weights.sum() if weights.size else np.full(len(months), np.nan)
                actual = rows[key + "_area_fraction"].to_numpy()
                assert np.allclose(actual, expected, atol=5e-11, rtol=0, equal_nan=True), (site.site_id, radius, key)
                if weights.size:
                    max_error = max(max_error, float(np.max(np.abs(actual - expected))))
                assert np.array_equal(rows[key + "_centres"].to_numpy(), np.count_nonzero(mask[:, choose], axis=1))
                assert np.array_equal(rows[key + "_fraction_ge80pct"].to_numpy(), expected >= .8 - 1e-12)
                checks += len(months)
    summary = pd.read_csv(a.out / "site_radius_support.csv")
    for row in summary.itertuples():
        monthly = saved.loc[(row.site_id, row.radius_km)].reindex(months)
        for key in ("valid_ts", "observed_t", "observed_s", "observed_ts"):
            passed = monthly[key + "_fraction_ge80pct"].to_numpy()
            assert int(passed.sum()) == getattr(row, key + "_months_ge80pct")
            assert int(passed.reshape(11, 12).all(axis=1).sum()) == getattr(row, key + "_complete_calendar_years_ge80pct")
    result = dict(status="PASS", monthly_variable_fraction_checks=checks, nearest_site_month_checks=nearest_checks,
                  site_radius_summaries=len(summary), max_abs_fraction_difference=max_error,
                  independent_geometry="Full original southern rectangle and exact WGS84 distances, without selected-cell mapping",
                  independent_area="cos(latitude) proportional area, without nominal-area output",
                  raw_field_redownload=False, biological_values_read=False)
    (a.out / "QA.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
