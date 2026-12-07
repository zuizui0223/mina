#!/usr/bin/env python3
"""Bounded original source readback; detected swarms only, no biomass inference."""
import hashlib,json,io,sys
from pathlib import Path
import numpy as np
import pandas as pd
import requests

URL="https://datadocs.bco-dmo.org/dataset/949922/file/6YNZ87mholJX8K/949922_v1_ek80krill.csv"
MD5="cd207e24b097bfd1277bbc2cb0b5c6af"
OUT=Path(sys.argv[1]);OUT.mkdir(parents=True,exist_ok=True)
def dump(n,x):
    (OUT/n).write_text(json.dumps(x,indent=2,allow_nan=False)+"\n")
def require(x,msg):
    if not x: raise ValueError(msg)
def record(tag,d):
    print(tag+" "+json.dumps(d,allow_nan=False,separators=(",",":")),flush=True)
def describe(v):
    a=np.asarray(v,float)
    if len(a)==0:return {"dates":0}
    return {"dates":len(a),"mean":float(a.mean()),"median":float(np.median(a)),
            "min":float(a.min()),"max":float(a.max()),"positive_dates":int((a>0).sum()),
            "negative_dates":int((a<0).sum()),
            "leave_date_out_range":[float(min((a.sum()-a)/(len(a)-1))),float(max((a.sum()-a)/(len(a)-1)))] if len(a)>1 else None}
