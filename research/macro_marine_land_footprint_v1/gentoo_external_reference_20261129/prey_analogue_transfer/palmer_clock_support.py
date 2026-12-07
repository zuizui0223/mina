#!/usr/bin/env python3
"""Check actual paired observation support; no fit and no exact location exports."""
import hashlib,io,json,sys
from pathlib import Path
from urllib.parse import urlsplit,urlunsplit
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from pyproj import Geod
import requests
OUT=Path(sys.argv[1]);OUT.mkdir(parents=True,exist_ok=True)
A="https://datadocs.bco-dmo.org/dataset/949922/file/6YNZ87mholJX8K/949922_v1_ek80krill.csv"
P="http://modata.ceoe.udel.edu/public/Antarctica_2020/SWARM_Penguin_CSVs/2019-20_Palmer_penguins.csv"
APIN="18a1baaa95776638850605c5ec718acc18fd2948e7c55839b5cead2953598c36"
PPIN="31b39cb00e1ecf5b1299bf883bc3db8bf57ab0b38f7c3af5497adbe59ddfc031"
G=Geod(ellps="WGS84")
def dump(name,d): (OUT/name).write_text(json.dumps(d,indent=2,allow_nan=False)+"\n")
def log(k,d):print(k+" "+json.dumps(d,separators=(",",":"),allow_nan=False),flush=True)
def require(x,msg):
    if not x: raise ValueError(msg)
def get(url,pin,limit):
    with requests.get(url,timeout=(20,80),stream=True,headers={"User-Agent":"Academic ecological source audit/1.0"}) as r:
        r.raise_for_status();buf=bytearray()
        for ch in r.iter_content(65536):
            buf.extend(ch);require(len(buf)<limit,"source exceeds cap")
        b=bytes(buf);actual=hashlib.sha256(b).hexdigest()
        require(actual==pin,"source differs from verified prior bytes")
        u=urlsplit(r.url)
        return pd.read_csv(io.BytesIO(b),dtype=str,low_memory=False,encoding="utf-8-sig"),{"url":url,"final_url":urlunsplit((u.scheme,u.netloc,u.path,"","")),"bytes":len(b),"sha256":actual}
def xyz(lat,lon):
    la,lo=np.radians(lat),np.radians(lon)
    return np.column_stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)])
