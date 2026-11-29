"""Verify 80 months of new native fields against earlier Antarctic extraction artifacts."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

ICE_SHA256 = "9007f1d426d9fe2914782f7044d46fda8ec2f44c7ba6cac6cb55079e4de52f73"
HYDRO_SHA256 = "b52f0f5f534690fc26b3dd95b8a9db14d840c462362040c3939ba6d06f8d013f"
BRIDGE_TILES = {"161805", "155501", "130987"}
KEYS = {(tile, str(y), str(m)) for tile in BRIDGE_TILES for y in range(1995, 2015)
        for m in (8, 9, 10, 11)}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def archive_records(archive, name):
    matches = [n for n in archive.namelist() if Path(n).name == name]
    if len(matches) != 1:
        raise ValueError(f"Expected a single {name} in {archive.filename}")
    with archive.open(matches[0]) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def index_records(records, source, new=False, monthly=True):
    selected = {}
    for record in records:
        if new and not record["site_id"].startswith("bridge__"):
            continue
        tile = record["site_id"].removeprefix("bridge__") if new else record["tile"]
        key = (tile, record["year"], record["month"]) if monthly else tile
        wanted = KEYS if monthly else BRIDGE_TILES
        if key not in wanted:
            if new:
                raise ValueError(f"Unexpected bridge key in {source}: {key}")
            continue
        if key in selected:
            raise ValueError(f"Duplicate bridge key in {source}: {key}")
        selected[key] = record
    if selected.keys() != (KEYS if monthly else BRIDGE_TILES):
        raise ValueError(f"Incomplete bridge keys in {source}")
    return selected


def audit(ice, hydro, result_dir):
    if digest(ice) != ICE_SHA256 or digest(hydro) != HYDRO_SHA256:
        raise ValueError("Original Antarctic extraction artifact digest mismatch")
    with ZipFile(ice) as iz, ZipFile(hydro) as hz:
        legacy_ice = index_records(archive_records(iz, "monthly_120.csv"), "V26d")
        legacy_hydro = index_records(archive_records(hz, "hydro_monthly.csv"), "V27")
        legacy_map = index_records(archive_records(hz, "hydro_tiles.csv"), "V27 tile map", monthly=False)
    monthly_path = result_dir/"monthly.csv"
    climate_path = result_dir/"reference_climate.csv"
    with monthly_path.open(newline="") as f:
        new = index_records(csv.DictReader(f), "V34 monthly", new=True)
    with climate_path.open(newline="") as f:
        current = index_records(csv.DictReader(f), "V34 climate", new=True, monthly=False)
    errors = {v: [] for v in ("siconc", "sos", "tos")}
    for key in sorted(KEYS):
        old = (legacy_ice[key]["sic_pp"], legacy_hydro[key]["sss"], legacy_hydro[key]["sst_C"])
        for variable, expected in zip(errors, old, strict=True):
            error = abs(float(new[key][variable])-float(expected))
            if not error <= 1e-8:
                raise ValueError(f"{key}, {variable}: discrepancy of {error}")
            errors[variable].append(error)
    geometry = {}
    for tile in sorted(BRIDGE_TILES):
        a, b = current[tile], legacy_map[tile]
        new_ij = [int(a["wet_y"]), int(a["wet_x"])]
        old_ij = [int(b["wet_y"]), int(b["wet_x"])]
        dist_error = abs(float(a["hydro_distance_km"])-float(b["distance_km"]))
        if new_ij != old_ij or not dist_error <= 1e-8:
            raise ValueError(f"GLORYS grid or distance mismatch {tile}")
        geometry[tile] = {"wet_yx": new_ij, "previous_wet_yx": old_ij,
                          "distance_km": float(a["hydro_distance_km"]),
                          "abs_distance_discrepancy_km": dist_error}
    return {"status": "VERIFIED_NATIVE_MONTHLY_ANTARCTIC_BRIDGES",
            "source_artifacts": {"v26d": {"id": 15171205908, "sha256": ICE_SHA256},
                                 "v27": {"id": 15170756736, "sha256": HYDRO_SHA256}},
            "input_sha256": {"monthly.csv": digest(monthly_path),
                             "reference_climate.csv": digest(climate_path)},
            "period": "1995-2014 Aug-Nov", "tile_months": len(KEYS),
            "value_checks": sum(len(v) for v in errors.values()),
            "checks_per_variable": {k: len(v) for k, v in errors.items()},
            "max_abs_difference_by_variable": {k: max(v) for k, v in errors.items()},
            "glorys_native_mapping": geometry}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("v26d_zip", "v27_zip", "v34_result_dir", "output_json"):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    data = audit(a.v26d_zip, a.v27_zip, a.v34_result_dir)
    a.output_json.write_text(json.dumps(data, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(f"Verified {data['value_checks']} original monthly values across three Antarctic tiles")


if __name__ == "__main__":
    main()
