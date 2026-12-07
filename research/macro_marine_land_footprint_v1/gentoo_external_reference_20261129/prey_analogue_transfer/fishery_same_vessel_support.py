#!/usr/bin/env python3
"""Pinned observation-support join; no biological magnitudes or precise tracks exported."""
import hashlib,io,json,re,sys
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
import pandas as pd
from pyproj import Geod,Transformer
import requests
src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
G=Geod(ellps="WGS84")
T=Transformer.from_crs("EPSG:4326","EPSG:3031",always_xy=True)
URL="https://raw.githubusercontent.com/dbahlburg/krillBehaviour/a3b104d6a9eafdf32b9bb55f85cfa5dc73f7b246/data/behaviourData.csv"
PIN="ca2d480ca790ba4017ab65d39a52ec1b120a6bba18656f1fb3f3bb41f3427533"
def dump(name,obj):
    (out/name).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")
def log(name,obj):
    print(name+" "+json.dumps(obj,separators=(",",":"),allow_nan=False),flush=True)
def norm(x):
    return re.sub(r"^fv","",re.sub(r"[^a-z0-9]","",str(x).lower()))
def numeric(d,cols):
    for k in cols:d[k]=pd.to_numeric(d[k],errors="coerce")
def dtsec(s):
    return s.astype("int64").to_numpy()/1e9
def union_seconds(intervals):
    t=0.;a=b=None
    for l,r in sorted(intervals):
        if a is None:a,b=l,r
        elif l<=b:b=max(b,r)
        else:t+=b-a;a,b=l,r
    return t+(b-a if a is not None else 0.)
def date(s):
    return pd.to_datetime(s,unit="s",utc=True).strftime("%Y-%m-%d")
