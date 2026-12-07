"""Measure whole-trip pressure duration with independent 1, 2 and 5 dbar thresholds."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from fetch_dives import ENTRY,roster
from crozier_gate import WindowReader,list_public


def one_logger(item,cache,files):
    name,trips=item
    reader=WindowReader(files[name],cache)
    results=[]
    for g in trips.itertuples():
        origin=g.gate_utc
        end=g.return_utc
        t,p=reader.read(origin-pd.Timedelta(minutes=13),end)
        start=int(origin.value//10**9)
        final=int(end.value//10**9)
        base=p[(t>=start-720)&(t<=start)]
        i=(t>=start)&(t<=final)
        offsets=t[i]-start
        pressure=p[i]-np.median(base)
        elapsed=final-start
        steps=np.diff(offsets)
        row=dict(bird=g.bird,season=g.season,file_id=g.file_id,gate_utc=origin,
                 gate_return_utc=end,gate_interval_s=elapsed,raw_pressure_samples=len(offsets),
                 raw_max_gap_s=steps.max(),raw_observed_fraction=len(offsets)/(elapsed+1),
                 previous_first_depth_min=g.mins_2,baseline_dbar=np.median(base))
        if len(offsets)!=elapsed+1 or not np.all(steps==1) or offsets[0]!=0 or offsets[-1]!=elapsed:
            results.append({**row,"raw_status":"gap in full one-second pressure record"})
            continue
        row["raw_status"]="complete"
        for thresh in [1,2,5]:
            runs=np.flatnonzero(np.diff(np.r_[False,pressure>=thresh,False])).reshape(-1,2)
            # Half-open exposure integral in seconds, truncated at the final gate.
            # The earlier entry detector requires at least five elapsed seconds between observations.
            runs=runs[runs[:,1]-runs[:,0]>=6]
            if not len(runs):continue
            times=np.minimum(runs,elapsed)
            first,last=runs[0,0],min(runs[-1,1]-1,elapsed)
            seconds=np.sum(times[:,1]-times[:,0])
            row.update({f"pressure_bouts_{thresh}":len(runs),f"first_{thresh}_s":first,
                        f"last_{thresh}_s":last,f"submerged_{thresh}_s":seconds,
                        f"span_{thresh}_s":last-first,f"gate_duty_{thresh}":seconds/elapsed,
                        f"span_duty_{thresh}":seconds/(last-first+1)})
        if abs(row["first_2_s"]-g.mins_2*60)>0.01: raise ValueError("Original first pressure event changed")
        results.append(row)
    return results


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("raw_cache",type=Path)
    parser.add_argument("output",type=Path)
    a=parser.parse_args()
    a.raw_cache.mkdir(parents=True,exist_ok=True)
    files={}
    for code in ["1617","1718","1819"]:
        files.update({Path(x["key"]).name:x for x in list_public("gdr_datashare/GDR_"+code)})
    allrows=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for records in pool.map(lambda x:one_logger(x,a.raw_cache,files),roster().groupby("raw_file")):
            allrows.extend(records)
            print("Trip count",len(allrows),flush=True)
    d=pd.DataFrame(allrows)
    ret=pd.concat([pd.read_csv(p,parse_dates=["gate_utc"]) for p in ENTRY.glob("crozier_return*.csv")])
    d.merge(ret[["bird","gate_utc","status","inbound_minutes"]].rename(columns={"status":"reverse_baseline_status"}),
            on=["bird","gate_utc"],validate="one_to_one").to_csv(a.output,index=False,float_format="%.7f")
