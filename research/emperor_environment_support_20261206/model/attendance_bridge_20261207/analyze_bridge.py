"""Evaluate a descriptive warm/fresh contrast using simultaneous empirical draws."""
import argparse
import io
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

SOURCE = "e3c3c7793ec7d11e360c9439298594ecb6d77f15"
ROOT = "research/emperor_environment_support_20261206/"
TERMS = ["temperature", "salinity"]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "scratch", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    def source(name):
        return subprocess.check_output(["git","-C",str(args.repo),"show",SOURCE+":"+ROOT+name])
    def table(name):
        return pd.read_csv(io.BytesIO(source(name)))
    scale = json.loads(source("model/design/scaling.json"))["pooled_within_colony_sd"]
    panel = table("model/design/environment_design.csv")
    obs = table("observation_support/colony_year_observation_support.csv")
    roster = table("model/design/final_roster.csv").set_index("site_id")
    keys = ["site_id","ice_reg","year"]
    obs = obs[obs.site_id.isin(roster.index)].copy()
    panel = panel.merge(obs[keys+["observed"]],on=keys,validate="one_to_one")
    next_obs = obs[keys+["observed"]].copy()
    next_obs.year -= 1
    panel = panel.merge(next_obs.rename(columns={"observed":"observed_next"}),on=keys,validate="one_to_one")
    assert len(panel)==243 and len(obs)==270 and len(roster)==27
    panel["paired"] = (panel.observed==1)&(panel.observed_next==1)
    paired = panel[panel.paired]
    assert paired.groupby("site_id").size().sort_index().equals(roster.adjacent_observed_pairs.sort_index())
    for term in TERMS:
        raw = panel["raw_"+term]
        centered = raw - raw.groupby(panel.site_id).transform("mean")
        np.testing.assert_allclose(centered / scale[term],panel["z_"+term],rtol=0,atol=1e-10)
    panel["selected"] = panel.paired & (panel.z_temperature>0) & (panel.z_salinity<0)
    selected = panel[panel.selected]
    # Average available years in each represented site, sites in each region, then regions.
    zcols = ["z_"+t for t in TERMS]
    site = selected.groupby(["ice_reg","site_id"])[zcols].mean()
    climate = site.groupby("ice_reg").mean().mean()
    assert climate.z_temperature>0 and climate.z_salinity<0
    support = panel.groupby("ice_reg").agg(sites=("site_id","nunique"),possible=("year","size"),
                observed_both=("paired","sum"),warm_fresh=("selected","sum"))
    support["warm_fresh_sites"] = selected.groupby("ice_reg").site_id.nunique().reindex(support.index,fill_value=0)
    support.to_csv(args.out/"region_support.csv",lineterminator="\n")
    readback=json.loads((args.scratch/"all_fit_readbacks.json").read_text())
    assert not readback["missing_fits"] and not readback["unexpected_fits"]
    assert len(readback["numerical_passes"])==10 and set(readback["numerical_passes"])==set(readback["expected_fits"])
    diagnostics=[]
    coefficients=[]
    for fit,record in sorted(readback["observed_fits"].items()):
        assert record["input_status"]=="EMPIRICAL_INPUTS_READY" and record["inferential_ready"]
        diagnostics.append(dict(fit=fit,max_rhat=record["max_Rhat"],min_key_ess=record["min_key_ESS"],
                                status=record["status"]))
        for row in record["coefficients"]:
            coefficients.append(dict(fit=fit,term=row["term"],median=row["median"],q025=row["q025"],
                                     q975=row["q975"],p_positive=row["prob_positive"]))
    pd.DataFrame(diagnostics).to_csv(args.out/"fit_diagnostics.csv",index=False,lineterminator="\n")
    pd.DataFrame(coefficients).to_csv(
        args.out/"empirical_coefficients.csv",index=False,lineterminator="\n")
    out=[]
    for fit in sorted(set(readback["expected_fits"])-{"ice"}):
        record = readback["observed_fits"][fit]
        draws = pd.read_csv(args.scratch/(fit+".csv"))
        assert len(draws)==30000 and not draws.duplicated(["chain","draw"]).any()
        assert np.isfinite(draws[TERMS]).all().all()
        co = pd.DataFrame(record["coefficients"]).set_index("term")
        for t in TERMS:
            np.testing.assert_allclose(draws[t].quantile([.025,.5,.975]),co.loc[t,["q025","median","q975"]].to_numpy(float),rtol=0,atol=1e-10)
        # Hold the same physical contrast for every refit. Contributions from covariates,
        # year effects and colony growth cancel for the within-colony reference comparison.
        dl = draws.temperature*climate.z_temperature + draws.salinity*climate.z_salinity
        pct = 100*np.expm1(dl)
        lo,median,hi = pct.quantile([.025,.5,.975])
        out.append(dict(fit=fit,omitted_region=record["omitted_region"],median_pct=median,
                        lower95=lo,upper95=hi,p_positive=float((dl>0).mean()),
                        temperature_median=float(co.loc["temperature","median"]),salinity_median=float(co.loc["salinity","median"])))
    pd.DataFrame(out).to_csv(args.out/"conditional_attendance.csv",index=False,lineterminator="\n")
    stats=dict(n_transitions=len(panel),observed_both=len(paired),observed_colony_years=int(obs.observed.sum()),
               aerial=int(obs.n_aerial_surveys.sum()),satellite=int(obs.n_satellite_surveys.sum()),
               selected=len(selected),sites=selected.site_id.nunique(),regions=selected.ice_reg.nunique(),
               exposure_years=sorted(selected.year.unique().tolist()),z_temperature=climate.z_temperature,
               z_salinity=climate.z_salinity,temperature_degC=scale["temperature"]*climate.z_temperature,
               salinity_source_units=scale["salinity"]*climate.z_salinity,
               full_marginals={r["term"]:{k:float(r[k]) for k in ["median","q025","q975"]}
                               for r in readback["observed_fits"]["full"]["coefficients"] if r["term"] in TERMS})
    (args.out/"support.json").write_text(json.dumps(stats,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(json.dumps(stats), out[0])

if __name__=="__main__":
    main()
