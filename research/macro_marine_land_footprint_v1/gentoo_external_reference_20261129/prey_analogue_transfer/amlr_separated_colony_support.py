#!/usr/bin/env python3
"""Prespecified historical, spatially held-out KRILLBASE analogue check.
No future climate fields read; no future search or refit. Only aggregated diagnostics exported.
"""
import csv, hashlib, io, json, re, sys, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from pyproj import Geod, Transformer

SCALE=np.array([10.,.25,.1])
MONTHS={1:0,2:1,12:2}
K=3
GEOD=Geod(ellps="WGS84")
PROJ=Transformer.from_crs("EPSG:4326","EPSG:3031",always_xy=True)
INNER_SHA="2c3f2c7838c91408fbe69ee7a79a964694def0305464e706b1370d1cd94063c6"
def require(x,msg):
    if not x: raise ValueError(msg)
def dump(path,obj):
    path.write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")
def xyz(lat,lon):
    la,lo=np.radians(lat),np.radians(lon)
    return np.column_stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)])
def col(df, names):
    v=[k for k in names if k in df.columns]
    require(len(v)==1,"Missing/ambiguous documented column "+str(names)+"; actual headers="+str(list(df.columns)))
    return v[0]
def num(df,k):
    return pd.to_numeric(df[k],errors="coerce").to_numpy(float)
def parse_dates(s):
    # Source-wide orientation of numeric non-ISO dates is determined by
    # unambiguous day>12 or month>12 strings, never by endpoint results.
    a=s.astype(str).str.strip()
    v=a.str.extract(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?: 00:00:00)?$")
    first=pd.to_numeric(v[0],errors="coerce"); second=pd.to_numeric(v[1],errors="coerce")
    numeric=v[0].notna()
    dmy=bool((first>12).any()); mdy=bool((second>12).any())
    require(not (dmy and mdy),"Conflicting source numeric date orientations")
    require(not numeric.any() or dmy or mdy,"Ambiguous numeric date orientation")
    normalized=a.copy()
    if numeric.any():
        day=first if dmy else second; month=second if dmy else first
        normalized.loc[numeric]=v.loc[numeric,2]+"-"+month.loc[numeric].astype(int).astype(str).str.zfill(2)+"-"+day.loc[numeric].astype(int).astype(str).str.zfill(2)
    out=pd.to_datetime(normalized,format="mixed",errors="coerce",dayfirst=False)
    return out,{"numeric_orientation":"DMY" if dmy else "MDY" if mdy else "year-first/named month","parsed":int(out.notna().sum()),"unparsed_examples":a[out.isna()].drop_duplicates().head(8).tolist()}

def source(archive,out):
    raw=archive.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==INNER_SHA,"KRILLBASE inner archive hash mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(z.testzip() is None,"Source ZIP CRC failed")
        files=[]
        for n in z.namelist():
            if not n.lower().endswith(".csv"): continue
            data=z.read(n)
            # Keep the source file encoding/column names explicit.
            for enc in ("utf-8-sig","cp1252"):
                try: txt=data.decode(enc);break
                except UnicodeDecodeError: continue
            else: raise ValueError("Unknown CSV encoding")
            head=next(csv.reader(io.StringIO(txt)))
            names=[x.strip().upper() for x in head]
            if "STATION" in names and "STANDARDISED_KRILL_UNDER_1M2" in names:
                files.append((n,txt,enc,names))
        require(len(files)==1,"Unique documented KRILLBASE main CSV not found")
        n,txt,enc,names=files[0]
        df=pd.read_csv(io.StringIO(txt),dtype=str,keep_default_na=True,low_memory=False)
        df.columns=[x.strip().upper() for x in df.columns]
    require(len(df)==14543 and df.STATION.is_unique,"Source row count/station key mismatch")
    lat=num(df,col(df,["LATITUDE","LATITUDE_DECIMAL_DEGREES","LAT","LATITUDE_DECIMAL"]))
    lon=num(df,col(df,["LONGITUDE","LONGITUDE_DECIMAL_DEGREES","LON","LONGITUDE_DECIMAL"]))
    dates,receipt=parse_dates(df[col(df,["DATE"])])
    acc=df[col(df,["DATE_ACCURACY"])].fillna("").str.strip().str.upper()
    record=df[col(df,["RECORD_TYPE"])].fillna("").str.strip().str.lower()
    net=df[col(df,["NET_TYPE"])].fillna("").str.strip()
    top=num(df,col(df,["TOP_SAMPLING_DEPTH_M"])); bottom=num(df,col(df,["BOTTOM_SAMPLING_DEPTH_M"]))
    density=num(df,"STANDARDISED_KRILL_UNDER_1M2")
    station=df.STATION.astype(str)
    program=station.str.extract(r"^([A-Za-z]{3})\d{4}")[0].str.upper()
    # Source documents seasons ending in Sep; retain only verified actual calendar dates.
    season=pd.to_numeric(station.str.extract(r"^[A-Za-z]{3}(\d{4})")[0],errors="coerce")
    expected=dates.dt.year+(dates.dt.month>=10).astype(int)
    exact=(acc=="D")
    info={"source_member":n,"encoding":enc,"headers":names,"rows":len(df),"date_parse":receipt,
          "exact_day_rows":int(exact.sum()),"exact_day_unparsed":int((exact&dates.isna()).sum()),
          "exact_day_season_mismatch":int((exact&dates.notna()&(season!=expected)).sum())}
    dump(out/"source_schema.json",info)
    print("PREY_SOURCE_SCHEMA "+json.dumps(info),flush=True)
    require(info["exact_day_unparsed"]==0 and info["exact_day_season_mismatch"]==0,"Exact day/calendar-season validation failed")
    mask=acc.isin(["D","M"]) & dates.notna() & (season==expected) & record.isin(["haul","stratified pooled haul"]) & dates.dt.year.between(1990,2011) & dates.dt.month.isin([1,2]) & (program=="AML") & (net!="") & np.isfinite(lat)&np.isfinite(lon)&(lat>=-90)&(lat<=-45)&(lon>=-180)&(lon<=360)&np.isfinite(top)&np.isfinite(bottom)&(top>=0)&(top<=20)&(bottom>=50)&np.isfinite(density)&(density>=0)
    q=pd.DataFrame({"source_row":np.flatnonzero(mask),"lat":lat[mask],"lon":((lon[mask]+180)%360)-180,
                    "year":dates.loc[mask].dt.year.to_numpy(int),"month":dates.loc[mask].dt.month.to_numpy(int),
                    "programme":program.loc[mask].to_numpy(),"net":net.loc[mask].to_numpy(),"date_accuracy":acc.loc[mask].to_numpy()})
    return q,info

