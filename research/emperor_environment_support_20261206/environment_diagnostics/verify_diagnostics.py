"""Independent saved-table validation via fixed-effect least-squares projection.

No network access and no biological response data. This verifies that the
reported demeaning, correlations and SVD conditioning can be reconstructed from
the archived monthly/annual environmental tables.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd


def main():
    out = Path(__file__).resolve().parent
    variables = ["thetao_degC", "so_source_1e3", "sic_fraction"]
    monthly = pd.read_csv(out / "monthly_environment.csv")
    annual = pd.read_csv(out / "annual_environment.csv")
    residuals = pd.read_csv(out / "transformed_environment.csv")
    result = json.loads((out / "result.json").read_text())
    n_annual = 0
    max_annual = 0.
    for row in annual.itertuples(index=False):
        months = range(1, 13) if row.aggregation == "calendar_year" else range(4, 12)
        subset = monthly[(monthly.site_id == row.site_id) & (monthly.year == row.year) & monthly.month.isin(months)]
        assert len(subset) == len(months)
        values = subset[variables].to_numpy(dtype=float)
        means = values.sum(axis=0) / len(months)
        saved = np.array([getattr(row, v) for v in variables])
        assert np.allclose(means, saved, rtol=0, atol=1e-9, equal_nan=True)
        if np.isfinite(means).any():
            max_annual = max(max_annual, float(np.nanmax(np.abs(means - saved))))
        n_annual += 1
    spec_checks = []
    for spec in result["diagnostic_specifications"]:
        panel = annual[(annual.aggregation == spec["aggregation"]) & annual.included_for_environment_diagnostics].sort_values(["site_id", "year"])
        saved = residuals[(residuals.aggregation == spec["aggregation"]) & (residuals.transformation == spec["transformation"])].sort_values(["site_id", "year"])
        assert panel[["site_id", "year"]].to_records(index=False).tolist() == saved[["site_id", "year"]].to_records(index=False).tolist()
        colony = pd.get_dummies(panel.site_id, dtype=float).to_numpy()
        design = colony
        if spec["transformation"] == "colony_and_year":
            year = pd.get_dummies(panel.year, dtype=float).to_numpy()
            design = np.column_stack([colony, year])
        original = panel[variables].to_numpy(dtype=float)
        predicted = design @ np.linalg.lstsq(design, original, rcond=None)[0]
        direct = original - predicted
        archived = saved[variables].to_numpy(dtype=float)
        error = float(np.max(np.abs(direct - archived)))
        assert error < 2e-9
        corr = np.corrcoef(archived, rowvar=False)
        assert np.max(np.abs(corr - np.array(spec["correlation_matrix"]))) < 2e-10
        z = (archived - archived.mean(axis=0)) / archived.std(axis=0, ddof=1)
        singular = np.linalg.svd(z, compute_uv=False)
        condition = float(np.linalg.cond(z))
        assert abs(condition - spec["standardized_design_condition_number"]) < 2e-9
        assert np.max(np.abs(singular - spec["singular_values"])) < 2e-9
        vifs = np.diag(np.linalg.inv(corr))
        assert np.max(np.abs(vifs - np.array([spec["vif"][v] for v in variables]))) < 2e-9
        spec_checks.append(dict(aggregation=spec["aggregation"], transformation=spec["transformation"],
                               rows=len(panel), fixed_effect_design_rank=int(np.linalg.matrix_rank(design)),
                               max_abs_residual_difference=error))
    qa = dict(status="PASS", annual_rows_reconstructed=n_annual, max_abs_annual_difference=max_annual,
              specification_checks=spec_checks,
              method="Independent dummy-variable least-squares projection of saved annual fields; numpy correlation/SVD/inverse-correlation replay",
              network_requests=0, biological_outcomes_read=False,
              limits="Input CSVs contain rounded values, so agreement is assessed with explicit absolute tolerances, not byte equality.")
    (out / "QA.json").write_text(json.dumps(qa, indent=2) + "\n")
    print(json.dumps(qa))


if __name__ == "__main__":
    main()
