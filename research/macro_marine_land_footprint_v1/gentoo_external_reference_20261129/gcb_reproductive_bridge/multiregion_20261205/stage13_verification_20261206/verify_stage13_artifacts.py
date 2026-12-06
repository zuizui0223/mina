"""Offline audit of pinned Stage12/13 output archives; never loads outcomes.

Usage: python verify_stage13_artifacts.py STAGE12.zip STAGE13.zip OUTPUT.json
This audits exports, not an independent re-extraction of original climate grids.
Requires numpy and pandas. No network calls.
"""
import csv
import hashlib
import io
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

PINS = {
    12: "a263d4b22420cb8d3833ae33ec0adc2173ea3e04a9cf09ebb6643a58f97001bb",
    13: "5477fad1ded600eeb71f0d25572f754eb80621d3066bfbda5f1558d527100b88",
}
METRICS = [
    "min0", "min1", "min2", "min3", "local_availability",
    "wide_availability", "local_compound", "compound_recovered",
    "compound_unmatched", "single_unmatched", "compound_unique_minimal",
    "compound_alternative_minimal", "unique_warming_freshening",
    "unique_warming_freshening_unmatched",
]


def archive(path, stage):
    data = Path(path).read_bytes()
    assert hashlib.sha256(data).hexdigest() == PINS[stage]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None
        names = z.namelist()
        assert len(names) == len(set(names)) == 7
        assert all(Path(n).name == n for n in names)
        raw = {n: z.read(n) for n in names}
    manifest = {}
    for line in raw["SHA256SUMS"].decode().splitlines():
        digest, name = line.split(maxsplit=1)
        name = name.removeprefix("*").removeprefix("./")
        assert name not in manifest and name != "SHA256SUMS"
        manifest[name] = digest
        assert hashlib.sha256(raw[name]).hexdigest() == digest
    assert set(manifest) == set(raw) - {"SHA256SUMS"}
    return raw, {"zip_sha256": PINS[stage], "bytes": len(data),
                 "member_sha256": manifest, "crc_and_complete_manifest": True}


def frame(raw, name):
    return pd.read_csv(io.BytesIO(raw[name]), float_precision="round_trip")


def close(a, b, tol=1e-12):
    np.testing.assert_allclose(a, b, rtol=0, atol=tol)


def sorted_frame(f, keys):
    return f.sort_values(keys).reset_index(drop=True)