def goodnum(x):return pd.to_numeric(x,errors="coerce")
def main():
    a,ar=get(A,APIN,5_000_000);p,pr=get(P,PPIN,30_000_000)
    require(len(a)==4529 and len(p)==164214,"source roster changed")
    dump("source_pins.json",[ar,pr])
    a.columns=[s.strip().lower() for s in a.columns]
    at=pd.to_datetime(a.iso8601,utc=True,errors="coerce",format="mixed")
    aa=pd.DataFrame({"t":at,"lat":goodnum(a.lat_m),"lon":goodnum(a.lon_m)})
    ad=goodnum(a.depth_mean);an=goodnum(a.nasc)
    ok=at.notna()&np.isfinite(aa.lat)&np.isfinite(aa.lon)&aa.lat.between(-64.9114786,-64.79620121)&aa.lon.between(-64.27454803,-63.76962609)&np.isfinite(ad)&(ad>=0)&np.isfinite(an)&(an>=0)
    require(int(ok.sum())==4529,"acoustic validity roster changed")
    aa=aa.loc[ok].drop_duplicates(["t","lat","lon"]).copy()
    aa["date"]=aa.t.dt.strftime("%Y-%m-%d");aa["s"]=aa.t.astype("int64")/1e9
    C={"species":"Species (ADPE = Adelie, GEPE = Gentoo)","island":"Island (Nest Location)","tag":"Tag ID",
       "date":"Date","epoch":"Seconds since 01-01-1970","lat":"Latitude","lon":"Longitude","depth":"Dive Depth (m)"}
    require(set(C.values())<=set(p.columns),"penguin source header mismatch")
    q=pd.DataFrame({k:p[v] for k,v in C.items()})
    t=pd.to_datetime(goodnum(q.epoch),unit="s",utc=True,errors="coerce")
    parsed1=pd.to_datetime(q.date,format="mixed",dayfirst=False,errors="coerce",utc=True)
    parsed2=pd.to_datetime(q.date,format="mixed",dayfirst=True,errors="coerce",utc=True)
    ts=t.dt.strftime("%Y-%m-%d")
    hit1=parsed1.dt.strftime("%Y-%m-%d")==ts;hit2=parsed2.dt.strftime("%Y-%m-%d")==ts
    # Choose a single date representation by agreement to independent epoch metadata, not outcomes.
    dateok=hit1 if hit1.sum()>=hit2.sum() else hit2
    mode="month_first_or_ISO" if hit1.sum()>=hit2.sum() else "day_first"
    q["species"]=q.species.fillna("").str.strip().str.upper()
    q["tag"]=q.tag.fillna("").str.strip();q["island"]=q.island.fillna("").str.strip()
    q["lat"]=goodnum(q.lat);q["lon"]=goodnum(q.lon);dep=goodnum(q.depth)
    ids=q.species.isin(["ADPE","GEPE"])&(q.tag!="")
    geo=np.isfinite(q.lat)&np.isfinite(q.lon)&q.lat.between(-90,-45)&q.lon.between(-180,180)
    depok=np.isfinite(dep)&(dep>=0)
    base=t.notna()&ids&geo&depok
    audit={"raw_rows":len(q),"epoch_valid":int(t.notna().sum()),"printed_date_agreement_month_first":int(hit1.sum()),
           "printed_date_agreement_day_first":int(hit2.sum()),"selected_date_parse":mode,
           "otherwise_valid_rows":int(base.sum()),"otherwise_valid_date_disagreement":int((base&~dateok).sum()),
           "species_tag_valid":int(ids.sum()),"coordinate_valid":int(geo.sum()),"depth_nonnegative_finite":int(depok.sum()),
           "acoustic_distinct_time_coordinate_records":len(aa),"acoustic_dates":int(aa.date.nunique())}
    dump("metadata_audit.json",audit);log("PAIR_METADATA",audit)
    difference=(parsed1-t).dt.total_seconds()
    require(len(difference)==164214 and (difference==-18000).all(),"Exact metadata clock relationship not reproduced")
    require(int(base.sum())==13936,"Original valid-depth metadata roster changed")
    q0=q.loc[base,["species","tag","island","lat","lon"]].copy()
    q0["source_row"]=q0.index
    q0["s"]=t.loc[q0.index].astype("int64")/1e9
    mixed=q0.groupby("tag").species.nunique()
    mix_island=q0.groupby("tag").island.nunique()
    du=int(q0.duplicated(["species","tag","s"]).sum())
    q0=q0.sort_values(["species","tag","s"]).reset_index(drop=True)
    gaps=q0.groupby(["species","tag"]).s.diff();gp=gaps[gaps>0]
    specs=[("strict",.5,1800),("primary",1.,3600),("wide",2.,7200)]
    clocks=[("EPOCH_UTC",0),("PRINTED_UTC",-18000),("PRINTED_PALMER_LOCAL",-7200)]
    def summarize_rows(z):
        td=z.groupby(["species","tag","date"],as_index=False).size()
        td=td[td["size"]>=10]
        info={}
        for sp in ["ADPE","GEPE"]:
            b=td[td.species==sp]
            info[sp]={"eligible_tag_days":len(b),"tag_labels":int(b.tag.nunique()),"dates":int(b.date.nunique()),
                      "per_date_tag_days":{str(k):int(v) for k,v in b.groupby("date").size().items()}}
        both=set(td[td.species=="ADPE"].date)&set(td[td.species=="GEPE"].date)
        gate=all(v["tag_labels"]>=5 and v["dates"]>=5 for v in info.values()) and len(both)>=3
        return {"by_species":info,"both_species_dates":len(both),"support_gate_pass":bool(gate)}
    all_results={};primary_rows={}
    for label,offset in clocks:
        q=q0.copy()
        q["s"]=q.s+offset
        q["date"]=pd.to_datetime(q.s,unit="s",utc=True).dt.strftime("%Y-%m-%d")
        q=q[q.date.isin(aa.date)].copy().reset_index(drop=True)
        counts={k:np.zeros(len(q),dtype=int) for k,_,_ in specs}
        for date,z in q.groupby("date",sort=True):
            b=aa[aa.date==date].reset_index(drop=True)
            tree=cKDTree(xyz(b.lat,b.lon))
            near=tree.query_ball_point(xyz(z.lat,z.lon),2*np.sin(2./6330/2)+1e-10)
            for i,ns in zip(z.index,near):
                if not ns:continue
                ns=np.array(ns,int)
                dist=G.inv(np.repeat(q.at[i,"lon"],len(ns)),np.repeat(q.at[i,"lat"],len(ns)),b.lon.to_numpy()[ns],b.lat.to_numpy()[ns])[2]/1000
                sec=np.abs(q.at[i,"s"]-b.s.to_numpy()[ns])
                for key,rr,tt in specs:
                    counts[key][i]=int(((dist<=rr+1e-9)&(sec<=tt)).sum())
        panels={}
        for key,rr,tt in specs:
            z=q[counts[key]>=3].copy()
            panels[key]={"radius_km":rr,"seconds":tt,"one_or_more_rows":int((counts[key]>=1).sum()),"three_or_more_rows":len(z),**summarize_rows(z)}
            if key=="primary":primary_rows[label]=set(z.source_row)
        all_results[label]={"offset_seconds_relative_to_epoch":offset,"overlap_date_rows":len(q),"overlap_dates":int(q.date.nunique()),"panels":panels}
    intersection=set.intersection(*(primary_rows[k] for k,_ in clocks))
    common=q0[q0.source_row.isin(intersection)]
    res={"status":"CLOCK_AMBIGUITY_SUPPORT_AUDIT_COMPLETE","source":audit,
         "exact_clock_delta_seconds":-18000,"mixed_species_tag_labels":int((mixed>1).sum()),
         "multiple_island_tag_labels":int((mix_island>1).sum()),"duplicate_species_tag_timestamp_extra_rows":du,
         "positive_time_gap_seconds_median":float(gp.median()) if len(gp) else None,
         "clock_scenarios":all_results,"all_clock_primary_row_intersection":len(intersection),
         "intersection_by_species":{str(k):int(v) for k,v in common.species.value_counts().items()},
         "clock_choice":None,"effect_estimates_computed":False,
         "limits":"Hypothetical clock interpretations only. No raw timestamps, tag labels or coordinates exported. Matches need not involve the same acoustic records; no actual encounters or biological effect."}
    dump("clock_support.json",res);log("CLOCK_SUPPORT",res)
try:main()
except Exception as e:
    d={"status":"CLOCK_SUPPORT_HOLD","error":str(e)[:500],"effect_estimates_computed":False}
    dump("hold.json",d);log("CLOCK_HOLD",d);raise