# The source data are reused for metadata only, not climate or response fitting.
def main(archive,out):
    out.mkdir(parents=True,exist_ok=True)
    q,info=source(archive,out)
    anchors={"Cape Shirreff":(-62.46,-60.79),"Admiralty Bay":(-62.21,-58.42)}
    a,b=list(anchors.values())
    separation=float(GEOD.inv(a[1],a[0],b[1],b[0])[2]/1000)
    require(separation>100,"The 50km circles must be geographically disjoint")
    for label,(lat,lon) in anchors.items():
        q[label]=GEOD.inv(np.full(len(q),lon),np.full(len(q),lat),q.lon.to_numpy(),q.lat.to_numpy())[2]/1000
    x,y=PROJ.transform(q.lon.to_numpy(),q.lat.to_numpy())
    q["gx"]=np.floor(x/10000).astype(int);q["gy"]=np.floor(y/10000).astype(int)
    q["cell"]=list(zip(q.gx,q.gy))
    results=[]
    for net in sorted(q.net.unique()):
        for month in [1,2]:
            for rad in [25,50]:
                for precision in ["day_or_month","exact_day_only"]:
                    g=q[(q.net==net)&(q.month==month)]
                    if precision=="exact_day_only":g=g[g.date_accuracy=="D"]
                    # A source haul is admitted by actual reported coordinates, not by cell centroid.
                    bysite={}
                    for name in anchors:
                        sub=g[g[name]<=rad+1e-9]
                        yy={int(k):set(v.cell) for k,v in sub.groupby("year")}
                        bysite[name]={"sample_rows":int(len(sub)),"years":yy}
                    yrrows=[]
                    for year in range(1990,2011):
                        ss={}
                        for name,z in bysite.items():
                            t0=z["years"].get(year,set());t1=z["years"].get(year+1,set())
                            ss[name]={"n0":len(t0),"n1":len(t1),"matched_cells":len(t0&t1)}
                        yrrows.append({"year0":year,"year1":year+1,"sites":ss,"both_sites_gate":all(v["matched_cells"]>=3 for v in ss.values())})
                    n=sum(z["both_sites_gate"] for z in yrrows)
                    results.append({"net":str(net),"month":month,"radius_km":rad,"precision":precision,
                                    "n_both_site_pairs":n,"gate_pass":n>=8,
                                    "site_summary":{name:{"rows":z["sample_rows"],"years_with_any":len(z["years"]),
                                                         "max_matched_cells":max(r["sites"][name]["matched_cells"] for r in yrrows),
                                                         "n_site_pairs_ge3":sum(r["sites"][name]["matched_cells"]>=3 for r in yrrows)} for name,z in bysite.items()},
                                    "year_pairs":yrrows})
    result={"status":"METADATA_SUPPORT_ONLY","source_info":info,"eligible_aml_hauls":len(q),
            "precision_counts":{str(k):int(v) for k,v in q.date_accuracy.value_counts().items()},
            "net_counts":{str(k):int(v) for k,v in q.net.value_counts().items()},"anchor_distance_km":separation,
            "panels":results,"effect_estimates_computed":False}
    dump(out/"amlr_support.json",result)
    print("AMLR_SUPPORT "+json.dumps({**result,"panels":[{k:v for k,v in r.items() if k!="year_pairs"} for r in results]},separators=(",",":")),flush=True)
if __name__=="__main__":
    import sys
    out=Path(sys.argv[2])
    try:main(Path(sys.argv[1]),out)
    except Exception as e:
        out.mkdir(parents=True,exist_ok=True)
        d={"status":"HOLD","error":str(e)[:500],"effect_estimates_computed":False}
        dump(out/"hold.json",d);print("AMLR_HOLD "+json.dumps(d),flush=True);raise