def main():
    meta=json.loads((out/"source_labels_and_clocks.json").read_text())
    e=pd.read_csv(src/"effort_local.csv",low_memory=False);p=pd.read_csv(src/"predator_local.csv",low_memory=False)
    labels=[k for k in e.vessel.dropna().unique() if norm(k) in ("antarcticendurance","endurance")]
    if len(labels)!=1:
        raise ValueError("No unique source-confirmed Endurance label: "+str(list(e.vessel.value_counts().index)))
    label=labels[0]
    e=e[e.vessel==label].copy()
    p=p[p.vessel==label].copy()
    cols=["latitude","longitude","timeStart","timeStop","fileDurationMins"]
    numeric(e,cols);numeric(p,cols+["xmin","xmax","xRangeSeconds"])
    t0=pd.Timestamp("2020-12-01 03:00:00Z").timestamp();t1=pd.Timestamp("2021-08-01 03:00:00Z").timestamp()
    e=e[(e.timeStart<t1)&(e.timeStop>t0)].copy()
    p=p[(p.timeStart<t1)&(p.timeStop>t0)].copy()
    initial={"vessel":str(label),"effort_period_rows":len(e),"predator_period_rows":len(p)}
    e=e.drop_duplicates().copy();duplicate_count=initial["effort_period_rows"]-len(e)
    # File identity must be exact in the original documented effort roster.
    conflicts=e.fileName.duplicated(keep=False)|e.fileName.isna()
    conflict_rows=int(conflicts.sum());ec=e[~conflicts].copy()
    dur=(ec.timeStop-ec.timeStart)
    finite=np.isfinite(ec[cols]).all(axis=1)
    dvalid=finite & (dur>0)&(ec.fileDurationMins>0)&(np.abs(dur-60*ec.fileDurationMins)<=1.0)
    geo=ec.latitude.between(-90,-45)&ec.longitude.between(-180,180)
    within=(ec.timeStart>=t0)&(ec.timeStop<=t1)
    valid=dvalid&geo&within
    e=ec[valid].copy().sort_values(["timeStart","timeStop","fileName"]).reset_index(drop=True)
    if len(e)==0:raise ValueError("No eligible effort after metadata validity")
    e["effort_idx"]=np.arange(len(e))
    ee=e.set_index("fileName")
    j=p.merge(e[["fileName","effort_idx","timeStart","timeStop","latitude","longitude","fileDurationMins"]],on="fileName",how="left",validate="many_to_one",suffixes=("_pred","_eff"))
    keyok=j.effort_idx.notna()
    clockok=keyok&(np.abs(j.timeStart_pred-j.timeStart_eff)<=1)&(np.abs(j.timeStop_pred-j.timeStop_eff)<=1)
    latlonok=clockok&(np.abs(j.latitude_pred-j.latitude_eff)<=1e-6)&(np.abs(j.longitude_pred-j.longitude_eff)<=1e-6)
    intervalok=latlonok&np.isfinite(j.xmin)&np.isfinite(j.xmax)&(j.xmax>j.xmin)&(j.xmin>=j.timeStart_eff-1)&(j.xmax<=j.timeStop_eff+1)&(np.abs(j.xRangeSeconds-(j.xmax-j.xmin))<=1)
    same_date=np.floor(e.timeStart/86400)==np.floor(np.nextafter(e.timeStop.to_numpy(),-np.inf)/86400)
    x,y=T.transform(e.longitude.to_numpy(),e.latitude.to_numpy())
    e["day"]=pd.to_datetime(e.timeStart,unit="s",utc=True).dt.strftime("%Y-%m-%d")
    e["cellx"]=np.floor(x/25000).astype(int);e["celly"]=np.floor(y/25000).astype(int)
    e["blockx"]=np.floor(x/250000).astype(int);e["blocky"]=np.floor(y/250000).astype(int)
    e["same_day"]=same_date
    # Read pinned COM metadata, not use COM values in any relationship.
    with requests.get(URL,timeout=(20,80),stream=True,headers={"User-Agent":"Academic ecological source audit/1.0"}) as r:
        r.raise_for_status();raw=bytearray()
        for chunk in r.iter_content(1048576):
            raw.extend(chunk)
            if len(raw)>24_000_000:raise ValueError("Source size changed")
    if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError("Pinned COM source mismatch")
    b=pd.read_csv(io.BytesIO(raw),low_memory=False)
    local=pd.to_datetime(b.localTime,format="%Y-%m-%d %H:%M:%S",errors="coerce")
    utc=local.dt.tz_localize("Etc/GMT+3").dt.tz_convert("UTC")
    bd=pd.to_datetime(b.date,errors="coerce")
    numeric(b,["lat","long","COM"])
    ok=local.notna()&(bd.dt.normalize()==local.dt.normalize())&b.lat.between(-90,-45)&b.long.between(-180,180)&np.isfinite(b.COM)
    b=b.loc[ok,["lat","long","COM"]].copy()
    b["s"]=dtsec(utc.loc[ok]);b["source_row"]=b.index
    n_com=len(b)
    cc=b.groupby(["s","lat","long"]).COM.nunique()
    conflicting=int((cc>1).sum())
    # Conflicting magnitudes are not resolved; retain one time/position for support only.
    b=b.drop_duplicates(["s","lat","long"]).sort_values("s").reset_index(drop=True)
    # Searchsorted plus sweep through active half-open intervals.
    st=e.timeStart.to_numpy(float);en=e.timeStop.to_numpy(float)
    elat=e.latitude.to_numpy();elon=e.longitude.to_numpy()
    active=set();ptr=0
    temporal=Counter();spatial={1:Counter(),2:Counter()};matches={1:[],2:[]}
    for q in b.itertuples(index=False):
        while ptr<len(st) and st[ptr]<=q.s:
            active.add(ptr);ptr+=1
        active={i for i in active if en[i]>q.s}
        n=len(active);temporal["any"]+=int(n>0);temporal["multiple"]+=int(n>1)
        if not n:continue
        cand=np.array(sorted(active),dtype=int)
        ds=G.inv(np.full(len(cand),q.long),np.full(len(cand),q.lat),elon[cand],elat[cand])[2]/1000
        for radius in (1,2):
            z=cand[ds<=radius+1e-9]
            spatial[radius]["any"]+=int(len(z)>0);spatial[radius]["multiple"]+=int(len(z)>1)
            if len(z)==1:
                i=int(z[0]);spatial[radius]["unique"]+=1
                matches[radius].append((i,float(q.s)))
    # Identify effort files with unique matched points, and broad candidate day/cells.
    def panel(radius):
        m=pd.DataFrame(matches[radius],columns=["effort_idx","s"])
        if m.empty:return {"unique_matches":0,"eligible_day_cells":0,"days":0,"blocks250":0,"informative_months":0,"gate_pass":False}
        files=e[e.effort_idx.isin(m.effort_idx)&e.same_day].copy()
        m=m.merge(files[["effort_idx","day","cellx","celly"]],on="effort_idx",how="inner",validate="many_to_one")
        day_cells=[]
        # Restrict exposure to files that have uniquely matched COM observations.
        # All exposure is the union of those original file intervals, not implied sampling between files.
        for k,g in files.groupby(["day","cellx","celly"]):
            d,cx,cy=k
            t=m[(m.day==d)&(m.cellx==cx)&(m.celly==cy)]
            nstamp=t.s.nunique();nhour=int((t.s//3600).nunique())
            exposure=union_seconds(zip(g.timeStart,g.timeStop))/60
            if exposure>=60 and nstamp>=12 and nhour>=3:
                day_cells.append({"day":d,"month":d[:7],"cellx":int(cx),"celly":int(cy),"blockx":int(cx//10),"blocky":int(cy//10),"exposure_min":float(exposure),"n_timestamp":int(nstamp),"hours":nhour,"files":len(g)})
        f=pd.DataFrame(day_cells)
        if f.empty:return {"unique_matches":len(matches[radius]),"matched_effort_files":int(len(files)),"eligible_day_cells":0,"days":0,"blocks250":0,"informative_months":0,"gate_pass":False}
        bymonth=f.groupby("month").day.nunique().to_dict()
        nd=f.day.nunique();nb=len(f[["blockx","blocky"]].drop_duplicates());nm=sum(v>=5 for v in bymonth.values())
        return {"unique_matches":len(matches[radius]),"matched_effort_files":len(files),"eligible_day_cells":len(f),"days":int(nd),"blocks250":int(nb),
                "month_distinct_dates":{str(k):int(v) for k,v in bymonth.items()},"informative_months":int(nm),
                "eligible_exposure_hours":float(f.exposure_min.sum()/60),"gate_pass":bool(nd>=30 and nb>=5 and nm>=3)}
    # Interval overlaps are counted across the valid effort roster, independent of outcomes.
    overlap_files=int(np.sum(st[1:]<np.maximum.accumulate(en)[:-1])) if len(st)>1 else 0
    result={"status":"SUPPORT_ONLY","source":initial,"duplicate_effort_rows_removed":duplicate_count,"conflicting_file_key_rows":conflict_rows,
            "unique_effort_rows_before_validity":len(ec),"effort_duration_valid":int(dvalid.sum()),"effort_geo_valid":int(geo.sum()),
            "valid_effort_files":len(e),"valid_effort_files_overlapping_previous_interval":overlap_files,
            "predator_exact_key_matches":int(keyok.sum()),"predator_clock_agreements":int(clockok.sum()),"predator_position_agreements":int(latlonok.sum()),"predator_interval_valid":int(intervalok.sum()),
            "predator_type_counts":{str(k):int(v) for k,v in p.type.value_counts().items()},
            "finite_com_metadata_rows":n_com,"distinct_com_time_position_rows":len(b),"conflicting_com_time_position_groups":conflicting,
            "temporal_support":dict(temporal),"spatial_support":{str(k):dict(v) for k,v in spatial.items()},
            "primary_2km":panel(2),"sensitivity_1km":panel(1),"effect_estimates_computed":False,
            "limits":"Unique metadata overlaps in the same fishing vessel, not independent samples, prey quantities, individual predators, or a biological effect."}
    dump("same_vessel_support.json",result);log("SAME_VESSEL_SUPPORT",result)
try:main()
except Exception as ex:
    res={"status":"SUPPORT_HOLD","error":str(ex)[:600],"effect_estimates_computed":False}
    dump("same_vessel_hold.json",res);log("SAME_VESSEL_HOLD",res);raise
