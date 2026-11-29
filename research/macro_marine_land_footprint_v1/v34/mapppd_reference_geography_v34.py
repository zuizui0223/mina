"""Audit the latitude coverage of the exact MAPPPD v5 input used by V25b.

Run: python mapppd_reference_geography_v34.py OUTPUT [--source-dir INPUTS]
The optional directory contains release.json, sites.csv, p1.csv and p2.csv
with the published SHA-256 values. Only Python's standard library is needed.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from urllib.request import Request, urlopen

BASE = "https://www.penguinmap.com/api/v1/"
SOURCES = {
    "release.json": ("release/?format=json", "8f676f6498b1bc79708a67fb05d4ac8ee73249444e85402af87f6a3c64280a65"),
    "sites.csv": ("sites/?format=csv", "36059537701069c934227148d32296368943b978b988fb415e07873e48c5ae34"),
    "p1.csv": ("observations/?format=csv&page_size=5000&page=1", "cd751e43ab61d57a6e7d3c7e918d673cf699392ac4bfccd546d29b99ea62f075"),
    "p2.csv": ("observations/?format=csv&page_size=5000&page=2", "c2b054fb687d13eb93e67d48a2b492cd47c94ccdef75b562680b770ad6be18f3"),
}


def load_source(name, source_dir):
    path, expected = SOURCES[name]
    if source_dir is None:
        request = Request(BASE + path, headers={"User-Agent": "mina-source-audit/1.0"})
        with urlopen(request, timeout=60) as response:
            data = response.read(20_000_001)
    else:
        data = (source_dir / name).read_bytes()
    if len(data) > 20_000_000 or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Source bytes differ from V25b pin: {name}")
    return data


def rows(data):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError("Malformed CSV header")
    result = list(reader)
    if any(None in row or None in row.values() for row in result):
        raise ValueError("Malformed CSV row")
    return result


def counted_nests(row):
    # Match V25b, including numeric zeros before duplicate-group exclusion.
    try:
        value = float(row["count"].replace(",", "").strip())
        year = int(row["season"])
    except ValueError:
        return None
    if (row["type"] == "nests" and row["presence"] == "1"
            and math.isfinite(value) and 0 <= value < 1e10
            and 1890 <= year <= 2026 and str(year) == row["season"]):
        return value
    return None


def geometry(site_ids, sites):
    def site_description(site_id):
        site = sites[site_id]
        return {"site_id": site_id, "site_name": site["site_name"], "region": site["region"],
                "latitude": float(site["latitude"]), "longitude": float(site["longitude"])}

    locations = [site_description(k) for k in sorted(site_ids)]
    northern = [x for x in locations if x["latitude"] > -60]
    return {
        "sites": len(locations),
        "north_of_60S_sites": len(northern),
        "at_60S_sites": sum(x["latitude"] == -60 for x in locations),
        "latitude_min_max": [min(x["latitude"] for x in locations), max(x["latitude"] for x in locations)] if locations else [],
        "northernmost_site": max(locations, key=lambda x: x["latitude"]) if locations else None,
        "distinct_sites_by_source_region": dict(sorted(Counter(x["region"] for x in locations).items())),
    }


def audit(source_dir, output):
    data = {name: load_source(name, source_dir) for name in SOURCES}
    release = json.loads(data["release.json"])
    assert (release["version"], release["release_date"]) == ("5.0", "2026-10-21")
    assert release["license"].startswith("CC BY 4.0")
    site_rows = rows(data["sites.csv"])
    sites = {row["site_id"]: row for row in site_rows}
    page1, page2 = rows(data["p1.csv"]), rows(data["p2.csv"])
    obs = page1 + page2
    assert len(sites) == len(site_rows) == 729
    assert [len(page1), len(page2)] == [5000, 487]
    assert int(page1[-1]["id"]) + 1 == int(page2[0]["id"])
    assert len({row["id"] for row in obs}) == len(obs) == 5487
    for site in site_rows:
        assert site["region"] and site["site_name"] and site["mapppd_version"] == "5.0"
        assert -90 <= float(site["latitude"]) <= 90 and -180 <= float(site["longitude"]) <= 180
    for record in obs:
        assert sites[record["site_id"]]["site_name"] == record["site_name"]
        assert record["mapppd_version"] == "5.0"

    gentoo = [row for row in obs if row["species_id"] == "GEPE"]
    eligible = [row for row in gentoo if counted_nests(row) is not None]
    positive = [row for row in eligible if counted_nests(row) > 0]
    grouped = Counter((r["site_id"], r["season"]) for r in eligible)
    unique = [r for r in positive if grouped[r["site_id"], r["season"]] == 1]
    cohorts = {
        "GEPE_all_observation_types_and_flags": gentoo,
        "GEPE_presence_1_positive_nests": positive,
        "GEPE_single_eligible_record_per_site_season_positive_nests": unique,
        "GEPE_modern_2017_2023_positive_nests": [r for r in positive if 2017 <= int(r["season"]) <= 2023],
        "GEPE_V25b_modern_2017_2023_single_positive_nests_before_latitude_filter": [
            r for r in unique if 2017 <= int(r["season"]) <= 2023],
    }
    membership = {name: Counter(r["site_id"] for r in selection) for name, selection in cohorts.items()}
    metadata_gentoo = {k for k, v in sites.items() if "GEPE" in v["species"].split(";")}
    assert metadata_gentoo == set(membership["GEPE_all_observation_types_and_flags"])
    assert len(membership["GEPE_V25b_modern_2017_2023_single_positive_nests_before_latitude_filter"]) == 57
    summary = {}
    for name, selection in cohorts.items():
        years = [int(r["season"]) for r in selection]
        summary[name] = {
            **geometry(membership[name], sites),
            "source_rows": len(selection),
            "distinct_site_seasons": len({(r["site_id"], r["season"]) for r in selection}),
            "north_of_60S_rows": sum(float(sites[r["site_id"]]["latitude"]) > -60 for r in selection),
            "season_min_max": [min(years), max(years)] if years else [],
        }
    result = {
        "source_citation": release["citation"], "release_date": release["release_date"], "license": release["license"],
        "inputs": {n: {"url": BASE + s[0], "sha256": s[1], "bytes": len(data[n])} for n, s in SOURCES.items()},
        "source_observations_all_species": len(obs),
        "source_site_catalogue": geometry(sites, sites),
        "GEPE_record_flags": {f"{t}|presence={p}": n for (t, p), n in sorted(Counter(
            (r["type"], r["presence"]) for r in gentoo).items())},
        "cohorts": summary,
        "interpretation": "A gap in this exact API snapshot concerns source coverage; species absence north of 60 S cannot be inferred. Site counts precede tiling and environmental complete-case filters.",
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "mapppd_geography_v34.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with (output / "mapppd_gepe_sites_v34.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ["site_id", "site_name", "region", "latitude", "longitude", *cohorts]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for site_id in sorted(metadata_gentoo):
            row = {f: sites[site_id][f] for f in fields[:5]}
            row.update({name: counts[site_id] for name, counts in membership.items()})
            writer.writerow(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source-dir", type=Path)
    args = parser.parse_args()
    audit(args.source_dir, args.output)
