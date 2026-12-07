"""Match published F-labelled dive shapes to previously registered gate-to-gate trips."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from fetch_dives import roster


def endpoint(d,gate,raw_first):
    if d.empty:
        return {"dive_count":0,"f_count":0,"status":"no published dives in gate interval"}
    onset=d.start
    dur=(d.end-onset).dt.total_seconds()
    gap=(onset-d.end.shift()).dt.total_seconds()
    if dur.lt(0).any() or gap.dropna().lt(-1).any():
        raise ValueError("Overlapping or reversed dive intervals")
    f=d.divetype.eq("F")
    first=(onset.iloc[0]-gate).total_seconds()
    r=dict(status="observed",dive_count=len(d),f_count=int(f.sum()),
           published_first_dive_s=first,published_span_s=(d.end.iloc[-1]-onset.iloc[0]).total_seconds(),
           published_dive_seconds=dur.sum(),published_f_seconds=dur[f].sum(),
           corrected_minus_original_median_s=float(d.clockdiff.median()),
           corrected_minus_original_min_s=float(d.clockdiff.min()),corrected_minus_original_max_s=float(d.clockdiff.max()))
    if not f.any():return r
    r["first_F_from_gate_s"]=(onset[f].iloc[0]-gate).total_seconds()
    r["first_F_from_2dbar_s"]=r["first_F_from_gate_s"]-raw_first
    for bec,label in [(30,"30"),(47.6,"47_6"),(90,"90")]:
        group=gap.gt(bec).cumsum()
        within=f.groupby(group).transform("sum")
        valid=f&within.ge(2)
        r["n_feeding_bouts_"+label]=int(group[valid].nunique())
        if valid.any():
            s=(onset[valid].iloc[0]-gate).total_seconds()
            r["first_bout_from_gate_"+label+"_s"]=s
            r["first_bout_from_2dbar_"+label+"_s"]=s-raw_first
    return r


def classify(cache):
    rows=[]
    for name,trips in roster().groupby("file_id"):
        d=pd.read_csv(cache/(name+"_published_dives.csv.gz"))
        if not (d.file_id.eq(name) & d.colony.eq("CROZ") & d.bird_id.eq(trips.bird.iloc[0])).all():
            raise ValueError("Publisher's colony, instrument or bird identity disagrees: "+name)
        if d.duplicated(["file_id","did"]).any():raise ValueError("Duplicate dives in "+name)
        if d.divetype.isna().any() or not set(d.divetype).issubset({"F","O","E"}):
            raise ValueError("Unrecognised dive classification")
        for date in ("begdesc","enddive","begdesc_orig"):
            d[date]=pd.to_datetime(d[date],utc=True).dt.tz_localize(None)
        d["clockdiff"]=(d.begdesc-d.begdesc_orig).dt.total_seconds()
        for clock in ["original","published"]:
            d["start"]=d.begdesc_orig if clock=="original" else d.begdesc
            d["end"]=d.enddive-pd.to_timedelta(d.clockdiff,unit="s") if clock=="original" else d.enddive
            for g in trips.itertuples():
                z=d[d.start.ge(g.gate_utc)&d.end.le(g.return_utc)].sort_values("start")
                raw_first=round(g.mins_2*60)
                # Convert the measured first pressure rise to the publisher's time axis
                # using the closest dive's source clock correction, if requested.
                delta=0
                if clock=="published" and len(z):
                    i=(z.begdesc_orig-(g.gate_utc+pd.Timedelta(seconds=raw_first))).abs().idxmin()
                    delta=int(z.loc[i,"clockdiff"])
                e=endpoint(z,g.gate_utc,raw_first+delta)
                rows.append(dict(bird=g.bird,season=g.season,file_id=name,gate_utc=g.gate_utc,
                                 return_utc=g.return_utc,time_axis=clock,
                                 initial_2dbar_gate_s=raw_first+delta,
                                 matched_initial_clock_adjust_s=delta,
                                 gate_interval_s=(g.return_utc-g.gate_utc).total_seconds(),**e))
    return pd.DataFrame(rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("cache",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    classify(args.cache).to_csv(args.output,index=False,float_format="%.5f")
