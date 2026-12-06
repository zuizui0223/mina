#!/usr/bin/env python3
"""Freeze environment/design first; read pinned biological values only explicitly.

The default branch never opens an XLSX workbook.  --allow-response-read requires
an unchanged, previously saved design lock and then reproduces the exact source
inclusion flags.  Values are written only to the requested empirical JSON, never
printed.  Model fitting is a separate R command.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import importlib.util
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
import sys
import urllib.request

import numpy as np

CONTRACT = "emperor_lagged_attendance_v1"
COMMIT = "13f71112da43c1fd082273677757b41c550457ed"
YEARS = list(range(2009, 2019))
TRANSITIONS = list(range(2009, 2018))
TERMS = ["sic_linear", "sic_quadratic", "fastice", "temperature", "salinity"]
RAW_COLUMNS = ["sic_fraction", "sic_fraction_squared", "fastice_fraction", "thetao_degC", "so_source_1e3"]
WORKBOOKS = {
    "aerial": ("empe_aerial_2023-05-25.xlsx", "9458734d11a6e289a2bbecd423f5aba8b2d96bae"),
    "satellite": ("empe_satellite_2023-05-25.xlsx", "a964360e2cc9bc6303199e0971a4e7d40f793752"),
}
ROSTER_SHA256 = "472ee5e66ba3b8abea8c6c32230f860051e738ebd788b88890ad25b87c73a54a"


def digest(path):
    payload = Path(path).read_bytes()
    return {"sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)}


def read_csv(path):
    with Path(path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"Refusing an untyped empty table: {Path(path).name}")
    with Path(path).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def truth(value):
    if str(value).strip().lower() in {"1", "true"}:
        return True
    if str(value).strip().lower() in {"0", "false"}:
        return False
    raise ValueError("Unrecognized boolean metadata")


def finite(value, label):
    try:
        out = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Missing or invalid {label}") from exc
    if not math.isfinite(out):
        raise ValueError(f"Nonfinite {label}")
    return out


def keyed(rows, label):
    result = {}
    for row in rows:
        key = (row["site_id"], int(row["year"]))
        if key in result:
            raise ValueError(f"Duplicate site/year in {label}")
        result[key] = row
    return result


def conditioning(array):
    """Only environmental diagnostics: column rank, correlation and VIF."""
    x = np.asarray(array, dtype=float).reshape(-1, len(TERMS))
    sd = x.std(axis=0, ddof=1)
    if np.any(~np.isfinite(sd)) or np.any(sd <= 0):
        return {"rank": int(np.linalg.matrix_rank(x)), "zero_variance_terms": [TERMS[i] for i in np.flatnonzero(sd <= 0)],
                "singular_values": None, "condition_number": None, "vif": None}
    z = (x - x.mean(axis=0)) / sd
    singular = np.linalg.svd(z, compute_uv=False)
    rank = int(np.linalg.matrix_rank(z))
    correlation = np.corrcoef(z, rowvar=False)
    vif = np.diag(np.linalg.inv(correlation)).tolist() if rank == len(TERMS) else None
    return {"rank": rank, "zero_variance_terms": [], "n_environment_rows": len(z),
            "standardized_singular_values": singular.tolist(),
            "standardized_condition_number": float(singular[0] / singular[-1]) if rank == len(TERMS) else None,
            "correlation": correlation.tolist(), "vif": dict(zip(TERMS, vif)) if vif is not None else None}


def build_design(audit, fastice_path):
    paths = {
        "joint_support": audit / "joint_support_summary.json",
        "source_roster": audit / "sources/colony_attributes.csv",
        "source_inclusion_flags": audit / "observation_support/record_inclusion_audit.csv",
        "observation_support": audit / "observation_support/colony_observation_support.csv",
        "observation_input_manifest": audit / "observation_support/input_manifest.json",
        "annual_environment": audit / "environment_diagnostics/annual_environment.csv",
        "fastice_features": fastice_path,
        "fastice_metric_protocol": audit / "fastice_source/calendar_metric_protocol.json",
        "source_filter_code": audit / "observation_support/audit_observation_support.py",
        "model_protocol": audit / "model/MODEL_PROTOCOL.md",
        "preparation_code": Path(__file__).resolve(),
        "r_runner": audit / "model/run_model.R",
        "jags_model": audit / "model/model_state_space.jags",
    }
    for label, path in paths.items():
        if not path.is_file():
            raise ValueError(f"Required fixed input is absent: {label} ({path.name})")
    pins = {label: {"path": str(path.resolve()), **digest(path)} for label, path in paths.items()}
    if pins["source_roster"]["sha256"] != ROSTER_SHA256:
        raise ValueError("The colony roster differs from the pinned source commit")
    candidates = json.loads(paths["joint_support"].read_text())["eligible_site_ids"]
    if len(candidates) != len(set(candidates)):
        raise ValueError("Duplicate preexisting candidate ID")
    colonies = {r["site_id"]: r for r in read_csv(paths["source_roster"])}
    if len(colonies) != 50 or not set(candidates) <= colonies.keys():
        raise ValueError("Unexpected source roster / eligibility relation")
    fast = keyed(read_csv(fastice_path), "fast-ice features")
    env = keyed([r for r in read_csv(paths["annual_environment"]) if r["aggregation"] == "calendar_year"
                 and int(r["year"]) in TRANSITIONS], "calendar environmental features")
    source_support = {r["site_id"]: r for r in read_csv(paths["observation_support"])}
    flags = read_csv(paths["source_inclusion_flags"])
    raw_manifest = json.loads(paths["observation_input_manifest"].read_text())
    if raw_manifest["source_commit"] != COMMIT:
        raise ValueError("Unexpected observation source revision")
    roster, excluded = [], []
    for sid in sorted(candidates, key=lambda s: (float(colonies[s]["lon"]), s)):
        incomplete = []
        for year in TRANSITIONS:
            if (sid, year) not in fast:
                raise ValueError(f"Fast-ice source extraction incomplete: {sid}, {year}")
            f = fast[(sid, year)]
            if not truth(f["support_complete"]) or int(f["n_time_steps"]) != 24:
                incomplete.append(year)
            else:
                val = finite(f["fastice_fraction"], "supported fast-ice fraction")
                if not 0 <= val <= 1:
                    raise ValueError("Fast-ice fraction outside [0,1]")
        if incomplete:
            excluded.append({"site_id": sid, "ice_reg": colonies[sid]["ice_reg"],
                             "reason": "incomplete source-defined local marine support in fixed 3 km buffer",
                             "years": incomplete})
        else:
            roster.append(sid)
    regions = [colonies[s]["ice_reg"] for s in roster]
    if len(set(regions)) < 5:
        raise ValueError("Fewer than the original five required regions after fixed support intersection")
    raw = np.empty((len(roster), len(TRANSITIONS), len(TERMS)), dtype=float)
    for i, sid in enumerate(roster):
        for j, year in enumerate(TRANSITIONS):
            if (sid, year) not in env:
                raise ValueError(f"Missing fixed calendar environment: {sid}, {year}")
            e = env[(sid, year)]
            if int(e["months_per_mean"]) != 12:
                raise ValueError("Incomplete calendar environmental mean")
            ice = finite(e["sic_fraction"], "ordinary sea-ice concentration")
            if not 0 <= ice <= 1:
                raise ValueError("SIC outside [0,1]")
            raw[i, j, :] = [ice, ice * ice, finite(fast[(sid, year)]["fastice_fraction"], "fast ice"),
                             finite(e["thetao_degC"], "temperature"), finite(e["so_source_1e3"], "salinity")]
    means = raw.mean(axis=1, keepdims=True)
    centered = raw - means
    scales = centered.reshape(-1, len(TERMS)).std(axis=0, ddof=1)
    if np.any(~np.isfinite(scales)) or np.any(scales <= 0):
        raise ValueError("A fixed environmental term has no within-colony variation")
    design = centered / scales
    two_way = design - design.mean(axis=0, keepdims=True)
    diagnostics = {"within_colony": conditioning(design), "after_colony_and_common_year_effects": conditioning(two_way),
                   "threshold_policy": "Rank 5 is required for the fixed full design; VIF/condition number are descriptive and never select terms, windows or radii."}
    if diagnostics["after_colony_and_common_year_effects"]["rank"] != len(TERMS):
        raise ValueError("The fixed five-column environmental design is rank deficient after colony and year effects")
    retained_flags = [r for r in flags if truth(r["retained_source_exact"]) and r["site_id"] in roster]
    n_by_source = Counter(r["source"] for r in retained_flags)
    if not n_by_source["aerial"] or not n_by_source["satellite"]:
        raise ValueError("Both source observation types are required for the fixed joint model")
    calibration = []
    roster_rows = []
    for sid in roster:
        counts = Counter(r["source"] for r in retained_flags if r["site_id"] == sid)
        sup = source_support[sid]
        row = {"site_id": sid, "site_name": colonies[sid]["site_name"], "ice_reg": colonies[sid]["ice_reg"],
               "n_observed_years": int(sup["n_observed_years"]),
               "adjacent_observed_pairs": int(sup["n_consecutive_observed_year_pairs"]),
               "n_aerial": counts["aerial"], "n_satellite": counts["satellite"]}
        roster_rows.append(row)
        if counts["aerial"]:
            calibration.append({"site_id": sid, "ice_reg": row["ice_reg"], "n_aerial": counts["aerial"]})
    expected_regions = sorted({colonies[s]["ice_reg"] for s in candidates})
    region_deletions = []
    for region in expected_regions:
        remaining = [r for r in retained_flags if colonies[r["site_id"]]["ice_reg"] != region]
        counts = Counter(r["source"] for r in remaining)
        mask = np.array([r != region for r in regions])
        d = design[mask]
        # Scaling is inherited from the frozen full design for comparable units.
        residual = d - d.mean(axis=1, keepdims=True) - d.mean(axis=0, keepdims=True) + d.mean(axis=(0, 1), keepdims=True)
        region_deletions.append({"omitted_region": region, "n_sites": int(mask.sum()),
                                 "n_aerial": counts["aerial"], "n_satellite": counts["satellite"],
                                 "environment_rank_after_site_and_year": conditioning(residual)["rank"]})
    scaling = {"definition": "Subtract each colony's 2009–2017 mean of each raw term, then divide by pooled sample SD over the final balanced colony-year panel (ddof=1).",
               "sic_quadratic_definition": "Square original SIC fraction before within-colony centring; do not square standardized SIC anomalies.",
               "terms": TERMS, "raw_columns": RAW_COLUMNS,
               "pooled_within_colony_sd": dict(zip(TERMS, scales.tolist())),
               "site_raw_means": {sid: dict(zip(TERMS, means[i, 0, :].tolist())) for i, sid in enumerate(roster)},
               "regional_deletions": "Preserve these means/scales; no restandardization after removing a region."}
    manifest = {"source_repository": "davidiles/EMPE_Global", "source_commit": COMMIT,
                "contract_version": CONTRACT, "input_pins": pins,
                "source_raw_input_pins": raw_manifest["inputs"],
                "physical_primary_radius_km": 100, "fastice_local_radius_km": 3,
                "exposure_calendar": [2009, 2017], "response_calendar": [2009, 2018],
                "primary_transition": "calendar year t exposures to latent log_X[t+1] - log_X[t]",
                "source_day_of_season": "actual day-of-year minus 289; original fixed DOY 244..334 retained",
                "selection": "Preexisting physical+8-observed-year candidates intersect complete local fast-ice source support for all nine exposure years.",
                "n_candidate_sites": len(candidates), "n_sites": len(roster), "n_regions": len(set(regions)),
                "expected_region_deletions": expected_regions, "fastice_exclusions": excluded,
                "observation_records": dict(n_by_source), "aerial_calibration": calibration,
                "n_adjacent_observed_pairs": sum(r["adjacent_observed_pairs"] for r in roster_rows),
                "region_deletion_support": region_deletions,
                "design_diagnostics": diagnostics, "scaling": scaling,
                "biological_response_magnitudes_read_by_script": False,
                "fit_executed": False}
    contract = {"status": "DESIGN_READY_RESPONSES_UNOPENED", "contract_version": CONTRACT,
                "years": YEARS, "transition_years": TRANSITIONS, "site_ids": roster,
                "region_labels": regions, "environmental_terms": TERMS,
                "environment": design.tolist(), "manifest": manifest}
    environmental_rows = []
    for i, sid in enumerate(roster):
        for j, year in enumerate(TRANSITIONS):
            row = {"site_id": sid, "ice_reg": regions[i], "year": year}
            row.update({"raw_" + key: raw[i, j, k] for k, key in enumerate(TERMS)})
            row.update({"z_" + key: design[i, j, k] for k, key in enumerate(TERMS)})
            environmental_rows.append(row)
    return contract, roster_rows, environmental_rows, flags


def read_responses(contract, flags, audit, cache):
    """Execute only after the recorded design-lock comparison has succeeded."""
    import openpyxl
    spec = importlib.util.spec_from_file_location("source_inclusion_rules", audit / "observation_support/audit_observation_support.py")
    rules = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rules)
    flag_map = {(r["source"], int(r["source_excel_row"])): r for r in flags}
    if len(flag_map) != len(flags):
        raise ValueError("Duplicate source row in frozen inclusion audit")
    roster50 = {r["site_id"] for r in read_csv(audit / "sources/colony_attributes.csv")}
    site_map = {sid: i + 1 for i, sid in enumerate(contract["site_ids"])}
    output = {
        "aerial": {"adult_count": [], "site": [], "year": [], "day_of_season": []},
        "satellite": {"area_m2": [], "site": [], "year": [], "day_of_season": [], "image_quality": []},
    }
    receipts = []
    for source, (filename, expected_blob) in WORKBOOKS.items():
        path = cache / filename
        if not path.is_file():
            cache.mkdir(parents=True, exist_ok=True)
            url = f"https://raw.githubusercontent.com/davidiles/EMPE_Global/{COMMIT}/data/{filename}"
            with urllib.request.urlopen(url, timeout=60) as response:
                payload = response.read()
            path.write_bytes(payload)
        payload = path.read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(payload)).encode() + b"\0" + payload).hexdigest()
        if blob != expected_blob:
            raise ValueError(f"Pinned workbook hash mismatch: {filename}")
        receipts.append({"source": source, "filename": filename, "git_blob_sha1": blob, **digest(path)})
        book = openpyxl.load_workbook(path, read_only=True, data_only=True)
        rows = book.worksheets[0].iter_rows()
        headers = [rules.text_cell(c) for c in next(rows)]
        index = {name: j for j, name in enumerate(headers)}
        date_names = ("year", "month", "day") if source == "aerial" else ("img_year", "img_month", "img_day")
        outcome_name = "penguin_count" if source == "aerial" else "area_m2"
        seen = 0
        for excel_row, cells in enumerate(rows, 2):
            def take(name):
                return rules.text_cell(cells[index[name]])
            audit_row = flag_map[(source, excel_row)]
            sid = take("site_id")
            year, month, day = [rules.integer_metadata(take(n)) for n in date_names]
            try:
                date = dt.date(year, month, day)
            except (TypeError, ValueError):
                date = None
            available, zero, failed = rules.numeric_flags(take(outcome_name))
            rec = {"source": source, "adult_type": source == "satellite" or take("count_type") == "adults",
                   "outcome_nonmissing": available, "year": year, "in_roster": sid in roster50,
                   "date": date, "satellite_zero": zero if source == "satellite" else False,
                   "source_remove_flag": source == "satellite" and take("remove") is not None}
            retained = not rules.retained_reason(rec)
            def metadata_same(name, value):
                return audit_row[name] == ("" if value is None else str(value))
            if retained != truth(audit_row["retained_source_exact"]) or any(not metadata_same(k, v) for k, v in
                    (("site_id", sid), ("year", year), ("month", month), ("day", day))):
                raise ValueError("Pinned raw input and source-exact audit differ; no revised selection is permitted")
            seen += 1
            if not retained or sid not in site_map:
                continue
            value = finite(take(outcome_name), "retained response value")
            if value < 0 or (source == "aerial" and not value.is_integer()):
                raise ValueError("Retained response lies outside the original likelihood support")
            target = output[source]
            target["adult_count" if source == "aerial" else "area_m2"].append(int(value) if source == "aerial" else value)
            target["site"].append(site_map[sid])
            target["year"].append(year - YEARS[0] + 1)
            target["day_of_season"].append(date.timetuple().tm_yday - 289)
            if source == "satellite":
                quality = rules.integer_metadata(take("img_qualit"))
                if quality not in (1, 2, 3):
                    raise ValueError("Retained satellite image quality is invalid")
                target["image_quality"].append(quality)
        book.close()
        if seen != sum(r["source"] == source for r in flags):
            raise ValueError("The frozen source row count changed")
        key = "adult_count" if source == "aerial" else "area_m2"
        if len(output[source][key]) != contract["manifest"]["observation_records"][source]:
            raise ValueError("Retained source record count differs from the frozen metadata design")
    return output, receipts


def run(args):
    audit = args.audit_dir.resolve()
    design_dir = (args.design_output or audit / "model/design").resolve()
    fastice = (args.fastice or audit / "fastice_source/colony_calendar_fastice_features.csv").resolve()
    design, roster, environmental_rows, flags = build_design(audit, fastice)
    lock = {"contract_version": CONTRACT, "input_pins": design["manifest"]["input_pins"],
            "site_ids": design["site_ids"], "environmental_terms": TERMS,
            "environment_sha256": hashlib.sha256(json.dumps(design["environment"], separators=(",", ":")).encode()).hexdigest()}
    design_dir.mkdir(parents=True, exist_ok=True)
    lock_path = design_dir / "design_lock.json"
    if args.allow_response_read:
        if args.output is None:
            raise ValueError("--output empirical_inputs.json is required when reading response values")
        if not lock_path.is_file():
            raise ValueError("Run metadata preparation first to save a design lock before response access")
        if json.loads(lock_path.read_text()) != lock:
            raise ValueError("Environment, code or contract changed since metadata freeze; response values remain unopened")
        out = args.output.resolve()
        if out.exists():
            raise ValueError("Refusing to overwrite an existing empirical input JSON")
        observations, receipts = read_responses(design, flags, audit, args.cache.resolve())
        design["status"] = "EMPIRICAL_INPUTS_READY"
        design["observations"] = observations
        design["manifest"].update(biological_response_magnitudes_read_by_script=True, raw_magnitudes_printed=False,
                                  verified_workbooks=receipts, design_lock_sha256=digest(lock_path)["sha256"],
                                  preparation_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        out.parent.mkdir(parents=True, exist_ok=True)
        write_json(out, design)
        print(json.dumps({"status": design["status"], "n_sites": len(design["site_ids"]),
                          "n_regions": len(set(design["region_labels"])), "records": design["manifest"]["observation_records"],
                          "output": str(out), "output_sha256": digest(out)["sha256"], "response_values_printed": False}))
    else:
        write_json(design_dir / "design.json", design)
        write_json(lock_path, lock)
        write_json(design_dir / "scaling.json", design["manifest"]["scaling"])
        write_json(design_dir / "design_diagnostics.json", design["manifest"]["design_diagnostics"])
        write_csv(design_dir / "final_roster.csv", roster)
        write_csv(design_dir / "environment_design.csv", environmental_rows)
        write_csv(design_dir / "region_deletion_support.csv", design["manifest"]["region_deletion_support"])
        print(json.dumps({"status": design["status"], "n_sites": len(design["site_ids"]),
                          "n_regions": len(set(design["region_labels"])), "records": design["manifest"]["observation_records"],
                          "excluded_fastice": design["manifest"]["fastice_exclusions"],
                          "design_diagnostics": design["manifest"]["design_diagnostics"],
                          "design_directory": str(design_dir), "workbooks_opened": False}, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-dir", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--fastice", type=Path)
    parser.add_argument("--design-output", type=Path)
    parser.add_argument("--cache", type=Path, default=Path("/workspace/scratch/6231c98df84e/emperor_observation_cache"))
    parser.add_argument("--allow-response-read", action="store_true")
    parser.add_argument("--output", type=Path, help="Explicit empirical JSON target; required with --allow-response-read")
    arguments = parser.parse_args()
    try:
        run(arguments)
    except Exception as exc:
        print(json.dumps({"status": "INPUT_PREPARATION_HOLD", "error": str(exc), "fit_executed": False}), file=sys.stderr)
        raise SystemExit(1)
