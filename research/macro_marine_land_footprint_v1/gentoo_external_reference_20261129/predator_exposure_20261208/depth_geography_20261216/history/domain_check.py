"""Check latitude coverage of v0.23 search disks. No reanalysis fields are read."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

V023_SHA256 = "58d429df7591cdaaa614b56aca498de14a42140d377f57e751f814295d311ea9"
RADII = (100, 300, 500, 1000)
EARTH_KM = 6371.0
SOUTH_EDGE = -80.0

def check(source):
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != V023_SHA256:
        raise ValueError("Table S1 differs from the archived v0.23 input")
    with source.open(encoding="utf8") as stream:
        rows = [r for r in csv.DictReader(stream)
                if r["recorded_modern"] == "1" and r["eligible"] == "True"]
    if len(rows) != 108 or len({r["tile"] for r in rows}) != len(rows):
        raise ValueError("Unexpected v0.23 breeding tile frame")
    for r in rows:
        xy = [math.floor(float(r[k]) / 250000) for k in ('x', 'y')]
        if ":".join(map(str, xy)) != r["block"]:
            raise ValueError("Unexpected 250 km block coding")
    lat = [float(r['lat']) for r in rows]
    cases = []
    for radius in RADII:
        reaches = [y - math.degrees(radius / EARTH_KM) for y in lat]
        n = sum(reach < SOUTH_EDGE for reach in reaches)
        cases.append({"radius_km": radius, "southernmost_circle_edge_deg": min(reaches),
                      "disks_south_of_product_limit_in_part": n,
                      "disks_within_latitude_bounds": len(reaches) - n})
    return {"input": source.name, "sha256": digest,
            "source": "GLOBAL_MULTIYEAR_PHY_001_030",
            "unit": "10 km coastal tile with a modern breeding record",
            "latitude_limit_deg": SOUTH_EDGE, "sphere_radius_km": EARTH_KM,
            "tiles": len(rows), "blocks": len({x['block'] for x in rows}),
            "tile_latitude_range_deg": [min(lat), max(lat)],
            "coverage": cases,
            "scope": "Latitude bounds only. No wet-cell, time or depth completeness check."}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path, help="v0.23 tables/S1_coastal_tiles.csv")
    print(json.dumps(check(parser.parse_args().table), indent=2))
