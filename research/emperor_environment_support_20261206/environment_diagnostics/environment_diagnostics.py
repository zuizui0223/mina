"""Cache-only, outcome-blind preparation and conditioning of T/S/SIC features."""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import io
import json
import sys
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

AUDIT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIT_DIR))
from audit_environment import Fetch, NativeGlorys, MONTHS, OSI, distances, read_osi, scalar_attr, sha  # noqa: E402

VARIABLES = ("thetao_degC", "so_source_1e3", "sic_fraction")
YEARS = tuple(range(2009, 2018))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


class CacheOnlyFetch(Fetch):
    """Refuse all network access, including accidental missing-chunk retries."""

    def get(self, url, cap=8_000_000):
        p = self.cache / (sha(url.encode()) + ".bin")
        if not p.is_file():
            raise FileNotFoundError(f"Required original cached source absent; no network fallback: {url}")
        data = p.read_bytes()
        if len(data) > cap:
            raise ValueError("cached source exceeds inherited byte cap")
        with self.lock:
            self.receipts[url] = dict(url=url, bytes=len(data), sha256=sha(data), cache_name=p.name)
        return data


def load_inputs():
    paths = ["physical_summary.json", "colony_coverage.csv", "mapping.csv", "support_masks.npz",
             "source_receipts.json", "sources/colony_attributes.csv",
             "observation_support/colony_observation_support.csv"]
    missing = [p for p in paths if not (AUDIT_DIR / p).is_file()]
    if missing:
        raise FileNotFoundError("Physical audit not complete; wait for " + ", ".join(missing))
    result = json.loads((AUDIT_DIR / "physical_summary.json").read_text())
    assert result["status"] == "EXECUTED_PHYSICAL_SUPPORT_AUDIT"
    assert result["colonies"] == 50 and result["ecological_models_fitted"] is False
    coverage = pd.read_csv(AUDIT_DIR / "colony_coverage.csv")
    mapping = pd.read_csv(AUDIT_DIR / "mapping.csv", float_precision="round_trip")
    colonies = pd.read_csv(AUDIT_DIR / "sources/colony_attributes.csv",
                           usecols=["site_id", "site_name", "lat", "lon", "ice_reg"])
    obs = pd.read_csv(AUDIT_DIR / "observation_support/colony_observation_support.csv",
                     usecols=["site_id", "n_observed_years", "meets_8_observed_years"])
    assert len(colonies) == len(obs) == 50 and colonies.site_id.is_unique and obs.site_id.is_unique
    assert np.array_equal(obs.n_observed_years.to_numpy() >= 8, obs.meets_8_observed_years.astype(bool).to_numpy())
    with np.load(AUDIT_DIR / "support_masks.npz") as masks:
        assert list(zip(masks["year"], masks["month"])) == MONTHS
        assert np.array_equal(masks["osi_id"], mapping.osi_flat_id)
        common = np.asarray(masks["joint_valid"].all(axis=0), bool)
        support = np.asarray(masks["joint_valid"], bool)
    loc = []
    for row in colonies.itertuples():
        d = distances(row.lat, row.lon, mapping.osi_lat.to_numpy(), mapping.osi_lon.to_numpy())
        disc = (d > 2) & (d <= 100)
        local = disc & common
        cr = coverage[(coverage.site_id == row.site_id) & (coverage.radius_km == 100)]
        assert len(cr) == 2 and set(cr.first_year) == {2008, 2009}
        full = cr.set_index("first_year").loc[2008]
        assert int(local.sum()) == full.common_joint_centres
        assert len(mapping.loc[local, ["glorys_y", "glorys_x"]].drop_duplicates()) == full.distinct_common_glorys_cells
        loc.append(local)
    local = np.stack(loc)
    first = coverage[(coverage.radius_km == 100) & (coverage.first_year == 2008)][
        ["site_id", "passes_physical_screen", "common_joint_centres", "distinct_common_glorys_cells", "common_fraction"]]
    second = coverage[(coverage.radius_km == 100) & (coverage.first_year == 2009)][
        ["site_id", "passes_physical_screen", "common_joint_centres"]].rename(columns={
            "passes_physical_screen": "passes_physical_2009", "common_joint_centres": "common_joint_centres_2009"})
    eligible = colonies.merge(first, on="site_id", validate="one_to_one").merge(second, on="site_id", validate="one_to_one").merge(obs, on="site_id", validate="one_to_one")
    eligible["included_for_environment_diagnostics"] = eligible.passes_physical_screen.astype(bool) & (eligible.n_observed_years >= 8)
    eligible["physical_calendar_disagreement"] = (eligible.passes_physical_screen != eligible.passes_physical_2009) | (eligible.common_joint_centres != eligible.common_joint_centres_2009)
    pins = {p: digest(AUDIT_DIR / p) for p in paths}
    pins["parent:PROTOCOL.md"] = digest(AUDIT_DIR / "PROTOCOL.md")
    pins["PROTOCOL.md"] = digest(Path(__file__).with_name("PROTOCOL.md"))
    pins["environment_diagnostics.py"] = digest(__file__)
    return result, mapping, colonies, support, local, eligible, pins