def main():
    receipt={"url":URL,"expected_md5":MD5}
    try:
        with requests.get(URL,timeout=(20,80),stream=True,headers={"User-Agent":"Academic ecological source audit/1.0"}) as r:
            receipt.update(http_status=r.status_code,final_url=r.url,content_type=r.headers.get("Content-Type"))
            r.raise_for_status();buf=bytearray()
            for c in r.iter_content(65536):
                buf.extend(c)
                require(len(buf)<5_000_000,"unexpected source size")
        raw=bytes(buf)
        receipt.update(bytes=len(raw),md5=hashlib.md5(raw).hexdigest(),sha256=hashlib.sha256(raw).hexdigest())
        require(receipt["md5"]==MD5,"publisher checksum mismatch")
        receipt["status"]="VERIFIED_ORIGINAL_BYTES"
    except Exception as e:
        receipt.update(status="SOURCE_ACCESS_HOLD",error=str(e)[:500])
        dump("source_receipt.json",receipt);record("PALMER_SOURCE",receipt);return
    dump("source_receipt.json",receipt);record("PALMER_SOURCE",receipt)
    d=pd.read_csv(io.BytesIO(raw),dtype=str,encoding="utf-8-sig")
    orig=list(d.columns)
    d.columns=[x.strip().lower() for x in d.columns]
    req=["date_m","time_m","iso8601","lon_m","lat_m","depth_mean","sv_mean","nasc","height_mean","thickness_mean","length","mld","surface"]
    require(len(set(d.columns))==len(d.columns) and set(req)<=set(d.columns),"source header differs: "+str(orig))
    dup=int(d.duplicated().sum())
    # Metadata before response summaries; magnitude only used in validity check.
    dt=pd.to_datetime(d.iso8601,utc=True,errors="coerce",format="mixed")
    datestr=d.date_m.str.strip().str.replace(r"\.0$","",regex=True)
    datecol=pd.to_datetime(datestr,format="%Y%m%d",errors="coerce")
    dateok=dt.notna() & datecol.notna() & (dt.dt.strftime("%Y%m%d")==datecol.dt.strftime("%Y%m%d")) & (dt.dt.strftime("%Y-%m-%d")>="2020-01-15") & (dt.dt.strftime("%Y-%m-%d")<="2020-03-10")
    for k in ["lon_m","lat_m","depth_mean","sv_mean","nasc","height_mean","thickness_mean","length","mld","surface"]:
        d[k]=pd.to_numeric(d[k],errors="coerce")
    geo=np.isfinite(d.lon_m)&np.isfinite(d.lat_m)&d.lon_m.between(-64.27454803,-63.76962609)&d.lat_m.between(-64.9114786,-64.79620121)
    depth=np.isfinite(d.depth_mean)&(d.depth_mean>=0)
    nasc=np.isfinite(d.nasc)&(d.nasc>=0)
    keep=dateok&geo&depth&nasc
    exclusions={"date":int((~dateok).sum()),"coordinates_after_date":int((dateok&~geo).sum()),
                "depth_after_geo":int((dateok&geo&~depth).sum()),"nasc_after_depth":int((dateok&geo&depth&~nasc).sum())}
    require(sum(exclusions.values())+int(keep.sum())==len(d),"row partition failure")
    d=d.loc[keep].copy();d["date"]=dt.loc[keep].dt.strftime("%Y-%m-%d")
    eligible=[];support=[]
    for date,g in d.groupby("date",sort=True):
        h=g.depth_mean<=50
        ok=int(h.sum())>=10 and int((~h).sum())>=10 and float(g.nasc.sum())>0
        if ok: eligible.append(date)
        support.append({"date":date,"n":len(g),"upper50":int(h.sum()),"deeper":int((~h).sum()),"positive_sum":bool(g.nasc.sum()>0),"eligible":bool(ok)})
    gate={"headers":orig,"source_rows":len(keep),"valid_rows":len(d),"exact_duplicate_extra_rows":dup,
          "exclusions":exclusions,"valid_dates":int(d.date.nunique()),"eligible_dates":len(eligible),
          "primary_support_pass":len(eligible)>=5,"dates":support}
    dump("support.json",gate);record("PALMER_SUPPORT",gate)
    if len(eligible)<5:
        result={"status":"LOCAL_SUPPORT_HOLD","source_verified":True,"support":gate}
        dump("result.json",result);record("PALMER_RESULT",result);return
    a=d[d.date.isin(eligible)].copy()
    daily=[];curves=[];geometry=[];mldrows=[]
    for date,g in a.groupby("date",sort=True):
        total=float(g.nasc.sum());h=g.depth_mean<=50
        for z in [25,50,75,100]:
            u=g.depth_mean<=z
            cn=float(u.mean());ns=float(g.loc[u,"nasc"].sum()/total)
            curves.append({"date":date,"depth_m":z,"count_share":cn,"acoustic_share":ns,"difference":cn-ns})
            if z==50:daily.append(curves[-1])
        m=g[np.isfinite(g.mld)&(g.mld>0)]
        u=m.depth_mean<m.mld
        surface_valid=m.surface.isin([0,1])
        if int(u.sum())>=10 and int((~u).sum())>=10 and m.nasc.sum()>0:
            cn=float(u.mean());ns=float(m.loc[u,"nasc"].sum()/m.nasc.sum())
            mldrows.append({"date":date,"n":len(m),"count_share":cn,"acoustic_share":ns,"difference":cn-ns,
                "surface_flag_n":int(surface_valid.sum()),"surface_flag_mismatch":int((surface_valid&(m.surface!=u.astype(int))).sum())})
        for k in ["length","height_mean","thickness_mean","sv_mean"]:
            ok=np.isfinite(g[k])&((g[k]>=0) if k!="sv_mean" else True)
            x=g.loc[ok&h,k].to_numpy(float);y=g.loc[ok&~h,k].to_numpy(float)
            if min(len(x),len(y))<10:continue
            if k!="sv_mean":x=np.log1p(x);y=np.log1p(y)
            geometry.append({"date":date,"metric":k,"n_shallow":len(x),"n_deep":len(y),"difference":float(x.mean()-y.mean())})
    def share_summary(rows):
        return {**describe([v["difference"] for v in rows]),
                "count_share":float(np.mean([v["count_share"] for v in rows])),
                "acoustic_share":float(np.mean([v["acoustic_share"] for v in rows]))}
    result={"status":"LOCAL_DESCRIPTIVE_COMPLETE","source_verified":True,"support":gate,
            "primary_upper50":share_summary(daily),"primary_daily":daily,
            "depth_curves":{str(z):share_summary([v for v in curves if v["depth_m"]==z]) for z in [25,50,75,100]},
            "mixed_layer":share_summary(mldrows) if len(mldrows)>=5 else {"status":"SUPPORT_HOLD","dates":len(mldrows)},
            "mixed_layer_daily":mldrows,
            "geometry":{k:describe([v["difference"] for v in geometry if v["metric"]==k]) for k in ["length","height_mean","thickness_mean","sv_mean"]},
            "scope":"Detected swarms in one 2020 local survey season; NASC share of summed per-swarm index is not biomass, encounter availability or predator return. No historical macro or climate effect."}
    dump("result.json",result);pd.DataFrame(curves).to_csv(OUT/"depth_curves_daily.csv",index=False)
    pd.DataFrame(geometry).to_csv(OUT/"geometry_daily.csv",index=False)
    record("PALMER_RESULT",result)
try: main()
except Exception as e:
    dump("execution_hold.json",{"status":"EXECUTION_HOLD","error":str(e)})
    record("PALMER_HOLD",{"error":str(e)})
    raise
