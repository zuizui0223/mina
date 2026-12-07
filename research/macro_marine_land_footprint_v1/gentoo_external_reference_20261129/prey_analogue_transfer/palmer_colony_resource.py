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


from itertools import combinations
from collections import Counter

def direction(a,b):
    if a<=0 or b<=0:return "zero_total"
    ratio=b/a
    return "increase" if ratio>1.1 else "decline" if ratio<1/1.1 else "near_stable"

def census_metadata(path,year_pairs):
    raw=Path(path).read_bytes()
    require(hashlib.sha256(raw).hexdigest()=="a46af6bc841bf8fa9d0369552e6bc821705d8e45612a72f1188a61e05b7fac36","Census archive hash mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(z.testzip() is None,"Census archive CRC failed")
        files=[i.filename for i in z.infolist() if not i.is_dir()]
        matches=[]
        for i in z.infolist():
            if not i.is_dir() and i.file_size<5_000_000:
                b=z.read(i)
                if hashlib.sha256(b).hexdigest()=="b4ef04e2275ea779fc8fe54fa13528dc2052d37dd88a60c811d54c7601f67b16":
                    matches.append((i.filename,b))
        if len(matches)!=1:
            return {"status":"ORIGINAL_DATED_CENSUS_NOT_IN_ARCHIVE","members":files,"fitted":False}
        n,b=matches[0];d=pd.read_csv(io.BytesIO(b),dtype=str)
    req={"study_name","time","island_name","colony_code","num_breeding_pairs"}
    require(req<=set(d),"Original census schema mismatch")
    d=d[d.island_name.isin(["CHR","COR","HUM","LIT","TOR"])].copy()
    t=pd.to_datetime(d.time,utc=True,errors="coerce",format="mixed")
    v=pd.to_numeric(d.num_breeding_pairs,errors="coerce")
    ok=t.notna()&np.isfinite(v)&(v>=0)
    d=d[ok].copy()
    d["year"]=t[ok].dt.year;d["month"]=t[ok].dt.month
    d["date"]=t[ok].dt.strftime("%Y-%m-%d")
    years=sorted(int(y) for y,g in d.groupby("year") if g.island_name.nunique()==5)
    have=set(years)
    # Date validation: January prey exposure y is followed by actual late-calendar
    # census in y, not assumed equivalent to a labelled breeding season.
    late_years=sorted(int(y) for y,g in d.groupby("year") if g.island_name.nunique()==5 and g.month.isin([10,11,12]).all())
    late=set(late_years)
    return {"status":"DATED_CENSUS_METADATA_ONLY","source_member":n,"valid_rows":len(d),
            "calendar_years_complete_five_islands":years,"late_calendar_years_complete_five_islands":late_years,
            "month_counts":{str(k):int(v) for k,v in d.month.value_counts().sort_index().items()},
            "study_year_count":int(d[["study_name","year"]].drop_duplicates().shape[0]),
            "late_census_year_pairs_after_january_prey_pairs":sum(y0 in late and y1 in late for y0,y1 in year_pairs),
            "limits":"Dates only; no counts or effect fitted."}

def main():
    anchors=pd.read_csv(sys.argv[3],dtype={"site_id":str}).sort_values("site_id").reset_index(drop=True)
    ids=["CHIS","CORM","HUMB","LITC","TORG"]
    require(anchors.site_id.tolist()==ids,"Five source anchor IDs not exact")
    require(anchors.site_id.is_unique and anchors.latitude.between(-65,-64).all() and anchors.longitude.between(-65,-63).all(),"Unexpected anchor coordinates")
    d,meta=source(Path(sys.argv[1]))
    require(set(d)==set(SPEC),"Both source era method gates must pass")
    pairs=[];support={}
    for era,x in d.items():
        s,ps=roster(x,(80,140),1)
        support[era]={k:v for k,v in s.items() if k!="transitions"}
        require(s["valid_tows"]=={"historical":730,"current":342}[era],"Prior admitted tow count mismatch")
        require(s["valid_station_years"]=={"historical":727,"current":309}[era],"Prior station-year count mismatch")
        require(s["n_geographically_eligible"]=={"historical":13,"current":9}[era] and s["n_positive_totals"]==s["n_geographically_eligible"],"Prior matched year roster mismatch")
        for rr,v in ps:pairs.append((era,rr,v))
    radii=(25,50,100)
    plan={r:[] for r in radii}
    island_rows={r:[] for r in radii}
    for era,rr,v in pairs:
        da=[]
        for ep in (0,1):
            dm=[]
            for a in anchors.itertuples(index=False):
                ds=G.inv(np.full(len(v),float(a.longitude)),np.full(len(v),float(a.latitude)),
                         v["longitude_"+str(ep)].to_numpy(float),v["latitude_"+str(ep)].to_numpy(float))[2]/1000
                dm.append(ds)
            da.append(np.column_stack(dm))
        for r in radii:
            inside=(da[0]<=r+1e-9)&(da[1]<=r+1e-9)
            outside=(da[0]>r+1e-9)&(da[1]>r+1e-9)
            local=inside.any(axis=1)
            other=outside.all(axis=1)
            require(not (local&other).any(),"Overlapping categories")
            row={"era":era,"year0":rr["year0"],"year1":rr["year1"],"stations":len(v),
                 "local_stations":int(local.sum()),"outside_stations":int(other.sum()),
                 "boundary_ambiguous":int((~(local|other)).sum()),
                 "eligible":bool(local.sum()>=3 and other.sum()>=3),
                 "nearest_station_km_both_years":float(np.maximum(da[0],da[1]).min())}
            plan[r].append((row,v,local,other))
            for i,j in combinations(range(len(ids)),2):
                u=inside[:,i];w=inside[:,j]
                union=int((u|w).sum())
                x=int((u&outside[:,j]).sum());y=int((w&outside[:,i]).sum())
                island_rows[r].append({"era":era,"year0":rr["year0"],"year1":rr["year1"],"a":ids[i],"b":ids[j],
                  "shared":int((u&w).sum()),"exclusive_a":x,"exclusive_b":y,
                  "jaccard":int((u&w).sum())/union if union else None,"eligible":bool(x>=3 and y>=3)})
    def gate(n):
        return sum(n.values())>=8 and n.get("historical",0)>=3 and n.get("current",0)>=3
    def grouped_rows(rows):
        return dict(Counter(r["era"] for r in rows if r["eligible"]))
    allsupport={}
    for r in radii:
        rows=[x[0] for x in plan[r]]
        n=grouped_rows(rows)
        ig=[]
        for a,b in combinations(ids,2):
            ir=[x for x in island_rows[r] if x["a"]==a and x["b"]==b]
            z=grouped_rows(ir)
            js=[x["jaccard"] for x in ir if x["jaccard"] is not None]
            ig.append({"a":a,"b":b,"eligible_year_pairs":sum(z.values()),"eligible_by_era":z,"gate_pass":gate(z),
                       "max_exclusive_a":max(x["exclusive_a"] for x in ir),"max_exclusive_b":max(x["exclusive_b"] for x in ir),
                       "median_jaccard_when_union_nonzero":float(np.median(js)) if js else None})
        allsupport[str(r)]={"eligible_year_pairs":sum(n.values()),"eligible_by_era":n,"gate_pass":gate(n),
            "max_local_stations":max(x["local_stations"] for x in rows),
            "min_nearest_station_km":min(x["nearest_station_km_both_years"] for x in rows),
            "median_local_stations":float(np.median([x["local_stations"] for x in rows])),
            "total_boundary_ambiguous_station_pairs":sum(x["boundary_ambiguous"] for x in rows),
            "n_island_pairs_passing":sum(x["gate_pass"] for x in ig),"island_pair_gates":ig,"all_year_pairs":rows}
    census=census_metadata(sys.argv[4],[(rr["year0"],rr["year1"]) for _,rr,_ in pairs])
    geod=[]
    for i,j in combinations(range(len(ids)),2):
        a,b=anchors.iloc[i],anchors.iloc[j]
        geod.append({"a":ids[i],"b":ids[j],"km":float(G.inv(float(a.longitude),float(a.latitude),float(b.longitude),float(b.latitude))[2]/1000)})
    receipt={"status":"SUPPORT_AUDITED","prior_roster_replay":support,"census_metadata":census,"island_distance_km":geod,"radii":allsupport,"demography_effect_fitted":False}
    dump("colony_support.json",receipt)
    log("COLONY_RESOURCE_SUPPORT",{"status":receipt["status"],"prior_roster_replay":support,"census_metadata":census,
        "island_distance_range_km":[min(x["km"] for x in geod),max(x["km"] for x in geod)],
        "radii":{k:{x:y for x,y in v.items() if x not in ("island_pair_gates","all_year_pairs")} for k,v in allsupport.items()},"demography_effect_fitted":False})
    outcome_rows=[];summaries={}
    for r in radii:
        if not allsupport[str(r)]["gate_pass"]:
            summaries[str(r)]={"status":"SUPPORT_HOLD"};continue
        for row,v,local,other in plan[r]:
            if not row["eligible"]:continue
            eligible=local|other
            for m in ("biovolume","density"):
                vals={}
                for tag,mask in (("regional",eligible),("local",local),("outside",other)):
                    a=float(v.loc[mask,m+"_0"].mean());b=float(v.loc[mask,m+"_1"].mean())
                    vals[tag]={"mean0":a,"mean1":b,"direction":direction(a,b),
                               "log_ratio":float(np.log(b/a)) if a>0 and b>0 else None}
                outcome_rows.append({"radius_km":r,"era":row["era"],"year0":row["year0"],"year1":row["year1"],
                     "metric":m,"n_local":int(local.sum()),"n_outside":int(other.sum()),**vals})
        result={}
        for metric in ("biovolume","density"):
            rows=[x for x in outcome_rows if x["radius_km"]==r and x["metric"]==metric]
            result[metric]={}
            for era in ("historical","current","all"):
                ss=rows if era=="all" else [x for x in rows if x["era"]==era]
                mat=Counter(x["regional"]["direction"]+" / "+x["local"]["direction"] for x in ss)
                grow=[x for x in ss if x["regional"]["direction"]=="increase"]
                result[metric][era]={"n":len(ss),"regional_increase":len(grow),
                       "regional_increase_local_decline":sum(x["local"]["direction"]=="decline" for x in grow),
                       "direction_table":dict(mat),
                       "both_positive_log_ratio_defined":sum(x["regional"]["log_ratio"] is not None and x["local"]["log_ratio"] is not None for x in ss)}
        summaries[str(r)]={"status":"DESCRIPTIVE_COMPLETE","metrics":result}
    res={"status":"COLONY_RESOURCE_CHECK_COMPLETE","support":receipt,"summaries":summaries,"outcomes":outcome_rows,
         "demography_effect_fitted":False,"model_fits":0,
         "limits":"Regional and local point-sampled indices, not actual accessible prey biomass. 50/100km broad comparisons not validated foraging range."}
    dump("result.json",res)
    log("COLONY_RESOURCE_RESULT",{"status":res["status"],"summaries":summaries,"model_fits":0,"demography_effect_fitted":False})
try:main()
except Exception as e:
    d={"status":"EXECUTION_HOLD","error":str(e)[:500],"demography_effect_fitted":False}
    dump("hold.json",d);log("COLONY_RESOURCE_HOLD",d);raise
