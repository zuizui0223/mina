"""Read only observed DEEP-AA exposures and fixed frame IDs. Uses Python stdlib."""
import argparse
import calendar
import csv
import hashlib
import io
import json
import math
import statistics
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
YEARS = (*range(2004, 2011), 2013, 2014)
MONTHS = tuple(range(6, 11))
PINS = {
    "native": "dd2865ab2b3de3821138a8c48bdaa5381a5be923ec22d4d521a7dc02144ab84a",
    "frame": "13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060",
    "future": "bac958ee1c96168e730a1f5c23c13614da6d3da322d04ee29ee504d857466e94",
}
DAILY = "b05a36aa4e775d69c06e2ffa897a8de8a20318b65f6478298167f73cc9f7c3f9"


def member(archive, name):
    with archive.open(name) as stream:
        return list(csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig")))


def write(path, data):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def run(args):
    args.output.mkdir(parents=True, exist_ok=True)
    for key, expected in PINS.items():
        assert hashlib.sha256(getattr(args, key).read_bytes()).hexdigest() == expected, key
    with zipfile.ZipFile(args.native) as archive:
        assert archive.testzip() is None
        source = json.loads(archive.read("source_manifest.json"))
        assert source["sha256"] == DAILY and source["md5"] == "f3f958389cc5e67ac1c4e3a6ee164318"
        monthly = member(archive, "monthly.csv")
        winters = member(archive, "winter.csv")
    with zipfile.ZipFile(args.frame) as archive:
        frame = {int(r["tile"]): r for r in member(archive, "opportunity_tiles.csv") if r["band_km"] == "5"}
    with zipfile.ZipFile(args.future) as archive:
        # Frame membership only. No model values or later biological labels enter the exposure.
        fixed = {int(r["tile"]): r["block"] for r in member(archive, "primary_tile_scenarios.csv")}
    assert len(frame) == 1722 and len(fixed) == 1401
    assert all(frame[t]["block"] == b for t, b in fixed.items())
    valid = {}
    for r in monthly:
        y, m = int(r["year"]), int(r["month"])
        if r["kind"] != "tile" or y not in YEARS:
            continue
        key = (int(r["id"]), y, m)
        assert key not in valid
        d, c = int(r["valid_days"]), int(r["calendar_days"])
        p = float(r["p100_fraction"])
        assert c == calendar.monthrange(y, m)[1] and .8 * c <= d <= c and 0 <= p <= 1
        valid[key] = p, d, c
    source_months = {(r["year"], r["month"]): r["daily_files"] for r in source["fixed_months"]}
    assert len(valid) == len(frame) * len(YEARS) * len(MONTHS)
    assert all(d <= source_months[y,m] for (_,y,m),(_,d,_) in valid.items())
    annual = {(int(r["id"]), int(r["year"])): r for r in winters if r["kind"] == "tile" and int(r["year"]) in YEARS}
    assert len(annual) == len(frame) * len(YEARS)
    out, timeline, max_error = [], [], 0.0
    for t in sorted(frame):
        winter = {}
        for y in YEARS:
            row = {"tile":t,"year":y}
            for name, months in [("aug_oct", MONTHS[2:]), ("jun_oct", MONTHS)]:
                source_name = "p100_aug_oct_fraction" if name == "aug_oct" else "p100_winter_fraction"
                values = [valid[t,y,m] for m in months]
                v = statistics.mean(x[0] for x in values)
                err = abs(v - float(annual[t,y][source_name]))
                max_error = max(max_error,err)
                assert err < 1e-14 and int(annual[t,y]["n_valid_months"]) == 5
                row["p100_" + name + "_fraction"] = v
                row[name + "_n_months"] = len(values)
                row[name + "_valid_days"] = sum(x[1] for x in values)
                row[name + "_calendar_days"] = sum(x[2] for x in values)
            winter[y] = row
            timeline.append(row)
        r = {"tile": t, "block": frame[t]["block"], "in_common_1401": int(t in fixed)}
        for suffix, years in [("",YEARS),("_2004_2010",tuple(range(2004,2011))),("_2005_2010",tuple(range(2005,2011)))]:
            for name in ("aug_oct", "jun_oct"):
                field = "p100_" + name + "_fraction"
                r[field + suffix] = statistics.mean(winter[y][field] for y in years)
                for n in ("n_months","valid_days","calendar_days"):
                    r[name + "_" + n + suffix] = sum(winter[y][name + "_" + n] for y in years)
        out.append(r)
    write(args.output / "p100_pre2015_tiles.csv", out)
    write(args.output / "p100_pre2015_tile_years.csv",timeline)
    qc = {"prior_years":YEARS,"excluded_partial_years":[2011,2012],"tile_frame":len(out),"common_1401":len(fixed),
          "n_verified_monthly_tile_records":len(valid),"n_verified_tile_years":len(annual),
          "sha256":PINS,"original_daily_source_sha256":DAILY,
          "source_month_file_counts":{f"{y}-{m:02}":source_months[y,m] for y in YEARS for m in MONTHS},
          "max_abs_monthly_to_archived_annual_error_fraction":max_error,
          "primary_1401_summaries":{}}
    grid = [r for r in out if r["in_common_1401"]]
    for f in ("p100_aug_oct_fraction","aug_oct_n_months","aug_oct_valid_days","aug_oct_calendar_days",
              "p100_jun_oct_fraction","jun_oct_n_months","jun_oct_valid_days","jun_oct_calendar_days"):
        arr = [r[f] for r in grid]
        qc["primary_1401_summaries"][f]={"min":min(arr),"median":statistics.median(arr),"max":max(arr)}
    (args.output / "support.json").write_text(json.dumps(qc,indent=2) + "\n")
    print(json.dumps({k:qc[k] for k in ("tile_frame","common_1401","n_verified_tile_years","primary_1401_summaries")}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--native", type=Path, default=HERE/"v29.zip")
    parser.add_argument("--frame", type=Path, default=ROOT/"inputs"/"frame.zip")
    parser.add_argument("--future", type=Path, default=ROOT/"inputs"/"future.zip")
    parser.add_argument("--output", type=Path, default=HERE)
    run(parser.parse_args())