def features(cache, mapping, colonies, support, local, parent, workers):
    fetch = CacheOnlyFetch(cache)
    source = NativeGlorys(fetch)
    units = {key: source.meta[key + "/.zattrs"].get("units") for key in ("so", "thetao")}
    assert units["so"] == "1e-3" and units["thetao"] == "degrees_C", units
    gy, gx = mapping.glorys_y.to_numpy(dtype=int), mapping.glorys_x.to_numpy(dtype=int)
    assert np.allclose(source.lat[gy], mapping.glorys_lat, atol=1e-7, rtol=0)
    assert np.allclose(source.lon[gx], mapping.glorys_lon, atol=1e-7, rtol=0)
    ids = mapping.osi_flat_id.to_numpy(dtype=int)
    fields = {}

    def hydro(item):
        salinity = source.surface("so", item)[gy, gx]
        temperature = source.surface("thetao", item)[gy, gx]
        return item, salinity, temperature

    # h5py files are decoded serially; no extra raw fields are downloaded.
    ice = {}
    for j, item in enumerate(MONTHS):
        raw = fetch.get(OSI.format(year=item[0], month=item[1]))
        lat, lon, marine, valid, flags, definitions = read_osi(raw, item)
        fingerprint = sha(np.ascontiguousarray(np.column_stack([lat, lon])).tobytes())
        assert fingerprint == parent["osi_grid_sha256"]
        assert np.array_equal(lat[ids], mapping.osi_lat.to_numpy())
        assert np.array_equal(lon[ids], mapping.osi_lon.to_numpy())
        with h5py.File(io.BytesIO(raw), "r") as f:
            sic = f["ice_conc"][0].ravel().astype(float) * scalar_attr(f["ice_conc"].attrs["scale_factor"]) / 100.
        ice[item] = sic[ids]
        assert np.all(valid[ids][support[j]])
    with cf.ThreadPoolExecutor(max_workers=workers) as executor:
        for item, salinity, temperature in executor.map(hydro, MONTHS):
            fields[item] = (temperature, salinity, ice[item])
    records = []
    for c, colony in enumerate(colonies.itertuples()):
        keep = local[c]
        n = int(keep.sum())
        for year, month in MONTHS:
            row = dict(site_id=colony.site_id, site_name=colony.site_name, ice_reg=colony.ice_reg,
                       year=year, month=month, common_osi_centres=n)
            for key, values in zip(VARIABLES, fields[(year, month)]):
                if n:
                    assert np.isfinite(values[keep]).all(), (colony.site_id, year, month, key)
                    row[key] = float(np.mean(values[keep]))
                else:
                    row[key] = np.nan
            records.append(row)
    df = pd.DataFrame(records)
    assert len(df) == 50 * 132 and not df.duplicated(["site_id", "year", "month"]).any()
    original_receipts = {r["url"]: r for r in json.loads((AUDIT_DIR / "source_receipts.json").read_text())}
    for url, receipt in fetch.receipts.items():
        assert url in original_receipts and receipt["sha256"] == original_receipts[url]["sha256"], url
    source_meta = dict(units=units, depth_m=-float(source.elev[source.depth]),
                       source_cache_records_verified=len(fetch.receipts), network_requests=0)
    return df, source_meta