def main():
    p12, p13, out = sys.argv[1:4]
    a12, meta12 = archive(p12, 12)
    a13, meta13 = archive(p13, 13)
    old = frame(a12, "climate_only_adjacent_contrasts.csv")
    new = frame(a13, "climate_only_adjacent_contrasts_M1_M2_M3.csv")
    annual = frame(a13, "historical_compound_by_site_year_scale.csv")
    regional = frame(a13, "historical_compound_regional_year_scale.csv")
    s12, s13 = [frame(a, "support_replay.csv") for a in (a12, a13)]
    rec12, rec13 = [json.loads(a["receipt.json"]) for a in (a12, a13)]
    assert old.shape == (325, 11) and new.shape == (325, 13)
    assert annual.shape == (1800, 20) and regional.shape == (144, 17)
    assert new.columns.tolist() == old.columns.tolist() + ["compound_prev", "compound_change"]
    pd.testing.assert_frame_equal(new[old.columns], old, check_exact=True)
    # Check original textual cell values as well as parsed IEEE floats.
    old_tokens = list(csv.DictReader(io.StringIO(a12["climate_only_adjacent_contrasts.csv"].decode())))
    new_tokens = list(csv.DictReader(io.StringIO(a13["climate_only_adjacent_contrasts_M1_M2_M3.csv"].decode())))
    token_match = all(all(x[k] == y[k] for k in x) for x, y in zip(old_tokens, new_tokens))
    assert token_match
    pd.testing.assert_frame_equal(s12, s13, check_exact=True)
    assert len(s13) == 50 and s13.passes.all()
    assert a12["SOURCE_AND_USE.md"] == a13["SOURCE_AND_USE.md"]
    assert rec13["source_receipt"] == rec12["source_receipt"]
    assert rec13["input_pins"]["stage12"] == PINS[12]
    for key in ["glorys_store", "glorys_units", "glorys_surface_elevation"]:
        assert rec13[key] == rec12[key]
    assert not annual.isna().any().any() and not regional.isna().any().any()
    assert np.isfinite(new.select_dtypes("number")).all().all()
    keys = ["region", "site", "year", "multiplier"]
    assert not annual.duplicated(keys).any()
    assert not new.duplicated(["region", "site", "year"]).any()
    sites = s13[["region", "site"]].drop_duplicates()
    assert sites.groupby("region").size().to_dict() == {"Pointe Geologie": 21, "Signy": 4}
    expected = {(r, s, y, f) for r, s in sites.itertuples(index=False, name=None)
                for y in range(1995, 2019) for f in (0.5, 1.0, 2.0)}
    assert set(annual[keys].itertuples(index=False, name=None)) == expected
    support = s13.set_index(["region", "site", "radius_km"])
    for row in annual.itertuples(index=False):
        assert row.n_local == support.loc[(row.region, row.site, 100), "common_centres"]
        assert row.n_wide == support.loc[(row.region, row.site, 1000), "common_centres"]
    assert ((annual[METRICS] >= 0) & (annual[METRICS] <= 1)).all().all()
    close(annual[["min0", "min1", "min2", "min3"]].sum(axis=1), 1)
    close(annual.min0, annual.local_availability)
    close(annual.min2 + annual.min3, annual.local_compound)
    close(annual.compound_recovered + annual.compound_unmatched, annual.local_compound)
    close(annual.single_unmatched + annual.compound_unmatched, 1 - annual.wide_availability)
    close(annual.compound_unique_minimal + annual.compound_alternative_minimal, annual.local_compound)
    for lower, upper in [("local_availability", "wide_availability"),
                         ("unique_warming_freshening", "min2"),
                         ("unique_warming_freshening", "compound_unique_minimal"),
                         ("unique_warming_freshening_unmatched", "unique_warming_freshening"),
                         ("unique_warming_freshening_unmatched", "compound_unmatched")]:
        assert (annual[lower] <= annual[upper] + 1e-12).all()
    implied_counts = annual[METRICS].mul(annual.n_local, axis=0).to_numpy()
    close(implied_counts, np.rint(implied_counts), 1e-10)
    for col, sign in [("local_availability", 1), ("wide_availability", 1),
                      ("local_compound", -1), ("compound_unmatched", -1)]:
        p = annual.pivot(index=["region", "site", "year"], columns="multiplier", values=col)
        assert p.shape == (600, 3)
        assert (sign * np.diff(p[[0.5, 1.0, 2.0]].to_numpy(), axis=1) >= -1e-12).all()
    independently_grouped = annual.groupby(["region", "year", "multiplier"], as_index=False)[METRICS].mean()
    pd.testing.assert_frame_equal(sorted_frame(regional, ["region", "year", "multiplier"]),
                                  sorted_frame(independently_grouped, ["region", "year", "multiplier"]),
                                  check_exact=False, rtol=0, atol=1e-14)
    lookup = annual[annual.multiplier == 1].set_index(["region", "site", "year"]).compound_unmatched
    for r in new.itertuples(index=False):
        assert r.year in range(2006, 2019) and r.previous_year == r.year - 1
        prev = lookup.loc[(r.region, r.site, r.previous_year)]
        current = lookup.loc[(r.region, r.site, r.year)]
        assert r.compound_prev == prev
        close(r.compound_change, current - prev, 1e-15)
    derived = {}
    for (region, f), g in regional[regional.year >= 2005].groupby(["region", "multiplier"]):
        g = g.sort_values("year")
        assert g.year.tolist() == list(range(2005, 2019))
        u = g.compound_unmatched
        summary = dict(compound_unmatched_mean=float(u.mean()),
                       compound_unmatched_range=[float(u.min()), float(u.max())],
                       nonzero_years=int((u > 0).sum()),
                       compound_change_sd=float(u.diff().dropna().std(ddof=1)),
                       mean_local_compound=float(g.local_compound.mean()),
                       mean_wide_availability=float(g.wide_availability.mean()),
                       mean_compound_recovered=float(g.compound_recovered.mean()),
                       mean_unique_warming_freshening=float(g.unique_warming_freshening.mean()),
                       mean_unique_warming_freshening_unmatched=float(g.unique_warming_freshening_unmatched.mean()))
        for key, value in summary.items():
            close(value, rec13["regional_summary_2005_2018"][region][str(f)][key], 1e-14)
        summary["nonzero_year_values"] = {str(int(y)): float(v) for y, v in zip(g.year, u) if v > 0}
        derived.setdefault(region, {})[str(f)] = summary
    assert (annual[["unique_warming_freshening", "unique_warming_freshening_unmatched"]] == 0).all().all()
    assert rec13["stage12_replay"] == {"annual_M1_M2": 600, "old_contrasts": 325, "support": 50, "geometry": 708}
    assert rec13["eligible_matched_regions_verified"] == 0
    assert not any(rec13[x] for x in ["biological_data_read", "real_models_fitted", "alternative_product_verified", "direct_observed_salinity_verified"])
    result = {
        "status": "OFFLINE_ARTIFACT_VERIFICATION_PASSED",
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": 47641781007, "head_sha": "809e111ceca845c199b0177816d35a2db9c03ee2",
        "artifacts": {"stage12": meta12, "stage13": meta13},
        "old_feature_rows_exact_numeric_and_textual": 325,
        "support_rows_exact": 50, "annual_site_year_scale_rows": 1800,
        "regional_year_scale_rows": 144, "m3_prev_and_change_rows_reconstructed": 325,
        "scalar_partition_checks": "all 1800 rows passed; integer-centre counts verified",
        "monotonic_site_year_series": 600,
        "source_receipt_and_attribution_preserved": True,
        "regional_summary_independently_recomputed": derived,
        "unique_warming_freshening_zero_rows": 1800,
        "scope": "Independent output audit. Original climate arrays were not re-extracted locally. Their replay and direct numerical checks are recorded by the successful pinned workflow. No biological validation or model fitting.",
    }
    Path(out).write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("artifacts", "regional_summary_independently_recomputed")}, indent=2))


if __name__ == "__main__":
    main()
