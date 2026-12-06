#!/usr/bin/env python3
"""Audit actual survey support without exporting abundance/area magnitudes.

The source-pinned XLSX files stay in an opaque external cache. Only source IDs,
dates and inclusion predicates are kept in records. Outcome cells are reduced
immediately to numeric availability and, for satellite exclusion only, zero.
The source code uses fixed 2023 day-of-year limits, including in leap years.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl


COMMIT = "13f71112da43c1fd082273677757b41c550457ed"
YEARS = tuple(range(2009, 2019))
MIN_DOY, MAX_DOY, NOV1_DOY = 244, 334, 305
INPUTS = {
    "colony_attributes.csv": ("data/colony_attributes.csv", "b27e18d5746a03279661748cbb427fa76183cd67"),
    "empe_aerial_2023-05-25.xlsx": ("data/empe_aerial_2023-05-25.xlsx", "9458734d11a6e289a2bbecd423f5aba8b2d96bae"),
    "empe_satellite_2023-05-25.xlsx": ("data/empe_satellite_2023-05-25.xlsx", "a964360e2cc9bc6303199e0971a4e7d40f793752"),
    "script1_PrepareData.R": ("analysis/script1_PrepareData.R", "38ab4815b6a33931fa92d4c88d9c4789f41e8994"),
}


def hash_input(path: Path, repo_path: str, expected: str) -> dict:
    payload = path.read_bytes()
    git_sha = hashlib.sha1(b"blob " + str(len(payload)).encode() + b"\0" + payload).hexdigest()
    if git_sha != expected:
        raise ValueError(f"Pinned input hash mismatch: {path.name}")
    return {"filename": path.name, "repo_path": repo_path, "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(), "git_blob_sha1": git_sha,
            "url": f"https://github.com/davidiles/EMPE_Global/blob/{COMMIT}/{repo_path}"}


def text_cell(cell):
    """Match readxl's empty/error handling and default whitespace trimming."""
    if cell.data_type == "e" or cell.value is None:
        return None
    value = cell.value
    if isinstance(value, str):
        value = value.strip()
        return value if value else None
    return value


def numeric_flags(value) -> tuple[bool, bool, bool]:
    """Return availability, zero, conversion-failure; never retain magnitude."""
    if value is None:
        return False, False, False
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return False, False, True
    if math.isnan(numeric):
        return False, False, False
    return True, numeric == 0, False


def integer_metadata(value):
    if value is None:
        return None
    try:
        numeric = float(value)
        return int(numeric) if math.isfinite(numeric) and numeric.is_integer() else None
    except (TypeError, ValueError):
        return None


def retained_reason(record: dict, *, calendar: bool = False) -> str:
    """An empty reason means retained. The order documents source filtering."""
    if record["source"] == "aerial" and not record["adult_type"]:
        return "not_adult_count"
    if not record["outcome_nonmissing"]:
        return "outcome_unavailable_after_numeric_conversion"
    if record["year"] not in YEARS:
        return "outside_2009_2018"
    if not record["in_roster"]:
        return "outside_50_colony_roster"
    date = record["date"]
    if date is None:
        return "missing_or_invalid_date"
    doy = date.timetuple().tm_yday
    in_window = ((9, 1) <= (date.month, date.day) <= (11, 30)) if calendar else MIN_DOY <= doy <= MAX_DOY
    late = (date.month, date.day) >= (11, 1) if calendar else doy >= NOV1_DOY
    if not in_window:
        return "outside_calendar_window" if calendar else "outside_source_doy_window"
    if record["source"] == "satellite":
        if late and record["satellite_zero"]:
            return "late_satellite_apparent_absence_excluded"
        if record["source_remove_flag"]:
            return "source_remove_flag"
    return ""


