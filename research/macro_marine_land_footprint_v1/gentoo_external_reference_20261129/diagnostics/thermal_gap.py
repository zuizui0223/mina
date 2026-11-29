"""Diagnose SSP5-8.5 late-century analogue losses for original and expanded gentoo references."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist

PINS = {
    "frame": "13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060",
    "analogue": "2b3066535396dd9c5b8d813a7a7870873ee0a885cab1ae5ffdbed02617105dd7",
    "future": "bac958ee1c96168e730a1f5c23c13614da6d3da322d04ee29ee504d857466e94",
}
AXES = ["siconc", "sos", "tos"]


def source(root, stem, name):
    path = root / (stem + ".zip")
    if hashlib.sha256(path.read_bytes()).hexdigest() != PINS[stem]:
        raise ValueError(path)
    with zipfile.ZipFile(path) as archive, archive.open(name) as f:
        return json.load(f) if name.endswith(".json") else pd.read_csv(f)


def diagnose(root, reference_file, destination):
    frame = source(root, "frame", "opportunity_tiles.csv")
    labels = frame.loc[frame.band_km == 5, ["tile", "recorded_GEPE"]]
    panel = source(root, "future", "primary_tile_scenarios.csv")
    archive = source(root, "analogue", "result.json")
    panel = panel.query("experiment=='ssp585' and period=='2081-2100'").merge(
        labels, on="tile", validate="many_to_one"
    )
    scale = np.array(archive["standardization"]["sd"])
    thresholds = {r["quantile"]:r["threshold"] for r in archive["analogue_scenarios"]
                  if r["species"] == "GEPE" and r["metric"] == "euclidean3"}
    external_sites = pd.read_csv(reference_file)
    if external_sites.site_id.duplicated().any() or not np.isfinite(external_sites[AXES]).all().all():
        raise ValueError("Expected a complete, deduplicated external reference")
    external = external_sites[AXES].to_numpy()
    groups = {"all_modern":external}
    cold = external_sites.region.isin(["South Georgia", "South Sandwich Islands"])
    if cold.any() and not cold.all():
        groups["Scotia_only"] = external[cold]
    output = []
    for model, rows in panel.groupby("model"):
        rows = rows.sort_values("tile")
        if len(rows) != 1401 or rows.recorded_GEPE.sum() != 37:
            raise ValueError("Unexpected frame")
        area = rows.rock_area_m2.to_numpy()
        obs = rows[[c+"_observed" for c in AXES]].to_numpy()
        future = rows[[c+"_conditional" for c in AXES]].to_numpy()
        original = obs[rows.recorded_GEPE == 1]
        for group, sites in groups.items():
            expanded = np.vstack((original,sites))
            for q, t in thresholds.items():
                tol = t * scale[2]
                def hit(values, refs):
                    return cdist(values / scale, refs / scale).min(axis=1) <= t+1e-12
                b = hit(obs, expanded)
                f = hit(future, expanded)
                ant_only = hit(future, original)
                foreign_only = hit(future, sites)
                loss = b & ~f
                temp = future[:, 2]
                thermal_ok = np.abs(temp[:,None]-expanded[None,:,2]).min(axis=1) <= tol + 1e-12
                warm_sites = sites[sites[:,2] > original[:,2].max()+2*tol,2]
                between = (temp > original[:,2].max()+tol) & (temp < warm_sites.min()-tol) if len(warm_sites) else np.zeros(len(temp), dtype=bool)
                categories = {
                    "temperature_matches_any_reference":thermal_ok,
                    "too_cold_for_all_references":temp < expanded[:,2].min()-tol,
                    "too_warm_for_all_references":temp > expanded[:,2].max()+tol,
                    "inside_first_gap_above_Antarctic_references":between & ~thermal_ok,
                }
                used = np.stack(list(categories.values())).sum(axis=0)
                if np.any(used>1):
                    raise ValueError("Nonexclusive temperature categories")
                categories["other_observed_temperature_gap"] = used==0
                if np.any(f & ~thermal_ok) or not np.array_equal(f, ant_only|foreign_only):
                    raise ValueError("Impossible match")
                base = dict(model=model,reference=group,quantile=q,threshold=t,tolerance_deg_C=tol,
                            baseline_pct=100*area[b].sum()/area.sum(),future_pct=100*area[f].sum()/area.sum(),
                            gained_due_to_new_reference_pct=100*area[f&~ant_only].sum()/area.sum(),
                            lost_km2=area[loss].sum()/1e6)
                for name,select in categories.items():
                    output.append({**base,"temperature_category":name,
                                   "share_of_gross_loss_pct":100*area[loss&select].sum()/area[loss].sum()})
    result=pd.DataFrame(output)
    totals=result.groupby(["model","reference","quantile"]).share_of_gross_loss_pct.sum()
    if not np.allclose(totals,100):
        raise ValueError("Loss accounting failed")
    result.to_csv(destination,index=False)


if __name__ == "__main__":
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("artifacts",type=Path)
    args.add_argument("reference",type=Path)
    args.add_argument("output",type=Path)
    parsed=args.parse_args()
    diagnose(parsed.artifacts, parsed.reference, parsed.output)
