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
    mask=exact & record.isin(["haul","stratified pooled haul"]) & dates.dt.year.between(1995,2014) & dates.dt.month.isin(MONTHS) & program.notna() & (net!="") & np.isfinite(lat)&np.isfinite(lon)&(lat>=-90)&(lat<=-45)&(lon>=-180)&(lon<=360)&np.isfinite(top)&np.isfinite(bottom)&(top>=0)&(top<=20)&(bottom>=50)&np.isfinite(density)&(density>=0)
    q=pd.DataFrame({"source_row":np.flatnonzero(mask),"lat":lat[mask],"lon":((lon[mask]+180)%360)-180,
                    "year":dates.loc[mask].dt.year.to_numpy(int),"month":dates.loc[mask].dt.month.to_numpy(int),
                    "programme":program.loc[mask].to_numpy(),"net":net.loc[mask].to_numpy()})
    return q,density,info

def load_models(models):
    data={};institutions={};base=None;valid=[]
    for p in sorted(models.iterdir()):
        if not p.is_dir(): continue
        rec=json.loads((p/"receipt.json").read_text());m=rec["model"]
        require(rec["status"]=="EXECUTED" and m not in data,"Invalid model receipt")
        rr=json.loads((p/"radius_replay.json").read_text())
        require(rr["expanded_centers"]==34135 and rr["replayed_centers"]==8256,"Not the original expanded fields")
        with np.load(p/"offshore_fields.npz",allow_pickle=False) as z:
            a={k:z[k] for k in ("sample_id","lat","lon","valid","mapping_km","past")}
        if base is None: base={k:a[k] for k in ("sample_id","lat","lon")}
        else: require(all(np.array_equal(a[k],base[k]) for k in base),"Marine geometry mismatch")
        good=np.asarray(a["valid"],bool)&np.isfinite(a["mapping_km"])&(a["mapping_km"]<=100)
        require(a["past"].shape==(3,34135,3),"Historical array shape mismatch")
        require(np.isfinite(a["past"][:,good,:]).all(),"Nonfinite historical climate on valid support")
        data[m]=a["past"];institutions[m]=rec["institution"];valid.append(good)
    require(len(data)==27 and len(set(institutions.values()))==16,"Missing original model/institution roster")
    common=np.logical_and.reduce(valid)
    require(len(common)==34135 and int(common.sum())==33711,"Original common marine mask changed")
    return data,institutions,base,common

def map_centres(q,base,common):
    la=np.asarray(base["lat"]);lo=np.asarray(base["lon"])
    tree=cKDTree(xyz(la,lo)); xx=xyz(q.lat.to_numpy(),q.lon.to_numpy())
    nearest=tree.query(xx,k=1)[1]
    chosen=[];dist=[]
    for lat,lon,x,j in zip(q.lat,q.lon,xx,nearest):
        d=GEOD.inv(lon,lat,float(lo[j]),float(la[j]))[2]/1000
        # The WGS84 metric is everywhere larger than that of a sphere of
        # radius 6330 km in geodetic lat/lon: exact candidate superset.
        rr=2*np.sin(min(np.pi,d/6330+1e-10)/2)
        cand=np.asarray(tree.query_ball_point(x,rr),int)
        require(len(cand)>0,"Empty nearest-geodesic candidate set")
        ds=GEOD.inv(np.full(len(cand),lon),np.full(len(cand),lat),lo[cand],la[cand])[2]/1000
        k=np.lexsort((cand,ds))[0];chosen.append(cand[k]);dist.append(ds[k])
    a=q.copy();a["centre"]=np.asarray(chosen,int);a["map_km"]=dist
    a["common"]=common[a.centre]
    near=a[a.map_km<=25+1e-9].copy();b=near[near.common].copy()
    b["clat"]=la[b.centre];b["clon"]=((lo[b.centre]+180)%360)-180
    x,y=PROJ.transform(b.clon.to_numpy(),b.clat.to_numpy())
    ix=np.floor(x/250000).astype(int);iy=np.floor(y/250000).astype(int)
    b["block"]=[f"{a}:{c}" for a,c in zip(ix,iy)]
    # Assign each whole block to its projected centroid's longitude sector.
    inverse=Transformer.from_crs("EPSG:3031","EPSG:4326",always_xy=True)
    block_lon,_=inverse.transform((ix+.5)*250000,(iy+.5)*250000)
    b["sector"]=(np.floor(((np.asarray(block_lon)+180)%360)/60).astype(int)).clip(0,5)
    return b,{"calendar_method_eligible_hauls":len(q),"nearest_within25":len(near),"common_support_hauls":len(b),
              "excluded_invalid_nearest":len(near)-len(b),"median_mapping_km":float(b.map_km.median()) if len(b) else None}

