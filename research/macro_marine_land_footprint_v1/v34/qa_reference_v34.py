"""Independent scalar replay of GEPE Euclidean Q90 area and nearest external reference.

Usage: python qa_reference_v34.py INPUT_ZIP_DIRECTORY SITE_MANIFEST CLIMATE_CSV OUTPUT_JSON
Use --baseline-only to replay V32 before the external climatology is available.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import zipfile
from collections import Counter
from fractions import Fraction
from pathlib import Path


ARCHIVES = {
    "frame": "13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060",
    "future": "bac958ee1c96168e730a1f5c23c13614da6d3da322d04ee29ee504d857466e94",
    "analogue": "2b3066535396dd9c5b8d813a7a7870873ee0a885cab1ae5ffdbed02617105dd7",
}
VARS = ["siconc", "sos", "tos"]
MODELS = ["ACCESS-CM2", "BCC-CSM2-MR", "CESM2"]
EXPERIMENTS = ["ssp245", "ssp585"]
PERIODS = ["2041-2060", "2081-2100"]


def archive(input_dir, key):
    data = (input_dir / (key + ".zip")).read_bytes()
    assert hashlib.sha256(data).hexdigest() == ARCHIVES[key]
    z = zipfile.ZipFile(io.BytesIO(data))
    assert z.testzip() is None
    return z


def table(z, name):
    with io.TextIOWrapper(z.open(name), encoding="utf-8-sig", newline="") as inp:
        return list(csv.DictReader(inp))


def index(records, col):
    result = {r[col]: r for r in records}
    assert len(result) == len(records)
    return result


def csv_table(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


def coordinates(row, suffix):
    vector = tuple(float(row[k + suffix]) for k in VARS)
    assert all(math.isfinite(x) for x in vector)
    return vector


def scaled(a, sd):
    # A common centering vector cancels when forming pairwise distances.
    return tuple(x/s for x, s in zip(a, sd))


def check_coverage(reference_ids, rows_by_id):
    assert set(reference_ids) == set(rows_by_id), "Site manifest/environment mismatch"
    for site_id, s in reference_ids.items():
        env = rows_by_id[site_id]
        assert float(s["lat"]) == float(env["lat"]) and float(s["lon"]) == float(env["lon"])
        assert s["modern_evidence"] in {"0", "1"} and env["complete"] in {"0", "1"}
        if env["complete"] == "1":
            coordinates(env, "")
        else:
            assert all(env[v] == "" for v in VARS)


def monthly_replay(monthly_path, climate):
    """Recompute completeness and equal-month climatologies from the extraction panel."""
    expected = {(y, m) for y in range(1995, 2015) for m in (8, 9, 10, 11)}
    values = {k: {} for k in climate}
    for row in csv_table(monthly_path):
        key = row["site_id"]
        date = int(row["year"]), int(row["month"])
        assert date in expected and date not in values[key]
        vector = [None if row[v] == "" else float(row[v]) for v in VARS]
        assert all(a is None or math.isfinite(a) for a in vector)
        values[key][date] = vector
    checks, max_error = 0, 0.
    for key, recorded in values.items():
        assert set(recorded) == expected
        value = list(recorded.values())
        n_sic = sum(v[0] is not None for v in value)
        n_hydro = sum(v[1] is not None and v[2] is not None for v in value)
        n_joint = sum(all(a is not None for a in v) for v in value)
        row = climate[key]
        for name, count in [("sic_valid_months", n_sic), ("hydro_valid_months", n_hydro),
                            ("joint_valid_months", n_joint), ("complete", int(n_joint == 80))]:
            assert int(row[name]) == count
            checks += 1
        for i, k in enumerate(VARS):
            if n_joint == 80:
                d = abs(float(row[k])-math.fsum(v[i] for v in value)/80)
                assert d < 1e-10
                max_error = max(max_error, d)
            else:
                assert row[k] == ""
            checks += 1
    return {"site_months": sum(len(v) for v in values.values()), "checks": checks,
            "max_abs_climatology_difference": max_error}


def run(args):
    with archive(args.input_dir, "frame") as z:
        frame = index([r for r in table(z, "opportunity_tiles.csv") if r["band_km"] == "5"], "tile")
    with archive(args.input_dir, "analogue") as z:
        legacy = json.loads(z.read("result.json"))
        scores = [r for r in table(z, "transfer_scores.csv") if
                  (r["species"], r["metric"], r["mode"]) == ("GEPE", "euclidean3", "native_exclusion")]
        original = {(r["tile"], r["experiment"], r["period"]): r
                    for r in table(z, "primary_tile_analogues.csv") if r["species"] == "GEPE"}
    with archive(args.input_dir, "future") as z:
        raw = table(z, "primary_tile_scenarios.csv")
    assert len(frame) == 1722 and len(raw) == 1401*12 and len(original) == 1401*4
    assert len(scores) == 32 and len({r["block"] for r in scores}) == 5

    # Derive Q90 with exact rational equal-block probability masses.
    blocks = Counter(r["block"] for r in scores)
    cumulative = Fraction(0)
    for r in sorted(scores, key=lambda r: float(r["distance"])):
        cumulative += Fraction(1, len(blocks)*blocks[r["block"]])
        if cumulative >= Fraction(9, 10):
            threshold = float(r["distance"])
            break
    assert all(abs(float(r["threshold"]) - threshold) < 1e-12 for r in original.values())

    # Recover the raw conditional vectors independently from the native model anomalies.
    baseline, area, weight, fields = {}, {}, {}, {}
    for r in raw:
        tile = r["tile"]
        obs = coordinates(r, "_observed")
        change = coordinates(r, "_native_delta")
        val = tuple(a+b for a, b in zip(obs, change))
        val = (min(100, max(0, val[0])), *val[1:])
        assert math.dist(val, coordinates(r, "_conditional")) < 1e-10
        assert frame[tile]["rock_pixels"] == r["rock_pixels"] and frame[tile]["block"] == r["block"]
        assert baseline.setdefault(tile, obs) == obs
        assert area.setdefault(tile, float(r["rock_area_m2"])) == float(r["rock_area_m2"])
        assert weight.setdefault(tile, int(r["rock_pixels"])) == int(r["rock_pixels"])
        k = r["experiment"], r["period"], r["model"]
        group = fields.setdefault(k, {})
        assert tile not in group
        group[tile] = val

    tiles = sorted(baseline, key=int)
    assert len(tiles) == 1401 and len(fields) == 12
    assert set(fields) == {(s, p, m) for s in EXPERIMENTS for p in PERIODS for m in MODELS}
    assert all(set(field) == set(tiles) for field in fields.values())
    weight_sum = sum(weight.values())
    mean = [math.fsum(weight[t]*baseline[t][j] for t in tiles)/weight_sum for j in range(3)]
    sd = [math.sqrt(math.fsum(weight[t]*(baseline[t][j]-mean[j])**2 for t in tiles)/weight_sum)
          for j in range(3)]
    assert math.dist(sd, legacy["standardization"]["sd"]) < 1e-11
    refs = [scaled(baseline[t], sd) for t in tiles if frame[t]["recorded_GEPE"] == "1"]
    assert len(refs) == 37
    total = math.fsum(area.values())
    assert abs(total/1e6 - legacy["area_km2"]) < 1e-9

    manifest = index(csv_table(args.sites), "site_id")
    monthly_check = None
    bridge_error = {}
    if args.baseline_only:
        complete, modern = {}, {}
    else:
        all_climate = index(csv_table(args.climate), "site_id")
        expected_extra = {"grid__" + k for k in manifest}
        bridges = {k for k in all_climate if k.startswith("bridge__")}
        assert len(bridges) == 3 and set(all_climate) == set(manifest) | expected_extra | bridges
        monthly_check = monthly_replay(args.climate.parent / "monthly.csv", all_climate)
        for k in sorted(bridges):
            tile = k.split("__", 1)[1]
            vector = coordinates(all_climate[k], "")
            assert frame[tile]["recorded_GEPE"] == "1"
            bridge_error[k] = [abs(a-b) for a,b in zip(vector, baseline[tile])]
            assert max(bridge_error[k]) < 1e-7
        climate = {k: all_climate[k] for k in manifest}
        check_coverage(manifest, climate)
        complete = {k: scaled(coordinates(r, ""), sd) for k, r in climate.items() if r["complete"] == "1"}
        modern = {k: v for k, v in complete.items() if manifest[k]["modern_evidence"] == "1"}
    ext_groups = {"modern": modern, "all": complete}
    area_summary = []
    site_minima = []
    for key, field in [(("observed", "1995-2014", "observed"), baseline), *sorted(fields.items())]:
        experiment, period, model = key
        source_tiles = []
        minima_by_site = {k: math.inf for k in complete}
        external = {g: {"dmin": math.inf, "external": [], "unique": []} for g in ext_groups}
        for t in tiles:
            target = scaled(field[t], sd)
            ant = min(math.dist(target, ref) for ref in refs) <= threshold + 1e-12
            if model == "observed":
                assert all(ant == bool(int(original[t, s, p]["baseline_analogue"]))
                           for s in EXPERIMENTS for p in PERIODS)
            else:
                assert ant == bool(int(original[t, experiment, period][model]))
            if ant:
                source_tiles.append(t)
            # Shared calculations across reference panels; ties are deterministic by site ID.
            distances = {site: math.dist(target, v) for site, v in complete.items()}
            for site, distance in distances.items():
                minima_by_site[site] = min(distance, minima_by_site[site])
            for name, subset in ext_groups.items():
                if not subset:
                    continue
                d, site = min((distances[site], site) for site in subset)
                stat = external[name]
                if d < stat["dmin"]:
                    stat.update(dmin=d, closest_tile=t, closest_site=site,
                                axis_delta_sd=[a-b for a, b in zip(target, subset[site])])
                if d <= threshold + 1e-12:
                    stat["external"].append(t)
                    if not ant:
                        stat["unique"].append(t)
        site_minima.extend({"site_id": site, "region": manifest[site]["region"], "experiment": experiment,
                            "period": period, "model": model, "min_distance": distance}
                           for site, distance in sorted(minima_by_site.items()))
        base_area = math.fsum(area[t] for t in source_tiles)
        result = {"experiment": experiment, "period": period, "model": model,
                  "old_tiles": len(source_tiles), "old_rock_area_fraction": base_area/total}
        for name, stat in external.items():
            if not ext_groups[name]:
                result[name] = {"n_external_refs": 0}
                continue
            gain = math.fsum(area[t] for t in stat["unique"])
            result[name] = {"n_external_refs": len(ext_groups[name]), "closest_distance": stat["dmin"],
                            "closest_tile": stat["closest_tile"], "closest_site": stat["closest_site"],
                            "closest_target_minus_reference_sd_SIC_SSS_SST": stat["axis_delta_sd"],
                            "external_match_tiles": len(stat["external"]), "new_match_tiles": len(stat["unique"]),
                            "external_match_area_fraction": math.fsum(area[t] for t in stat["external"])/total,
                            "new_match_area_km2": gain/1e6,
                            "expanded_rock_area_fraction": (base_area+gain)/total}
        area_summary.append(result)
    return {"threshold": threshold, "sd": sd, "mapped_rock_km2": total/1e6,
            "tile_fields_replayed": 1401*13, "V32_tile_flag_assertions": 1401*(4+12),
            "external_references": {"modern": sorted(modern), "all": sorted(complete)},
            "monthly_readback": monthly_check, "Antarctic_bridge_abs_errors": bridge_error,
            "areas": area_summary, "external_site_minima": site_minima}


def compare_analysis(replay, summary_path):
    """Compare the Q90 colony-point panels with the independently derived areas."""
    report = json.loads(summary_path.read_text(encoding="utf-8"))
    assert abs(report["area_km2"] - replay["mapped_rock_km2"]) < 1e-8
    expected = {(p["model"], p["experiment"], p["period"]): p for p in replay["areas"]}
    assert len(report["primary"]) == len(expected) == 13
    checks = 0
    max_error = 0
    rows = csv_table(summary_path.parent / "scenario_area.csv")
    for group, subset in [("modern", "modern_all"), ("all", "all_years")]:
        panel = [r for r in rows if r["geometry"] == "colony" and r["reference_set"] == subset
                 and float(r["quantile"]) == .9]
        assert len(panel) == 13 and {(r["model"],r["experiment"],r["period"]) for r in panel} == set(expected)
        for r in panel:
            key = (r["model"], r["experiment"], r["period"])
            p = expected[key]
            ext = p[group]
            metrics = {"threshold": replay["threshold"], "old_tiles": p["old_tiles"],
                       "external_complete": ext["n_external_refs"], "old_pct": 100*p["old_rock_area_fraction"]}
            if ext["n_external_refs"]:
                metrics.update(external_min_distance=ext["closest_distance"], added_km2=ext["new_match_area_km2"],
                               added_tiles=ext["new_match_tiles"], expanded_tiles=p["old_tiles"]+ext["new_match_tiles"],
                               external_match_tiles=ext["external_match_tiles"], expanded_pct=100*ext["expanded_rock_area_fraction"])
            else:
                assert r["external_min_distance"] == ""
                metrics.update(added_km2=0, added_tiles=0, expanded_tiles=p["old_tiles"], external_match_tiles=0,
                               expanded_pct=100*p["old_rock_area_fraction"])
            rr = [r]
            if group == "modern":
                rr.append(next(a for a in report["primary"] if (a["model"],a["experiment"],a["period"]) == key))
            for row in rr:
                for k, value in metrics.items():
                    d = abs(float(row[k])-value)
                    assert d < 1e-9, (key, subset, k, row[k], value)
                    checks += 1
                    max_error = max(max_error, d)
    per_site = {(r["site_id"], r["model"], r["experiment"], r["period"]): float(r["min_distance"])
                for r in csv_table(summary_path.parent / "site_minima.csv") if r["geometry"] == "colony"}
    assert len(replay["external_site_minima"]) == len(per_site)
    for row in replay["external_site_minima"]:
        key = tuple(row[n] for n in ("site_id", "model", "experiment", "period"))
        err = abs(per_site[key]-row["min_distance"])
        assert err < 1e-9
        max_error = max(max_error, err)
    return {"independent_metric_comparisons": checks, "independent_site_minima": len(per_site),
            "max_abs_difference": max_error}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("input_dir", "sites", "climate", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--analysis", type=Path, help="Compare with the main V34 summary and area CSV")
    args = parser.parse_args()
    replay = run(args)
    if args.analysis:
        assert not args.baseline_only
        replay["V34_comparison"] = compare_analysis(replay, args.analysis)
    args.output.write_text(json.dumps(replay, indent=2, allow_nan=False) + "\n", encoding="utf-8")
