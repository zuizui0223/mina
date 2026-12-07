#!/usr/bin/env python3
"""Matched Palmer grid-station prey reallocation. No climate association or new fit."""
import hashlib,io,json,sys,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from pyproj import Geod

OUT=Path(sys.argv[2]);OUT.mkdir(parents=True,exist_ok=True)
G=Geod(ellps="WGS84")
PIN="81a56a9b2a13558e57c68b00e698b2f9bba44031283ba29bb705feeaa0f2e68a"
SPEC={"historical":("ZooplanktonDensityHistorical.csv","fd048d9d4394f9401dd296bf17b8653eeb1632d066ef952cba5ad2645a3facbe",955,1993,2008),
"current":("ZooplanktonDensityCurrent.csv","f7a0884ff127288c93f1f20c44dc8068f29f553eda53dd970431d4eff1601db5",402,2009,2019)}
def dump(n,x):(OUT/n).write_text(json.dumps(x,indent=2,allow_nan=False)+"\n")
def log(k,x):print(k+" "+json.dumps(x,separators=(",",":"),allow_nan=False),flush=True)
def require(c,m):
    if not c:raise ValueError(m)
def num(d,k):return pd.to_numeric(d[k],errors="coerce")
def categories(s):return {str(k):int(v) for k,v in s.fillna("<missing>").astype(str).value_counts().items()}
def source(path):
    raw=path.read_bytes();require(hashlib.sha256(raw).hexdigest()==PIN,"Artifact hash mismatch")
    parsed={};meta={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(z.testzip() is None,"Archive CRC failed")
        for era,(fn,pin,n,lo,hi) in SPEC.items():
            members=[x for x in z.namelist() if Path(x).name==fn]
            require(len(members)==1,"Missing unique "+fn)
            b=z.read(members[0]);require(hashlib.sha256(b).hexdigest()==pin,"CSV hash mismatch "+fn)
            d=pd.read_csv(io.BytesIO(b),dtype=str,keep_default_na=True,low_memory=False)
            require(len(d)==n+1,"Unexpected ERDDAP row count (including units) "+str(len(d)))
            req=["time","latitude","longitude","grid_line","grid_station","cruise_name","depth_max","volume_filtered","net_id","tow_type","esuperba_density","esuperba_biomass"]
            require(set(req)<=set(d.columns),"Missing documented columns: "+str(sorted(set(req)-set(d.columns))))
            units=d.iloc[0].fillna("").to_dict()
            require("1000" in units["esuperba_density"] and "1000" in units["esuperba_biomass"] and "ml" in units["esuperba_biomass"].lower(),"Unexpected ERDDAP density/biovolume units")
            d=d.iloc[1:].copy().reset_index(drop=True)
            t=pd.to_datetime(d.time,utc=True,format="mixed",errors="coerce")
            d["year"]=t.dt.year;d["month"]=t.dt.month
            for k in ["latitude","longitude","grid_line","grid_station","depth_max","volume_filtered","net_id","esuperba_density","esuperba_biomass"]:
                d[k]=num(d,k)
            d["cruise_name"]=d.cruise_name.fillna("").str.strip()
            d["tow_type"]=d.tow_type.fillna("").str.strip()
            masks=[("calendar",t.notna() & d.year.between(lo,hi)&(d.month==1)),
                   ("grid",np.isfinite(d.grid_line)&np.isfinite(d.grid_station)&(d.grid_line==np.floor(d.grid_line))&(d.grid_station==np.floor(d.grid_station))&(d.grid_line!=-32767)&(d.grid_station!=-32767)&(d.cruise_name!="")),
                   ("geo",d.latitude.between(-90,-45)&d.longitude.between(-180,180)),
                   ("gear",d.net_id==2),
                   ("volume",np.isfinite(d.volume_filtered)&(d.volume_filtered>0)),
                   ("depth",d.depth_max.between(80,140))]
            ok=np.ones(len(d),bool);exclusions={}
            for nm,m in masks:
                exclusions[nm]=int((ok&~m.to_numpy(bool)).sum());ok &= m.to_numpy(bool)
            # Audit method categories before using the response magnitudes.
            types=categories(d.loc[ok,"tow_type"])
            rec={"file":fn,"rows":len(d),"sha256":pin,"units":{k:units[k] for k in req},"metadata_exclusions":exclusions,
                 "raw_net_id":categories(d.net_id),"raw_tow_type":categories(d.tow_type),"pre_response_tow_type":types,"pre_response_rows":int(ok.sum()),
                 "analysis_procedure":categories(d.analysis_procedure) if "analysis_procedure" in d else None,
                 "raw_exact_duplicate_extra_rows":int(d.duplicated().sum())}
            # Official dataset describes double-oblique 2 m net. Uniform nonmissing
            # tow type is allowed only within its source era, as documented.
            # Do not infer that multiple unexplained codes are equivalent.
            rec["nonstandard_tow_excluded"]=int((ok&(d.tow_type!="Standard").to_numpy(bool)).sum())
            ok &= (d.tow_type=="Standard").to_numpy(bool)
            rec["partial_or_unknown_analysis_excluded"]=0
            if "analysis_procedure" in d:
                full=(d.analysis_procedure.fillna("").str.strip()=="Full").to_numpy(bool)
                rec["partial_or_unknown_analysis_excluded"]=int((ok&~full).sum())
                ok &= full
            rec["method_gate"]=bool(ok.any())
            rec["standard_tow_pre_response_rows"]=int(ok.sum())
            meta[era]=rec
            log("PREY_ERA_METADATA",{"era":era,**rec})
            if not rec["method_gate"]:continue
            both=np.isfinite(d.esuperba_density)&(d.esuperba_density>=0)&np.isfinite(d.esuperba_biomass)&(d.esuperba_biomass>=0)
            rec["nonquantified_or_invalid_after_metadata"]=int((ok&~both).sum())
            ok &= both.to_numpy(bool)
            x=d[ok].copy()
            require(np.isfinite(x.esuperba_density).all() and np.isfinite(x.esuperba_biomass).all(),"nonfinite outcome")
            # Exclude only ambiguous station-years with multiple cruise labels.
            grp=["year","grid_line","grid_station"]
            ncr=x.groupby(grp).cruise_name.transform("nunique")
            rec["multi_cruise_rows_excluded"]=int((ncr>1).sum())
            x=x[ncr==1].copy()
            rec["valid_quantified_tows"]=len(x)
            rec["explicit_zero_density_tows"]=int((x.esuperba_density==0).sum())
            rec["explicit_zero_biovolume_tows"]=int((x.esuperba_biomass==0).sum())
            rec["years_with_valid_tows"]=sorted(map(int,x.year.unique()))
            parsed[era]=x
    dump("source_audit.json",meta)
    return parsed,meta

def roster(x,dep,lag):
    a=x[x.depth_max.between(*dep)].copy()
    p=a.groupby(["year","grid_line","grid_station"],as_index=False).agg(
        latitude=("latitude","median"),longitude=("longitude","median"),density=("esuperba_density","mean"),
        biovolume=("esuperba_biomass","mean"),tows=("year","size"))
    years=sorted(map(int,p.year.unique()));pairs=[];audit=[]
    for y in years:
        if y+lag not in years:continue
        v=p[p.year==y].merge(p[p.year==y+lag],on=["grid_line","grid_station"],suffixes=("_0","_1"),validate="one_to_one")
        ds=G.inv(v.longitude_0.to_numpy(float),v.latitude_0.to_numpy(float),v.longitude_1.to_numpy(float),v.latitude_1.to_numpy(float))[2]/1000
        n0=len(v);v=v[np.isfinite(ds)&(ds<=15+1e-9)].copy()
        eligible=len(v)>=12 and v.grid_line.nunique()>=3
        row={"year0":y,"year1":y+lag,"stations_before_geographic_gate":n0,"stations":len(v),"lines":int(v.grid_line.nunique()),"geometry_gate":bool(eligible)}
        if eligible:
            # Only check denominator validity at this stage; no effect selection.
            row["both_endpoints_positive_totals"]=bool(all(v[k].sum()>0 for k in ["density_0","density_1","biovolume_0","biovolume_1"]))
            pairs.append((row,v))
        audit.append(row)
    return {"valid_station_years":len(p),"valid_tows":len(a),"n_geographically_eligible":len(pairs),
            "n_positive_totals":sum(r["both_endpoints_positive_totals"] for r,_ in pairs),"transitions":audit},pairs

def stat(v,metric):
    x=v[metric+"_0"].to_numpy(float);y=v[metric+"_1"].to_numpy(float)
    X=float(x.sum());Y=float(y.sum());k=len(x);delta=y-x
    gains=float(np.maximum(delta,0).sum());losses=float(np.maximum(-delta,0).sum())
    require(abs((Y-X)-(gains-losses))<=1e-8*max(1,X+Y),"Gain/loss identity")
    z={"mean0":X/k,"mean1":Y/k,"total_index_ratio":Y/X if X>0 else None,
       "mixed":bool(gains>0 and losses>0),"stations_increased":int((delta>0).sum()),
       "stations_decreased":int((delta<0).sum()),"stations_unchanged":int((delta==0).sum()),"G":gains,"L":losses}
    if X+Y>0:
        C=2*min(gains,losses)/(X+Y);D=abs(Y-X)/(X+Y);BC=(gains+losses)/(X+Y)
        require(abs(BC-C-D)<1e-10,"Bray-Curtis partition identity")
        z.update(C=C,D=D,BC=BC)
    if X>0 and Y>0:
        a=x/X;b=y/Y;h0=float(a@a);h1=float(b@b)
        z.update(H0=h0,H1=h1,deltaH=h1-h0,effective_fraction0=1/(k*h0),effective_fraction1=1/(k*h1),
                 delta_effective_fraction=1/(k*h1)-1/(k*h0),TV=float(np.abs(a-b).sum()/2),
                 change_class="increase" if Y/X>1.1 else "decline" if Y/X<1/1.1 else "near_stable")
    else:z["change_class"]="zero_total_composition_undefined"
    return z
def summaries(rows):
    g={}
    for metric in ["biovolume","density"]:
        gg=[r for r in rows if r["metric"]==metric and r.get("change_class")!="zero_total_composition_undefined"]
        ans={}
        for key in ["all","decline","near_stable","increase"]:
            rr=gg if key=="all" else [r for r in gg if r["change_class"]==key]
            if not rr:ans[key]={"n":0};continue
            ans[key]={"n":len(rr),"mixed":sum(r["mixed"] for r in rr),"concentrated":sum(r["deltaH"]>0 for r in rr),
                      "median_C":float(np.median([r["C"] for r in rr])),"mean_C":float(np.mean([r["C"] for r in rr])),
                      "mean_delta_effective_fraction":float(np.mean([r["delta_effective_fraction"] for r in rr])),
                      "median_TV":float(np.median([r["TV"] for r in rr])),
                      "median_stations":float(np.median([r["stations"] for r in rr]))}
        g[metric]=ans
    return g
def main():
    data,meta=source(Path(sys.argv[1]))
    if len(data)!=2:
        res={"status":"METHOD_SUPPORT_HOLD","source":meta,"effects_computed":False}
        dump("result.json",res);log("PREY_REALLOCATION_RESULT",res);return
    designs={"primary":((80,140),1),"strict_depth":((100,130),1),"five_year":((80,140),5)}
    support={};pairs={}
    for name,(dep,lag) in designs.items():
        support[name]={};pairs[name]={}
        for era,x in data.items():
            support[name][era],pairs[name][era]=roster(x,dep,lag)
    dump("support.json",support)
    log("PREY_REALLOCATION_SUPPORT",support)
    if any(support["primary"][era]["n_positive_totals"]<8 for era in data):
        res={"status":"MATCHED_ROSTER_SUPPORT_HOLD","source":meta,"support":support,"effects_computed":False}
        dump("result.json",res);log("PREY_REALLOCATION_RESULT",{"status":res["status"],"effects_computed":False});return
    results={};allrows=[]
    for name in designs:
        results[name]={}
        for era,ps in pairs[name].items():
            rows=[]
            for rr,v in ps:
                for metric in ["biovolume","density"]:
                    rows.append({"design":name,"era":era,"metric":metric,"year0":rr["year0"],"year1":rr["year1"],"stations":rr["stations"],"lines":rr["lines"],**stat(v,metric)})
            allrows+=rows
            results[name][era]=summaries(rows)
    # Equal-era summaries, only when both primary eras contain the same class.
    eq={}
    for metric in ["biovolume","density"]:
        eq[metric]={}
        for cat in ["all","decline","near_stable","increase"]:
            vals=[results["primary"][era][metric][cat] for era in data]
            if any(v["n"]==0 for v in vals):continue
            eq[metric][cat]={"n_transitions":sum(v["n"] for v in vals),"mixed_fraction":float(np.mean([v["mixed"]/v["n"] for v in vals])),
                             "concentrated_fraction":float(np.mean([v["concentrated"]/v["n"] for v in vals])),
                             "mean_C":float(np.mean([v["mean_C"] for v in vals])),
                             "mean_delta_effective_fraction":float(np.mean([v["mean_delta_effective_fraction"] for v in vals]))}
    res={"status":"DESCRIPTIVE_REALLOCATION_COMPLETE","source":meta,"support":support,"summary":results,
         "primary_equal_era":eq,"effects_computed":True,"model_fits":0,
         "limits":"Matched station point-sampling indices; no inferred true ocean biomass, population movement, independent replication, swarm geometry or causal climate effects."}
    pd.DataFrame(allrows).to_csv(OUT/"transitions.csv",index=False)
    dump("result.json",res);log("PREY_REALLOCATION_RESULT",{"status":res["status"],"summary":results,"primary_equal_era":eq,"model_fits":0})
try:main()
except Exception as e:
    r={"status":"EXECUTION_HOLD","error":str(e)[:600],"effects_computed":False}
    dump("hold.json",r);log("PREY_REALLOCATION_HOLD",r);raise
