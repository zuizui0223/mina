"""Independently compare reconstruction at a recorded Pointe survey anchor to the archived outputs."""
import argparse
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

import build_climate

def main(repo,scratch,out):
    p12=scratch/"stage12.zip"
    if not p12.exists():
        p12.write_bytes(subprocess.check_output(["gh","api",f"repos/{build_climate.REPO}/actions/artifacts/15984032231/zip"]))
    assert build_climate.sha(p12.read_bytes())=="a263d4b22420cb8d3833ae33ec0adc2173ea3e04a9cf09ebb6643a58f97001bb"
    with zipfile.ZipFile(p12) as z:
        src=json.loads(z.read("receipt.json"))
        original_means=pd.read_csv(z.open("site_december_means_anomalies.csv"))
    with zipfile.ZipFile(scratch/"stage13.zip") as z:
        original_index=pd.read_csv(z.open("historical_compound_by_site_year_scale.csv"))
    tag="P70"
    with tempfile.TemporaryDirectory() as work:
        # This short invocation changes only the control process's origin.
        build_climate.SITES={tag:tuple(src["anchors"][tag])}
        build_climate.run(repo,scratch,Path(work))
        new=pd.read_csv(Path(work)/"physical_seasons.csv")
    keys=["year","multiplier"]
    idx=original_index[original_index.site==tag].sort_values(keys).reset_index(drop=True)
    v=new.sort_values(keys).reset_index(drop=True)
    assert len(v)==len(idx)==72
    cols=["n_local","n_wide","local_availability","wide_availability","compound_unmatched","unique_warming_freshening"]
    np.testing.assert_array_equal(idx[keys],v[keys])
    np.testing.assert_allclose(idx[cols],v[cols],rtol=0,atol=1e-10)
    obs=original_means[original_means.site==tag].sort_values("year")
    mapped=v[v.multiplier==1]
    np.testing.assert_array_equal(obs.year,mapped.year)
    np.testing.assert_allclose(obs[["sic","sst","sss"]],mapped[["local_sic","local_temperature","local_salinity"]],rtol=0,atol=1e-10)
    receipt={"control_anchor":tag,"years":len(obs),"year_scales":len(idx),"checked_grid_and_diagnostics":cols,
             "checked_local_fields":["sic","sst","sss"],"maximum_absolute_difference":float(max(
                 np.max(np.abs(idx[cols].to_numpy()-v[cols].to_numpy())),
                 np.max(np.abs(obs[["sic","sst","sss"]].to_numpy()-mapped[["local_sic","local_temperature","local_salinity"]].to_numpy()))))}
    (out/"control_replay.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print(receipt)
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("repo","scratch","out"): parser.add_argument(name,type=Path)
    a=parser.parse_args();main(a.repo,a.scratch,a.out)
