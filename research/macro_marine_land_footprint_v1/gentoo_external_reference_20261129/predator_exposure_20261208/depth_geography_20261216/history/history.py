"""Two-site historical pilot. Monthly GLORYS subsets only. No network access."""
import argparse
import csv
import hashlib
import json
import re
import subprocess
import tempfile
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
from scipy.io import netcdf_file
from scipy.spatial import cKDTree

SITES = {"GOPT": (-60.7309, -45.5863), "BISC": (-64.8114, -63.7775)}
MONTHS = [(y, m) for y0 in range(1993, 2023) for y, m in
          [(y0, 12), (y0 + 1, 1), (y0 + 1, 2)]]
DIMS = ("time", "depth", "latitude", "longitude")
RADIUS = 6371.0


def require(condition, message):
    if not condition:
        raise ValueError(message)


@contextmanager
def open_nc(path):
    """Read classic NetCDF directly. Prefer netCDF4 for HDF5, GDAL as fallback."""
    with path.open("rb") as f:
        hdf = f.read(4) == b"\x89HDF"
    with tempfile.TemporaryDirectory() as tmp:
        if hdf:
            try:
                import netCDF4
            except ImportError:
                out = Path(tmp) / "subset.nc"
                subprocess.run(["gdalmdimtranslate", "--quiet", "-of", "netCDF", "-co",
                                "FORMAT=NC", str(path), str(out)], check=True)
                path = out
            else:
                with netCDF4.Dataset(path) as d:
                    d.set_auto_maskandscale(False)
                    yield d
                return
        with netcdf_file(path, "r", mmap=False) as d:
            yield d


def attr(v, key, default=""):
    x = getattr(v, key, default)
    return x.decode() if isinstance(x, bytes) else x


def unpack(v, raw):
    a = np.asarray(raw, dtype=float)
    bad = ~np.isfinite(a)
    for key in ("missing_value", "_FillValue"):
        bad |= np.isin(a, np.atleast_1d(attr(v, key, np.nan)))
    low, high = attr(v, "valid_range", [-np.inf, np.inf])
    bad |= (a < attr(v, "valid_min", low)) | (a > attr(v, "valid_max", high))
    a[bad] = np.nan
    return a * float(attr(v, "scale_factor", 1)) + float(attr(v, "add_offset", 0))


def djf_times(v):
    require(attr(v, "calendar", "standard") in
            ("standard", "gregorian", "proleptic_gregorian"), "calendar")
    m = re.fullmatch(r"(seconds?|minutes?|hours?|days?) since (.*)", attr(v, "units"))
    require(m, "CF time units")
    k = {"s": 1, "m": 60, "h": 3600, "d": 86400}[m[1][0]]
    zero = datetime.fromisoformat(m[2].replace(" UTC", "+00:00"))
    if zero.tzinfo:
        zero = zero.astimezone(timezone.utc).replace(tzinfo=None)
    times = [zero + timedelta(seconds=float(x) * k) for x in unpack(v, v[:])]
    lookup = {(t.year, t.month): i for i, t in enumerate(times)}
    require(len(lookup) == len(times), "duplicate month or non-monthly source")
    missing = [x for x in MONTHS if x not in lookup]
    require(not missing, f"missing DJF months {missing}")
    return np.array([lookup[x] for x in MONTHS])


def load(path, site):
    center_y, center_x = SITES[site]
    with open_nc(path) as d:
        v = d.variables
        ids = djf_times(v["time"])
        z, ys, xs = [unpack(v[k], v[k][:]) for k in DIMS[1:]]
        require(np.all(np.diff(z) > 0), "depth order")
        z = z[z <= 100]
        j = int(np.argmin(abs(z - 30))) if len(z) else -1
        require(len(z) == 22 and 0 < z[0] < 1 and 90 < z[-1] < 95 and j == 14
                and abs(z[j] - 30) < 1, "all GLORYS depth levels from surface to 100 m required")
        dy = np.degrees(100 / RADIUS)
        dx = np.degrees(np.arcsin(np.sin(100 / RADIUS) / np.cos(np.radians(center_y))))
        for axis, mid, delta in [(ys, center_y, dy), (xs, center_x, dx)]:
            diff = np.diff(axis)
            require(len(diff) > 0 and np.allclose(diff, np.sign(diff[0]) / 12, atol=2e-5),
                    "unexpected grid spacing or gaps")
            require(axis.min() <= mid-delta+1/24 and axis.max() >= mid+delta-1/24,
                    "incomplete 100 km box")
        xx, yy = np.meshgrid(xs, ys)
        dist = 2*RADIUS*np.arcsin(np.sqrt(
            np.sin(np.radians((yy-center_y)/2))**2 +
            np.cos(np.radians(center_y))*np.cos(np.radians(yy)) *
            np.sin(np.radians((xx-center_x)/2))**2))
        disk = (dist >= 2) & (dist <= 100)
        seq = []
        for code, cf in [("thetao", "sea_water_potential_temperature"), ("so", "sea_water_salinity")]:
            var = v[code]
            require(tuple(var.dimensions) == DIMS and attr(var, "standard_name") == cf,
                    f"unexpected {code} dimensions or type")
            units = attr(var, "units").strip().lower()
            require(units in (["degrees_c", "degree_c", "degree_celsius", "degrees_celsius", "degc", "°c"]
                              if code == "thetao" else ["1e-3", "1.e-3", "psu", "0.001", "1e-03"]),
                    f"unexpected {code} units {units}")
            a = np.stack([unpack(var, var[int(i), :len(z), :, :][:, disk]) for i in ids])
            finite = a[np.isfinite(a)]
            require(finite.size and (finite.min() >= (-5 if code == 'thetao' else 0)) and
                    finite.max() <= (40 if code == 'thetao' else 45), f"invalid {code} values")
            seq.append(a)
    a = np.stack(seq, axis=-1)
    valid = np.isfinite(a).all(axis=(0, 3))
    keep = valid[[0, j-1, j, j+1]].all(axis=0)
    require(keep.sum() >= 5, f"{site}: fewer than 5 complete reference cells")
    a[:, ~valid, :] = np.nan
    area = np.cos(np.radians(yy[disk][keep]))
    data = a[:, :, keep, :].reshape(30, 3, len(z), int(keep.sum()), 2)
    audit = dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                 n_disk=int(disk.sum()), n_complete=int(keep.sum()),
                 missing_fraction=1-float(keep.mean()), levels_m=z.tolist(),
                 cells_by_level=valid[:, keep].sum(axis=1).tolist(),
                 ref_m=float(z[j]), upper_gap_m=float(z[j]-z[j-1]), lower_gap_m=float(z[j+1]-z[j]))
    return (data, area/area.sum(), j), audit


