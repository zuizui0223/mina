#!/usr/bin/env python3
"""Verify the original response-blind lock on a relocated machine, then prepare."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "model"
ORIGINAL_LOCK_BLOB = "037d50da81e750278d90e847071749a8e3fc8a3b"
ORIGINAL_DESIGN_BLOB = "e3a0e2669dbb12c8ee8b4deb81693f28cfcaa55a"
EXPECTED_RECORDS = {"aerial": 111, "satellite": 272}
ARRAY_TOL = 1e-12


def read_json(p):
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def sha(p):
    b = p.read_bytes()
    return {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def blob(p):
    b = p.read_bytes()
    return hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()


def require(test, message):
    if not test:
        raise RuntimeError(message)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--receipt", type=Path, required=True)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    work = args.work.resolve()
    receipt_path = args.receipt.resolve()
    work.mkdir(parents=True, exist_ok=False)
    rec = {"status": "PREPARATION_STARTED", "response_access_started": False,
           "response_access_completed": False, "mode": "metadata_only" if args.verify_only else "empirical",
           "raw_workbook_or_empirical_json_exported": False}
    write_json(receipt_path, rec)
    try:
        lock_path = MODEL / "design/design_lock.json"
        design_path = MODEL / "design/design.json"
        require(blob(lock_path) == ORIGINAL_LOCK_BLOB, "Original committed design lock blob mismatch")
        require(blob(design_path) == ORIGINAL_DESIGN_BLOB, "Original committed design blob mismatch")
        original = read_json(lock_path)
        design = read_json(design_path)
        require(design["status"] == "DESIGN_READY_RESPONSES_UNOPENED", "Original design status mismatch")
        require(design["manifest"]["biological_response_magnitudes_read_by_script"] is False, "Original design not blind")
        require(design["manifest"]["input_pins"] == original["input_pins"], "Original design and lock pins differ")
        require(design["site_ids"] == original["site_ids"] and len(design["site_ids"]) == 27, "Original roster mismatch")
        require(design["environmental_terms"] == original["environmental_terms"], "Original term order mismatch")
        require(design["manifest"]["observation_records"] == EXPECTED_RECORDS, "Original observation counts mismatch")
        expected = hashlib.sha256(json.dumps(design["environment"], separators=(",", ":")).encode()).hexdigest()
        require(expected == original["environment_sha256"], "Original exact environmental matrix hash mismatch")
        pins = {}
        for label, pinned in original["input_pins"].items():
            marker = "/" + ROOT.name + "/"
            require(marker in pinned["path"], "Unexpected original path layout: " + label)
            relocated = (ROOT / pinned["path"].split(marker, 1)[1]).resolve()
            require(relocated.is_relative_to(ROOT), "Relocated path escapes audit directory: " + label)
            actual = sha(relocated)
            require(actual == {k:pinned[k] for k in ("sha256", "bytes")}, "Pinned input changed: " + label)
            pins[label] = {"path": str(relocated.relative_to(ROOT)), **actual}
        rec.update(original_lock_blob=ORIGINAL_LOCK_BLOB, original_design_blob=ORIGINAL_DESIGN_BLOB,
                   original_environment_sha256=expected, verified_input_pins=pins, original_lock=original)
        local = work / "local_design"
        command = [sys.executable, str(MODEL / "prepare_inputs.py"), "--audit-dir", str(ROOT),
                   "--design-output", str(local), "--cache", str(work / "source_cache")]
        subprocess.run(command, check=True)
        local_lock = read_json(local / "design_lock.json")
        rebuilt = read_json(local / "design.json")
        for k in ("status", "contract_version", "years", "transition_years", "site_ids",
                  "region_labels", "environmental_terms"):
            require(rebuilt[k] == design[k], "Rebuilt design differs: " + k)
        for k in ("observation_records", "n_sites", "n_regions", "expected_region_deletions",
                  "n_adjacent_observed_pairs", "aerial_calibration", "region_deletion_support"):
            require(rebuilt["manifest"][k] == design["manifest"][k], "Rebuilt metadata differs: " + k)
        require(rebuilt["manifest"]["biological_response_magnitudes_read_by_script"] is False, "Rebuilt design not blind")
        require(set(local_lock["input_pins"]) == set(pins), "Rebuilt pin labels differ")
        for label, pinned in local_lock["input_pins"].items():
            require({k:pinned[k] for k in ("sha256","bytes")} ==
                    {k:pins[label][k] for k in ("sha256","bytes")}, "Rebuilt input pin differs: " + label)
        a = np.asarray(design["environment"], dtype=float)
        b = np.asarray(rebuilt["environment"], dtype=float)
        require(a.shape == b.shape == (27,9,5), "Rebuilt environmental dimensions differ")
        require(np.isfinite(a).all() and np.isfinite(b).all(), "Nonfinite environmental data")
        max_delta = float(np.max(np.abs(a-b)))
        require(max_delta <= ARRAY_TOL, "Rebuilt environment outside frozen numerical tolerance")
        rec.update(status="FROZEN_DESIGN_VERIFIED", local_lock=local_lock,
                   maximum_absolute_environment_difference=max_delta,
                   numerical_tolerance=ARRAY_TOL, n_sites=27, n_regions=8, observation_records=EXPECTED_RECORDS)
        write_json(receipt_path, rec)
        print("EMPEROR_PRECHECK " + json.dumps({"status":rec["status"],"max_abs_delta":max_delta,
              "n_sites":27,"n_regions":8,"records":EXPECTED_RECORDS,"response_access_started":False}), flush=True)
        if args.verify_only:
            return
        rec.update(status="PINNED_RESPONSE_PREPARATION_STARTED", response_access_started=True)
        write_json(receipt_path, rec)
        ready_path = work / "empirical_ready_local.json"
        subprocess.run(command + ["--allow-response-read", "--output", str(ready_path)], check=True)
        ready = read_json(ready_path)
        require(ready["status"] == "EMPIRICAL_INPUTS_READY", "Empirical preparation did not pass")
        require(ready["manifest"]["biological_response_magnitudes_read_by_script"] is True, "Missing response access record")
        for k in ("contract_version", "years", "transition_years", "site_ids", "region_labels", "environmental_terms"):
            require(ready[k] == design[k], "Empirical design differs: " + k)
        require(np.array_equal(np.asarray(ready["environment"], dtype=float), b), "Empirical local matrix differs from verified matrix")
        require(len(ready["observations"]["aerial"]["adult_count"]) == 111, "Unexpected aerial response count")
        require(len(ready["observations"]["satellite"]["area_m2"]) == 272, "Unexpected satellite response count")
        ready["environment"] = design["environment"]
        ready["manifest"]["scaling"] = design["manifest"]["scaling"]
        ready["manifest"]["portable_execution"] = {
            "original_design_blob": ORIGINAL_DESIGN_BLOB, "original_lock_blob": ORIGINAL_LOCK_BLOB,
            "original_environment_sha256": expected, "maximum_absolute_rebuild_difference": max_delta,
            "environment_used": "original persisted frozen matrix, no numerical recomputation"}
        fit_input = work / "empirical_fit_input.json"
        write_json(fit_input, ready)
        rec.update(status="EMPIRICAL_INPUTS_READY", response_access_completed=True,
                   verified_workbooks=ready["manifest"]["verified_workbooks"],
                   fit_input_digest=sha(fit_input), environment_used="original exact frozen matrix")
        write_json(receipt_path, rec)
        print("EMPEROR_READY " + json.dumps({"status":rec["status"],"records":EXPECTED_RECORDS,
              "response_access_completed":True,"raw_magnitudes_printed":False}), flush=True)
    except Exception as exc:
        rec.update(status="EMPIRICAL_PREPARATION_HOLD" if rec["response_access_started"] else "PRE_RESPONSE_DESIGN_HOLD",
                   error_type=type(exc).__name__, error=str(exc))
        write_json(receipt_path, rec)
        print("EMPEROR_HOLD " + json.dumps({"status":rec["status"],"error":str(exc),
              "response_access_started":rec["response_access_started"]}), file=sys.stderr, flush=True)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