def diagnostics(monthly, eligibility, out):
    seasons = {"calendar_year": tuple(range(1, 13)), "april_november": tuple(range(4, 12))}
    eligible_ids = set(eligibility.loc[eligibility.included_for_environment_diagnostics, "site_id"])
    assert len(eligible_ids) >= 1
    annuals = []
    transformed_rows = []
    summaries = []
    correlations = []
    vif_rows = []
    singular_rows = []
    for season, months in seasons.items():
        subset = monthly[monthly.year.isin(YEARS) & monthly.month.isin(months)]
        counts = subset.groupby(["site_id", "year"]).size()
        assert (counts == len(months)).all()
        annual = subset.groupby(["site_id", "site_name", "ice_reg", "year"], as_index=False)[list(VARIABLES)].mean()
        annual["aggregation"] = season
        annual["months_per_mean"] = len(months)
        annual["included_for_environment_diagnostics"] = annual.site_id.isin(eligible_ids)
        assert len(annual) == 50 * len(YEARS)
        annuals.append(annual)
        panel = annual[annual.included_for_environment_diagnostics].copy()
        assert len(panel) == len(eligible_ids) * len(YEARS)
        assert np.isfinite(panel[list(VARIABLES)]).all().all()
        assert not panel.duplicated(["site_id", "year"]).any()
        assert (panel.groupby("year").size() == len(eligible_ids)).all()
        assert (panel.groupby("site_id").size() == len(YEARS)).all()
        x = panel[list(VARIABLES)]
        colony_mean = panel.groupby("site_id")[list(VARIABLES)].transform("mean")
        year_mean = panel.groupby("year")[list(VARIABLES)].transform("mean")
        for transformation in ("within_colony", "colony_and_year"):
            residual = x - colony_mean
            if transformation == "colony_and_year":
                residual = residual - year_mean + x.mean(axis=0)
            audit = panel[["site_id", "ice_reg", "year"]].copy()
            audit[list(VARIABLES)] = residual
            audit["aggregation"] = season
            audit["transformation"] = transformation
            assert np.max(np.abs(audit.groupby("site_id")[list(VARIABLES)].mean().to_numpy())) < 1e-10
            if transformation == "colony_and_year":
                assert np.max(np.abs(audit.groupby("year")[list(VARIABLES)].mean().to_numpy())) < 1e-10
            transformed_rows.append(audit)
            values = residual.to_numpy(dtype=float)
            mean = np.mean(values, axis=0)
            sd = np.std(values, axis=0, ddof=1)
            specification = dict(aggregation=season, transformation=transformation,
                                 colonies=len(eligible_ids), regions=int(panel.ice_reg.nunique()),
                                 years=list(YEARS), rows=len(panel), variables=list(VARIABLES),
                                 sample_sd=dict(zip(VARIABLES, map(float, sd))),
                                 residual_abs_mean_max=float(np.max(np.abs(mean))))
            if not np.all(sd > 0):
                specification.update(status="ZERO_VARIANCE", zero_variance_variables=[k for k, s in zip(VARIABLES, sd) if s <= 0])
                summaries.append(specification)
                continue
            z = (values - mean) / sd
            corr = z.T @ z / (len(z) - 1)
            assert np.allclose(np.diag(corr), 1, atol=1e-12)
            singular = np.linalg.svd(z, compute_uv=False)
            rank = int(np.linalg.matrix_rank(z))
            condition = float(singular[0] / singular[-1]) if rank == len(VARIABLES) else None
            vif = np.diag(np.linalg.inv(corr)) if rank == len(VARIABLES) else None
            # Independent regression residual identity checks the inverse-correlation VIF.
            if vif is not None:
                for j in range(3):
                    others = np.delete(z, j, axis=1)
                    fitted = others @ np.linalg.lstsq(others, z[:, j], rcond=None)[0]
                    direct = float(np.sum(z[:, j]**2) / np.sum((z[:, j] - fitted)**2))
                    assert abs(direct - vif[j]) <= 1e-10 * max(1, direct)
            for j, variable in enumerate(VARIABLES):
                for k, other in enumerate(VARIABLES):
                    correlations.append(dict(aggregation=season, transformation=transformation,
                                             variable1=variable, variable2=other, correlation=float(corr[j, k])))
                vif_rows.append(dict(aggregation=season, transformation=transformation,
                                     variable=variable, vif=float(vif[j]) if vif is not None else None))
            for j, value in enumerate(singular):
                singular_rows.append(dict(aggregation=season, transformation=transformation, order=j + 1,
                                          singular_value=float(value), correlation_scale_singular_value=float(value / np.sqrt(len(z) - 1))))
            specification.update(status="FULL_RANK" if rank == 3 else "RANK_DEFICIENT", rank=rank,
                                 standardized_design_condition_number=condition,
                                 singular_values=list(map(float, singular)),
                                 correlation_matrix=corr.tolist(),
                                 vif=dict(zip(VARIABLES, map(float, vif))) if vif is not None else None)
            summaries.append(specification)
    pd.concat(annuals, ignore_index=True).to_csv(out / "annual_environment.csv", index=False, float_format="%.12g")
    pd.concat(transformed_rows, ignore_index=True).to_csv(out / "transformed_environment.csv", index=False, float_format="%.12g")
    pd.DataFrame(correlations).to_csv(out / "correlation_matrices.csv", index=False, float_format="%.12g")
    pd.DataFrame(vif_rows).to_csv(out / "vif.csv", index=False, float_format="%.12g")
    pd.DataFrame(singular_rows).to_csv(out / "singular_values.csv", index=False, float_format="%.12g")
    return summaries


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    parent, mapping, colonies, support, local, eligibility, pins = load_inputs()
    eligibility.to_csv(args.out / "eligibility.csv", index=False)
    write_json(args.out / "input_pins.json", pins)
    monthly, source_meta = features(args.cache, mapping, colonies, support, local, parent, args.workers)
    monthly.to_csv(args.out / "monthly_environment.csv", index=False, float_format="%.12g")
    specs = diagnostics(monthly, eligibility, args.out)
    result = dict(status="ENVIRONMENT_ONLY_DIAGNOSTICS_EXECUTED", primary_radius_km=100,
                  all_monthly_colonies=50, monthly_rows=len(monthly), years=list(YEARS),
                  eligible_colonies=int(eligibility.included_for_environment_diagnostics.sum()),
                  eligible_regions=int(eligibility.loc[eligibility.included_for_environment_diagnostics, "ice_reg"].nunique()),
                  physical_calendar_disagreement_ids=eligibility.loc[eligibility.physical_calendar_disagreement, "site_id"].tolist(),
                  source=source_meta, diagnostic_specifications=specs,
                  biological_outcomes_read=False, ecological_models_fitted=False,
                  fast_ice_included=False,
                  limits=["No separation from annual fast-ice effects has yet been demonstrated.",
                          "Environmental conditioning measures are descriptive, not tests of biological importance.",
                          "Shared observations and common physical drivers can connect data products.",
                          "The complete environmental panel is not a complete biological observation panel."])
    write_json(args.out / "result.json", result)
    (args.out / "SHA256SUMS").write_text("".join(digest(p) + "  " + p.name + "\n"
                                                 for p in sorted(args.out.iterdir()) if p.is_file() and p.name != "SHA256SUMS"))
    print("ENVIRONMENT_DIAGNOSTICS", json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
