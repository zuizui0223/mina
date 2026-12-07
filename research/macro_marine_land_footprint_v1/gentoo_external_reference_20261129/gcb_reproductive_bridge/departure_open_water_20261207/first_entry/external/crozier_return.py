"""Partition gate-to-gate trips using first and last sustained pressure excursions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from crozier_gate import WindowReader, detect, sources


def analyze(item, files, cache):
    bird, group = item
    logger = WindowReader(files[bird], cache)
    rows = []
    for g in group.itertuples():
        row = dict(bird=bird,gate_utc=g.gate_utc,return_utc=g.return_utc,
                   gate_clock_utc_offset_h=g.gate_clock_utc_offset_h,
                   outbound_minutes=g.mins_2,total_minutes=g.duration_to_return_h*60)
        if not pd.notna(g.following_out) or g.following_out-g.return_field < pd.Timedelta(minutes=12):
            rows.append({**row,"status":"unverified 12-minute post-return colony residence"})
            continue
        end = g.return_utc + pd.Timedelta(minutes=13)
        start = max(g.gate_utc, g.return_utc-pd.Timedelta(hours=12))
        t,p = logger.read(start,end)
        inward = int(g.return_utc.value//10**9)
        # Looking backward from the return makes the last submerged sample of a sustained
        # bout the endpoint. The in-colony calibration follows the inward RFID crossing.
        b = p[(t>=inward)&(t<=inward+720)]
        status, last = detect(-t[::-1],p[::-1],-inward,-inward,-t[0],2)
        if len(b) and np.median(b)>15:
            status,last = "baseline exceeds 15 dbar",None
        if last is not None:
            lag=(last+inward)/60
            mid=row["total_minutes"]-row["outbound_minutes"]-lag
            if mid < 0: raise ValueError("First and last submerged samples out of order")
            row.update(inbound_minutes=lag,first_to_last_submerged_minutes=mid)
        rows.append({**row,"status":status})
    return rows


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("cache",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--season",type=int,choices=[2016,2017,2018],required=True)
    args=parser.parse_args()
    suffix="" if args.season==2018 else f"_{str(args.season)[-2:]}{str(args.season+1)[-2:]}"
    wb,files,_=sources(args.season,args.cache)
    wb["time"]=pd.to_datetime(wb.datetime1)
    wb=wb.sort_values(["avid","time"])
    groups=wb.groupby("avid")
    wb["following_out"]=groups.time.shift(-1).where(groups.direction.shift(-1).eq("out"))
    inward=wb.loc[wb.direction.eq("in"),["avid","time","following_out"]]
    d=pd.read_csv(args.out/("crozier_pressure"+suffix+".csv"),parse_dates=["gate_utc","return_field"])
    d=d.loc[d.chick_supported & d.gate_clock_utc_offset_h.eq(13) & d.status_2.eq("detected")]
    d=d.merge(inward,left_on=["bird","return_field"],right_on=["avid","time"],how="left",validate="one_to_one")
    if d.time.isna().any(): raise ValueError("Unmatched inward crossing")
    d["return_utc"]=d.return_field-pd.to_timedelta(d.gate_clock_utc_offset_h,unit="h")
    records=[]
    with ThreadPoolExecutor(max_workers=5) as pool:
        for block in pool.map(lambda item:analyze(item,files,args.cache),d.groupby("bird")):
            records.extend(block)
    result=pd.DataFrame(records)
    result.to_csv(args.out/("crozier_return"+suffix+".csv"),index=False,float_format="%.5f")
    print(result.status.value_counts())