def read_sanitized(path: Path, source: str, roster: set[str]):
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    sheet = workbook.worksheets[0]  # read_xlsx() default in the original code.
    rows = sheet.iter_rows()
    headers = [text_cell(c) for c in next(rows)]
    index = {name: i for i, name in enumerate(headers)}
    date_names = ("year", "month", "day") if source == "aerial" else ("img_year", "img_month", "img_day")
    outcome_name = "penguin_count" if source == "aerial" else "area_m2"
    required = {"site_id", outcome_name, *date_names}
    required.update({"count_type"} if source == "aerial" else {"remove", "img_qualit"})
    if not required.issubset(index):
        raise ValueError(f"Missing required metadata columns in {path.name}")
    records, type_audit = [], defaultdict(Counter)
    for excel_row, cells in enumerate(rows, 2):
        def take(name):
            return text_cell(cells[index[name]])
        site_id = take("site_id")
        year, month, day = [integer_metadata(take(name)) for name in date_names]
        try:
            date = dt.date(year, month, day)
        except (TypeError, ValueError):
            date = None
        # No outcome magnitude is assigned to a retained record or output.
        available, zero, failed = numeric_flags(take(outcome_name))
        adult = source == "satellite" or take("count_type") == "adults"
        quality = integer_metadata(take("img_qualit")) if source == "satellite" else None
        record = {
            "source": source, "source_excel_row": excel_row,
            "site_id": str(site_id) if site_id is not None else "",
            "year": year, "month": month, "day": day, "date": date,
            "in_roster": site_id in roster, "adult_type": adult,
            "outcome_nonmissing": available, "outcome_conversion_failed": failed,
            "satellite_zero": zero if source == "satellite" else False,
            "source_remove_flag": source == "satellite" and take("remove") is not None,
            "image_quality_valid_for_jags": source == "aerial" or quality in (1, 2, 3),
        }
        record["exclusion_reason"] = retained_reason(record)
        record["retained_source_exact"] = not record["exclusion_reason"]
        record["retained_calendar_sensitivity"] = not retained_reason(record, calendar=True)
        records.append(record)
        for name in required:
            cell = cells[index[name]]
            type_audit[name][f"{type(cell.value).__name__}|{cell.data_type}"] += 1
    sheet_metadata = {"source": source, "sheet": sheet.title, "n_excel_data_rows": len(records),
                      "columns_used": sorted(required), "cell_type_counts": dict(type_audit)}
    workbook.close()
    return records, sheet_metadata


def write_csv(path: Path, rows: list[dict]):
    if not rows:
        raise ValueError(f"Refusing to write untyped empty CSV: {path.name}")
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def self_check():
    """Scientific invariants: magnitude blindness and exact leap-year rules."""
    assert numeric_flags(1) == numeric_flags(987654321.25)
    assert numeric_flags("1.25") == numeric_flags(42)
    assert numeric_flags(0)[:2] == (True, True)
    assert numeric_flags(None)[:2] == (False, False)
    r = dict(source="satellite", adult_type=True, outcome_nonmissing=True,
             year=2012, in_roster=True, date=dt.date(2012, 8, 31),
             satellite_zero=False, source_remove_flag=False)
    assert retained_reason(r) == ""
    assert retained_reason(r, calendar=True) == "outside_calendar_window"
    r.update(date=dt.date(2012, 10, 31), satellite_zero=True)
    assert retained_reason(r) == "late_satellite_apparent_absence_excluded"
    assert retained_reason(r, calendar=True) == ""
    r.update(date=dt.date(2012, 11, 30), satellite_zero=False)
    assert retained_reason(r) == "outside_source_doy_window"
    assert retained_reason(r, calendar=True) == ""
    r.update(date=None)
    assert retained_reason(r) == "missing_or_invalid_date"
    return "7 groups of invariance and boundary checks passed"