def query_roster(b):
    keys=["centre","month","programme","net","block","sector"]
    q=b.groupby(keys,sort=True,as_index=False).agg(years=("year","nunique"),hauls=("year","size"),clat=("clat","first"),clon=("clon","first"))
    q=q.reset_index(drop=True)
    candidates={}
    for _,g in q.groupby(["month","programme","net"],sort=True):
        ii=g.index.to_numpy()
        for i in ii:
            ds=GEOD.inv(np.full(len(ii),q.at[i,"clon"]),np.full(len(ii),q.at[i,"clat"]),
                        q.loc[ii,"clon"].to_numpy(),q.loc[ii,"clat"].to_numpy())[2]/1000
            mask=(q.loc[ii,"block"].to_numpy()!=q.at[i,"block"])&(ds>=100-1e-9)&(ds<=1000+1e-9)
            cand=ii[mask];d=ds[mask]
            order=np.lexsort((cand,d));cand=cand[order];d=d[order]
            if len(cand)>=K:candidates[i]=(cand,d)
    eligible=q.loc[sorted(candidates)].copy()
    return q,eligible,candidates,keys

def main(archive,models,out):
    out.mkdir(parents=True,exist_ok=True)
    q,density,schema=source(archive,out)
    data,inst,base,common=load_models(models)
    b,mapping=map_centres(q,base,common)
    q,e,cand,keys=query_roster(b)
    sb=e.groupby("sector").block.nunique().to_dict()
    scope="CIRCUMPOLAR_HISTORICAL_SUPPORT" if len(e)>=50 and e.block.nunique()>=10 and sum(x>=2 for x in sb.values())>=3 and e.programme.nunique()>=2 else "REGIONAL_EXPLORATORY_ONLY" if len(e)>=30 and e.block.nunique()>=5 else "SUPPORT_HOLD"
    gate={**mapping,"n_all_cell_month_programme_net_queries":len(q),"eligible_queries":len(e),"eligible_blocks":int(e.block.nunique()),
          "eligible_programmes":int(e.programme.nunique()),"sectors_with_two_blocks":int(sum(x>=2 for x in sb.values())),
          "sector_block_counts":{str(k):int(v) for k,v in sb.items()},"query_counts_by_programme":{str(k):int(v) for k,v in e.programme.value_counts().items()},
          "query_counts_by_sector":{str(k):int(v) for k,v in e.sector.value_counts().items()},
          "scope":scope,"effect_estimates_computed":False}
    dump(out/"support.json",gate)
    print("PREY_SUPPORT "+json.dumps(gate),flush=True)
    if scope=="SUPPORT_HOLD":
        dump(out/"result.json",{"status":"SUPPORT_HOLD","support":gate});return
    # Magnitudes used only after prespecified support gate. No raw outcomes exported.
    b["y"]=np.log1p(density[b.source_row.to_numpy(int)])
    y=b.groupby(keys+["year"],sort=True).y.mean().groupby(level=list(range(len(keys)))).mean().rename("y").reset_index()
    original_keys=q[keys].copy()
    q=q.merge(y,on=keys,how="left",sort=False,validate="one_to_one")
    require(len(q)==len(y) and q.y.notna().all() and q[keys].equals(original_keys),"Outcome roster/order mismatch")
    yy=q.y.to_numpy(); idx=q.centre.to_numpy(int); rows=[]
    for m,past in data.items():
        for i,(c,ds) in cand.items():
            j=MONTHS[q.at[i,"month"]];delta=np.abs(past[j,idx[c],:]-past[j,idx[i],:])/SCALE
            g=c[:K]
            ice=np.flatnonzero(delta[:,0]<=1+1e-10);full=np.flatnonzero(delta.max(1)<=1+1e-10)
            pi=c[ice[:K]] if len(ice)>=K else g;pf=c[full[:K]] if len(full)>=K else g
            errs=[abs(yy[i]-yy[z].mean()) for z in (g,pi,pf)]
            rows.append({"model":m,"institution":inst[m],"block":q.at[i,"block"],"sector":int(q.at[i,"sector"]),
                         "geo_mae":errs[0],"ice_mae":errs[1],"full_mae":errs[2],"ice_minus_full":errs[1]-errs[2],
                         "geo_minus_full":errs[0]-errs[2],"geo_minus_ice":errs[0]-errs[1],
                         "ice_match":float(len(ice)>=K),"full_match":float(len(full)>=K),
                         "geo_distance":float(ds[:K].mean()),
                         "ice_distance":float(ds[ice[:K]].mean() if len(ice)>=K else ds[:K].mean()),
                         "full_distance":float(ds[full[:K]].mean() if len(full)>=K else ds[:K].mean())})
    z=pd.DataFrame(rows)
    require(len(z)==27*len(e),"Incomplete model/query result grid")
    metrics=["geo_mae","ice_mae","full_mae","ice_minus_full","geo_minus_full","geo_minus_ice","ice_match","full_match","geo_distance","ice_distance","full_distance"]
    # Different held-out blocks may share training observations. Descriptive, not independent tests.
    blocks=z.groupby(["model","institution","block","sector"],as_index=False)[metrics].mean()
    modelscores=blocks.groupby(["model","institution"],as_index=False)[metrics].mean()
    institution=modelscores.groupby("institution",as_index=False)[metrics].mean()
    blockscore=blocks.groupby(["block","sector"],as_index=False)[metrics].mean()
    sectors=blockscore.groupby("sector",as_index=False)[metrics].mean()
    mean=modelscores[metrics].mean()
    # All block and sector deletions of the held-out performance summaries.
    # No refit: these assess geographic influence of test error, not novel training folds.
    lo_sector={str(int(s)):float(blockscore.loc[blockscore.sector!=s,"ice_minus_full"].mean()) for s in sorted(blockscore.sector.unique()) if (blockscore.sector!=s).any()}
    lo_block={str(k):float(blockscore.loc[blockscore.block!=k,"ice_minus_full"].mean()) for k in sorted(blockscore.block.unique()) if (blockscore.block!=k).any()}
    posmodels=int((modelscores.ice_minus_full>0).sum());posblocks=int((blockscore.ice_minus_full>0).sum())
    cover=float(z.full_match.mean())
    stable=(mean.ice_minus_full>0 and posmodels>len(modelscores)/2 and posblocks>len(blockscore)/2 and bool(lo_sector) and all(v>0 for v in lo_sector.values()))
    status="HISTORICAL_INCREMENTAL_TRANSFER_SUPPORTED_ON_SCOPE" if scope=="CIRCUMPOLAR_HISTORICAL_SUPPORT" and cover>=.25 and stable and mean.geo_minus_full>0 else "REGIONAL_PILOT_NO_CIRCUMPOLAR_CLAIM" if scope=="REGIONAL_EXPLORATORY_ONLY" else "NO_STABLE_INCREMENTAL_TRANSFER"
    result={"status":status,"support":gate,"model_equal_block_equal":{k:float(v) for k,v in mean.items()},
            "institution_equal_block_equal":{k:float(v) for k,v in institution[metrics].mean().items()},
            "full_match_query_equal":cover,"positive_model_means":posmodels,"positive_block_means":posblocks,
            "sector_omission_ice_minus_full":lo_sector,"block_omission_ice_minus_full":lo_block,
            "all_models":27,"all_institutions":16,"effect_estimates_computed":True,
            "scope_limit":"Spatial transfer of historical log-density, not temporal response, independent replication, prey biomass or future penguin outcome. Shared training and climate models preclude independent replicate claims."}
    modelscores.to_csv(out/"model_scores.csv",index=False);blocks.to_csv(out/"model_block_scores.csv",index=False)
    blockscore.to_csv(out/"block_scores.csv",index=False);sectors.to_csv(out/"sector_scores.csv",index=False)
    dump(out/"result.json",result)
    print("PREY_RESULT "+json.dumps({k:v for k,v in result.items() if k!="block_omission_ice_minus_full"}),flush=True)

if __name__=="__main__":
    out=Path(sys.argv[3])
    try: main(Path(sys.argv[1]),Path(sys.argv[2]),out)
    except Exception as e:
        out.mkdir(parents=True,exist_ok=True)
        dump(out/"execution_hold.json",{"status":"EXECUTION_HOLD","error":str(e)})
        print("PREY_EXECUTION_HOLD "+str(e),file=sys.stderr,flush=True)
        raise
