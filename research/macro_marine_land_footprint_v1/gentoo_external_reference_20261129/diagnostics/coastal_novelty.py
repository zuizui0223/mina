"""Run with pinned V32 artifact directory and output CSV."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from thermal_gap import source, AXES

def calculate(panel):
    keys = ["model", "experiment", "period"]
    obscols = [a+"_observed" for a in AXES]
    futcols = [a+"_conditional" for a in AXES]
    groups = list(panel.groupby(keys))
    if len(groups) != 12:
        raise ValueError("Expected 12 model/scenario panels")
    baseline = groups[0][1].sort_values("tile")
    if len(baseline)!=1401 or baseline.tile.duplicated().any():
        raise ValueError("Unexpected baseline frame")
    cols = obscols + ["rock_area_m2"]
    output = []
    for key, g in groups:
        g = g.sort_values("tile")
        if not np.array_equal(g.tile, baseline.tile) or not np.allclose(g[cols],baseline[cols],rtol=0,atol=1e-10):
            raise ValueError("Inconsistent frame or baseline")
        if not np.isfinite(g[cols+futcols]).all().all():
            raise ValueError("Nonfinite input")
        w = g.rock_area_m2.to_numpy()
        if np.any(w<0) or w.sum()<=0:
            raise ValueError("Invalid area")
        for a in AXES:
            x = g[a+"_observed"].to_numpy()
            y = g[a+"_conditional"].to_numpy()
            for name, q in [("central95",[.025,.975]),("full_range",[0,1])]:
                lo,hi = np.quantile(x,q)
                for time,v in [("historical",x),("future",y)]:
                    low,high = v<lo,v>hi
                    output.append(dict(zip(keys,key)) | dict(axis=a,threshold=name,time=time,n=len(v),lower=lo,upper=hi,below_pct=100*low.mean(),above_pct=100*high.mean(),outside_pct=100*(low|high).mean(),area_below_pct=100*w[low].sum()/w.sum(),area_above_pct=100*w[high].sum()/w.sum(),area_outside_pct=100*w[low|high].sum()/w.sum(),standardized_shift=(y.mean()-x.mean())/x.std(ddof=0)))
    return pd.DataFrame(output)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("artifacts",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    calculate(source(a.artifacts,"future","primary_tile_scenarios.csv")).to_csv(a.output,index=False)