def run(cache: Path, output: Path):
    checks = self_check()
    manifest = [hash_input(cache / name, rp, sha) for name, (rp, sha) in INPUTS.items()]
    source_code = (cache / "script1_PrepareData.R").read_text()
    for expected in ['year_range <- 2009:2018', 'ymd("2023-09-01")', 'ymd("2023-11-30")',
                     'ymd("2023-11-01")', '!(yday >= nov1_yday & area_m2 == 0)', 'subset(sat2, is.na(remove))']:
        if expected not in source_code:
            raise ValueError("Expected source inclusion rule not found")
    with (cache / "colony_attributes.csv").open(newline="", encoding="utf-8") as handle:
        colonies = list(csv.DictReader(handle))
    site_ids = {row["site_id"] for row in colonies}
    assert len(colonies) == len(site_ids) == 50
    assert len({row["ice_reg"] for row in colonies}) == 8
    records, sheets = [], []
    for source, filename in [("aerial", "empe_aerial_2023-05-25.xlsx"), ("satellite", "empe_satellite_2023-05-25.xlsx")]:
        recs, info = read_sanitized(cache / filename, source, site_ids)
        records.extend(recs)
        sheets.append(info)
    cell_counts, calendar_counts = Counter(), Counter()
    for record in records:
        key = (record["site_id"], record["year"], record["source"])
        if record["retained_source_exact"]:
            cell_counts[key] += 1
        if record["retained_calendar_sensitivity"]:
            calendar_counts[key] += 1
    panel, site_summary = [], []
    for colony in sorted(colonies, key=lambda row: row["site_id"]):
        sid = colony["site_id"]
        observed, calendar_observed = [], []
        for year in YEARS:
            aerial = cell_counts[(sid, year, "aerial")]
            satellite = cell_counts[(sid, year, "satellite")]
            calendar_total = sum(calendar_counts[(sid, year, src)] for src in ("aerial", "satellite"))
            observed.append(bool(aerial + satellite))
            calendar_observed.append(bool(calendar_total))
            panel.append(dict(site_id=sid, site_name=colony["site_name"], ice_reg=colony["ice_reg"],
                              year=year, observed=int(bool(aerial + satellite)),
                              n_aerial_surveys=aerial, n_satellite_surveys=satellite,
                              observed_calendar_sensitivity=int(bool(calendar_total))))
        pairs = sum(a and b for a, b in zip(observed[:-1], observed[1:]))
        site_summary.append(dict(site_id=sid, site_name=colony["site_name"], ice_reg=colony["ice_reg"],
                                 n_observed_years=sum(observed), n_consecutive_observed_year_pairs=pairs,
                                 meets_8_observed_years=int(sum(observed) >= 8),
                                 observed_years=";".join(str(y) for y, yes in zip(YEARS, observed) if yes),
                                 n_calendar_observed_years=sum(calendar_observed),
                                 n_calendar_consecutive_pairs=sum(a and b for a,b in zip(calendar_observed[:-1],calendar_observed[1:]))))
    regions = []
    for region in sorted({c["ice_reg"] for c in colonies}):
        subset = [s for s in site_summary if s["ice_reg"] == region]
        eligible = [s for s in subset if s["meets_8_observed_years"]]
        regions.append(dict(ice_reg=region, n_colonies=len(subset),
                            n_colonies_any_observation=sum(s["n_observed_years"] > 0 for s in subset),
                            n_colonies_ge8_observed_years=len(eligible),
                            median_observed_years=statistics.median(s["n_observed_years"] for s in subset),
                            min_observed_years=min(s["n_observed_years"] for s in subset),
                            max_observed_years=max(s["n_observed_years"] for s in subset),
                            n_observed_colony_years=sum(s["n_observed_years"] for s in subset),
                            n_consecutive_observed_pairs=sum(s["n_consecutive_observed_year_pairs"] for s in subset),
                            n_consecutive_pairs_ge8_colonies=sum(s["n_consecutive_observed_year_pairs"] for s in eligible)))
    exact_differences = [r for r in records if r["retained_source_exact"] != r["retained_calendar_sensitivity"]]
    invalid_quality = [r for r in records if r["retained_source_exact"] and not r["image_quality_valid_for_jags"]]
    summary = dict(source_commit=COMMIT, period=[2009, 2018], n_colonies=50, n_fast_ice_regions=8,
                   n_colonies_with_any_observation=sum(s["n_observed_years"] > 0 for s in site_summary),
                   n_colonies_ge8_observed_years=sum(s["meets_8_observed_years"] for s in site_summary),
                   n_regions_with_ge8_colonies=sum(r["n_colonies_ge8_observed_years"] > 0 for r in regions),
                   n_observed_colony_years=sum(s["n_observed_years"] for s in site_summary),
                   n_consecutive_observed_pairs=sum(s["n_consecutive_observed_year_pairs"] for s in site_summary),
                   observation_year_histogram=dict(sorted(Counter(s["n_observed_years"] for s in site_summary).items())),
                   records_kept_by_source=dict(Counter(r["source"] for r in records if r["retained_source_exact"])),
                   first_exclusion_reason_by_source={src: dict(Counter(r["exclusion_reason"] or "retained" for r in records if r["source"] == src)) for src in ("aerial", "satellite")},
                   n_records_different_under_calendar_windows=len(exact_differences),
                   n_colony_years_different_under_calendar_windows=sum(p["observed"] != p["observed_calendar_sensitivity"] for p in panel),
                   n_retained_records_with_invalid_image_quality=len(invalid_quality),
                   self_check=checks,
                   interpretation="Observed means a retained measurement exists; zero is not missing. Latent-filled years are never counted. This is a support audit, not a biological result or the full environmental feasibility decision.")
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "colony_year_observation_support.csv", panel)
    write_csv(output / "colony_observation_support.csv", site_summary)
    write_csv(output / "region_observation_support.csv", regions)
    public_record_fields = ["source", "source_excel_row", "site_id", "year", "month", "day",
                            "exclusion_reason", "retained_source_exact", "retained_calendar_sensitivity"]
    write_csv(output / "record_inclusion_audit.csv", [{k: r[k] for k in public_record_fields} for r in records])
    (output / "observation_support_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    provenance = dict(audited_at_jst=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(),
                      source_repository="davidiles/EMPE_Global", source_commit=COMMIT,
                      inputs=manifest, workbook_metadata=sheets,
                      outcome_handling="Raw workbooks read by a script only. Numeric count/area magnitudes are immediately reduced to availability and satellite zero predicates, never printed or written to outputs.",
                      date_rules="Source-exact fixed DOY 244..334 inclusive, satellite zeros excluded DOY >=305. Calendar-window sensitivity is reported separately.",
                      note="Original source README says 2008–2018; pinned executable preparation uses 2009–2018.")
    (output / "input_manifest.json").write_text(json.dumps(provenance, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    run(args.cache, args.output)