def hit(q, c, tol):
    candidates = c.reshape(-1, 2)
    candidates = candidates[np.isfinite(candidates).all(axis=1)]
    if not len(candidates):
        return np.zeros(len(q), dtype=bool)
    # Supremum distance expresses simultaneous component-wise thresholds.
    _, idx = cKDTree(candidates / tol).query(q / tol, p=np.inf)
    return (np.abs(candidates[idx] - q) <= tol + 1e-12).all(axis=1)


def score_month(ref, periods, j, tol, weights):
    q = ref[0]
    pairs, results = [], []
    for c in periods:
        t = (np.abs(q[:, None, 0]-c[None, 0, :, 0]) <= tol[0]+1e-12).any(axis=1)
        s = (np.abs(q[:, None, 1]-c[None, 0, :, 1]) <= tol[1]+1e-12).any(axis=1)
        pairs.append(t & s)
        split = t & s & ~hit(q, c[0], tol)
        rescue = split & hit(q, c[1:], tol)
        no_ref = ~hit(ref[j], c[j], tol)
        above, below = (hit(ref[j], c[k], tol) for k in (j-1, j+1))
        results.append(dict(split=split, rescue=rescue,
                            lower=no_ref & below & ~above, upper=no_ref & above & ~below))
    paired = pairs[0] & pairs[1]
    out = dict(support=float(weights @ paired))
    for label, result in zip(["mid", "late"], results):
        result["num"] = paired & result["split"]
        for key, flags in result.items():
            out[label+"_"+key] = float(weights @ flags)
    return out


def summarize(rows):
    # Ratio of sums across fixed area-weighted site-months. Never average local ratios.
    means = {k: float(np.mean([r[k] for r in rows])) for k in rows[0]}
    out = {"support_pct": 100 * means["support"]}
    for label in ["mid", "late"]:
        a = {k: means[label+"_"+k]*100 for k in ("split", "rescue", "upper", "lower", "num")}
        out[label+"_split_paired_pct"] = a["num"]/means["support"] if means["support"] > 0 else None
        for key in ["split","rescue","upper","lower"]:
            out[label+"_"+key+"_all_pct"] = a[key]
        out[label+"_lower_minus_upper_pp"] = a["lower"]-a["upper"]
    out["late_minus_mid_pp"] = (out["late_split_paired_pct"]-out["mid_split_paired_pct"]
                                 if means["support"] > 0 else None)
    return out


def run(sites):
    summary, months = [], []
    for years in [10, 8]:
        variances = [np.average(a[:years, :, 0].var(axis=0, ddof=1),
                                weights=w, axis=1).mean(axis=0) for a, w, _ in sites.values()]
        sd = np.sqrt(np.mean(variances,axis=0))
        for method, tol in [('annual_sd1', sd), ('absolute', np.array([0.25, 0.1]))]:
            require(np.all(np.isfinite(tol) & (tol > 0)), 'invalid thresholds')
            details = dict(years_per_period=years, tolerance=method, T_C=tol[0], S_psu=tol[1])
            pool = []
            for site, (a, w, j) in sites.items():
                means = a[:3*years].reshape(3,years,*a.shape[1:]).mean(axis=1)
                records = []
                for i, m in enumerate([12,1,2]):
                    row = score_month(means[0,i], means[1:,i], j, tol, w)
                    records.append(row)
                    months.append(dict(**details, site=site, month=m, **row))
                summary.append(dict(**details, site=site, **summarize(records)))
                pool.extend(records)
            summary.append(dict(**details, site='POOLED', **summarize(pool)))
    return summary, months


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--gopt', type=Path, required=True)
    p.add_argument('--bisc', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--synthetic', action='store_true', help='label all outputs as a synthetic test')
    args = p.parse_args()
    source = 'synthetic' if args.synthetic else 'user_supplied'
    audits = dict(input_kind=source, first_month=MONTHS[0], last_month=MONTHS[-1], n_months=len(MONTHS))
    sites = {}
    for site in SITES:
        sites[site], audits[site] = load(getattr(args, site.lower()), site)
    summary, rows = run(sites)
    args.out.mkdir(exist_ok=False, parents=True)
    (args.out / 'support.json').write_text(json.dumps(audits, indent=2, allow_nan=False)+'\n')
    for label, dataset in [('summary', summary), ('month_mass', rows)]:
        with (args.out / (label+'.csv')).open('w', newline='') as f:
            wr = csv.DictWriter(f, fieldnames=['input_kind', *dataset[0]])
            wr.writeheader()
            wr.writerows(dict(input_kind=source, **r) for r in dataset)


if __name__=='__main__':
    main()
