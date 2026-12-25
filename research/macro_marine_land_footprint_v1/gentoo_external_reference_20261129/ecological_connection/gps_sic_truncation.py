"""Predeclared descriptive paired marine-use SIC truncation test.
No niche suitability, foraging event, or future validation claim. Aggregate only.
Inputs: pinned BAS Signy and filtered RAATD archives and exact same-month OSI-450-a1 v3.1 native files.
Separate GPS fixes from provider SSM predicted positions. No pooling sources.
Primary DJF, one earliest observed/predicted fix per UTC hour, >2 km from anchor.
Require valid support in both inside/outside partitions; no nearest-wet rescue.
Main estimand per deployment-month mean(full use SIC)-mean(within 100 km use SIC),
then equal month within deployment and equal deployments within group.
No p-values; two independent years with >=3 deployments/stage for a recurring
descriptive direction; all groups and support reported regardless of result.
Sensitivity 150 km, native valid-cell area mean within 100 km, raw distance counts.
Unknown stages not inferred. Existing manuscript and submission remain frozen.
"""
import csv, datetime as dt, hashlib, io, json, re, sys, urllib.request, zipfile
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
import h5py
from scipy.spatial import cKDTree
from pyproj import Geod
GD=Geod(ellps="WGS84")
EXPECTED={"ADPE":("SIA","f326570ec4925ab427e26e68ae275182f455966b70fcf3cb7159c2a36fbd6801"),"CHPE":("SIC","2359cc78cc8f5abffa6d0ad0218259ce68ac52e8c4b5825d372bebd0cce5555e"),"GEPE":("SIG","550580b532831df1db7f6d5fcc242cd3082da679e3c9488ffffb81e1672e21e9")}
RAATD={"ADPE_ssm_by_id_predicted.csv":"0a88c1c269c5c49f5fcdbe3adc87b571c27ef136fd1a13737432295ab2647ebe","RAATD_metadata.csv":"c5b61bf45a82bd1819282dd6f3d8058454941c6ebf329542286fe614bb399ee1"}
BASE="https://thredds.met.no/thredds/fileServer/osisaf/met.no/reprocessed/ice/conc_450a1_files/monthly/{year}/ice_conc_sh_ease2-250_cdr-v3p1_{k}.nc"
def sha(b):return hashlib.sha256(b).hexdigest()
def season(t):return int(t.year-(t.month<7))
def norm(s):return str(s).strip().lower()
def distance(lat,lon,a,b):
    a=np.asarray(a,dtype=float);b=np.asarray(b,dtype=float)
    return GD.inv(np.full(a.shape,lon),np.full(a.shape,lat),b,a)[2]/1000.
def validpos(d):
    return d.dropna(subset=["t","lat","lon"]).query("-90 <= lat < -50 and -180 <= lon <= 180")
def cleandata(d):
    d=validpos(d).sort_values("t")
    # All rows of conflicting timestamps are excluded; identical repeats collapsed.
    d=d.drop_duplicates(["t","lat","lon"])
    d=d[~d.t.duplicated(keep=False)].copy()
    if len(d)>=3:
        a=d.lat.to_numpy();b=d.lon.to_numpy()
        seconds=d.t.diff().dt.total_seconds().to_numpy()[1:]
        speed=GD.inv(b[:-1],a[:-1],b[1:],a[1:])[2]/seconds
        bad=np.r_[False,(speed[:-1]>10)&(speed[1:]>10),False]
        d=d.loc[~bad].copy()
    return d
def get_hourly(d,anchor,yr):
    if len(d)==0 or any(season(t)!=yr for t in d.t):return None
    # Entire allowed Nov-Feb series must have adequate support before DJF subset.
    d=d[d.t.dt.month.isin([11,12,1,2])].copy()
    if d.empty:return None
    d["hour"]=d.t.dt.floor("h")
    d=d.drop_duplicates("hour",keep="first").copy()
    d["r"]=distance(*anchor,d.lat,d.lon)
    if len(d)<12 or (d.r>2).sum()<4:return None
    d=d[(d.r>2)&d.t.dt.month.isin([12,1,2])].copy()
    if d.empty:return None
    d["month"]=d.t.dt.year*100+d.t.dt.month
    return d
def read_bas(root):
    out=[];audit={}
    for sp,(prefix,digest) in EXPECTED.items():
        counts=Counter()
        with zipfile.ZipFile(root/(sp+".zip")) as z:
            assert sha((root/(sp+".zip")).read_bytes())==digest
            files=[n for n in z.namelist() if n.lower().endswith(".csv")]
            md=[n for n in files if "metadata" in n.lower()]
            assert len(md)==1
            m=pd.read_csv(z.open(md[0]),encoding="utf-8-sig")
            m["Dep_ID"]=m.Dep_ID.astype(str).str.upper().str.strip()
            iddup=set(m.loc[m.Dep_ID.duplicated(keep=False),"Dep_ID"])
            m=m[~m.Dep_ID.isin(iddup)].set_index("Dep_ID")
            candidates=[n for n in files if n not in md and Path(n).name.split("_")[0].upper().startswith(prefix)]
            dups=Counter(Path(n).name.split("_")[0].upper() for n in candidates)
            for n in candidates:
                dep=Path(n).name.split("_")[0].upper();counts["source_tracks"]+=1
                if dups[dep]!=1 or dep in iddup:counts["ambiguous_id"]+=1;continue
                if dep not in m.index:counts["unmatched"]+=1;continue
                row=m.loc[dep]
                stagekey=[k for k in row.index if k.lower().startswith("stage")]
                assert len(stagekey)==1
                stage=norm(row[stagekey[0]])
                stage={"chick guard":"guard","brood guard":"guard","incubating":"incubation"}.get(stage,stage)
                if stage not in {"incubation","guard","creche"}:counts["unknown_stage"]+=1;continue
                start=pd.to_datetime(row.get("Date_deployed"),format="%d/%m/%Y",errors="coerce")
                endkey=[k for k in row.index if k.lower().startswith(("date_retrieved","date_retreived"))]
                end=pd.to_datetime(row[endkey[0]],format="%d/%m/%Y",errors="coerce") if len(endkey)==1 else pd.NaT
                if pd.isna(start) or pd.isna(end) or end<start:counts["dates"]+=1;continue
                d=pd.read_csv(z.open(n),encoding="utf-8-sig")
                d=d.rename(columns={"DateTime":"t","Latitude_degrees_north":"lat","Longitude_degrees_east":"lon"})
                d["t"]=pd.to_datetime(d.t,errors="coerce",utc=True)
                d["t"]=d.t.dt.tz_convert(None)
                for c in ("lat","lon"):d[c]=pd.to_numeric(d[c],errors="coerce")
                d=d[(d.t>=start)&(d.t<end+pd.Timedelta(days=1))]
                d=cleandata(d)
                if len(d)<2:counts["no_positions"]+=1;continue
                yr=season(start)
                if any(season(t)!=yr for t in d.t):counts["season_mismatch"]+=1;continue
                f=d.iloc[0];l=d.iloc[-1]
                latkey=[k for k in row.index if k.lower().startswith(("nest_latitude","nest_lat "))]
                lonkey=[k for k in row.index if k.lower().startswith(("nest_longitude","nest_lon "))]
                anchor=None;kind=None
                if len(latkey)==len(lonkey)==1:
                    a=pd.to_numeric(row[latkey[0]],errors="coerce");b=pd.to_numeric(row[lonkey[0]],errors="coerce")
                    if np.isfinite(a) and np.isfinite(b) and -90<=a<-50 and -180<=b<=180 and max(distance(a,b,[f.lat,l.lat],[f.lon,l.lon]))<=10:
                        anchor=(float(a),float(b));kind="reported_nest"
                if anchor is None and distance(-60.725,-45.58833,[f.lat],[f.lon])[0]<=10 and distance(f.lat,f.lon,[l.lat],[l.lon])[0]<=5:
                    anchor=(float(f.lat),float(f.lon));kind="first_fix_proxy"
                if anchor is None:counts["anchor_gate"]+=1;continue
                d=get_hourly(d,anchor,yr)
                if d is None:counts["hour_gate"]+=1;continue
                counts["eligible"]+=1
                out.append(("BAS",sp,"Signy",stage,yr,dep,anchor,kind,d))
        audit[sp]=dict(counts)
    return out,audit
def read_raatd(root):
    for name,digest in RAATD.items():assert sha((root/name).read_bytes())==digest
    m=pd.read_csv(root/"RAATD_metadata.csv",encoding="cp1252",dtype=str)
    m=m[m.abbreviated_name.str.upper().eq("ADPE")].copy()
    # Exact ID must be unique across the focal metadata.
    counts=Counter(); counts["metadata_rows"]=len(m)
    m=m[~m.individual_id.duplicated(keep=False)].set_index("individual_id")
    p=pd.read_csv(root/"ADPE_ssm_by_id_predicted.csv",dtype={"individual_id":str})
    p=p.rename(columns={"date":"t","decimal_latitude":"lat","decimal_longitude":"lon"})
    p["t"]=pd.to_datetime(p.t,errors="coerce",utc=True).dt.tz_convert(None)
    for c in ("lat","lon"):p[c]=pd.to_numeric(p[c],errors="coerce")
    out=[]
    for dep,d in p.groupby("individual_id",sort=True):
        counts["tracks"]+=1
        if dep not in m.index:counts["unmatched"]+=1;continue
        r=m.loc[dep]
        if (norm(r.keepornot),norm(r.device_type),norm(r.age_class))!=("keep","gps","adult"):counts["not_adult_gps_keep"]+=1;continue
        a=pd.to_numeric(r.deployment_decimal_latitude,errors="coerce");b=pd.to_numeric(r.deployment_decimal_longitude,errors="coerce")
        if not(np.isfinite(a) and np.isfinite(b) and -90<=a<-50 and -180<=b<=180):counts["no_anchor"]+=1;continue
        anchor=(float(a),float(b));d=cleandata(d)
        if len(d)<2:counts["empty"]+=1;continue
        f,l=d.iloc[0],d.iloc[-1]
        if max(distance(*anchor,[f.lat,l.lat],[f.lon,l.lon]))>10:counts["return_gate"]+=1;continue
        yr=season(f.t)
        if yr<1995 or yr>2018 or any(season(t)!=yr for t in d.t) or not d.t.dt.month.isin([11,12,1,2]).all():counts["season_gate"]+=1;continue
        d=get_hourly(d,anchor,yr)
        if d is None:counts["hour_gate"]+=1;continue
        counts["eligible"]+=1
        out.append(("RAATD_SSM","ADPE",str(r.deployment_site),"unknown",yr,dep,anchor,"reported_deployment",d))
    return out,dict(counts)
def xyz(lat,lon):
    a=np.deg2rad(lat);b=np.deg2rad(lon);return np.column_stack([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)])
def acquire(k):
    u=BASE.format(year=k//100,k=k)
    for i in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Antarctic-research-reproducibility/1.0"}),timeout=35) as f:b=f.read(4000001)
            assert 100000<len(b)<=4000000
            with h5py.File(io.BytesIO(b),"r") as f:
                ver=f.attrs["product_version"]
                if isinstance(ver,bytes):ver=ver.decode()
                assert ver=="3.1",ver
                t=dt.datetime(1978,1,1)+dt.timedelta(seconds=float(f["time"][0]))
                assert 100*t.year+t.month==k
                la=f["lat"][:].ravel();lo=f["lon"][:].ravel()
                fp=sha(np.ascontiguousarray(np.column_stack([la,lo])).tobytes())
                raw=f["ice_conc"][0].ravel();flag=f["status_flag"][0].ravel()
                sic=raw*float(f["ice_conc"].attrs["scale_factor"][0])
                good=(raw!=int(f["ice_conc"].attrs["_FillValue"][0]))&(flag!=int(f["status_flag"].attrs["_FillValue"][0]))&((flag&3)==0)&(sic>=0)&(sic<=100)
            return k,(la,lo,sic,good,fp),dict(month=k,status="VERIFIED",url=u,sha256=sha(b),bytes=len(b),grid_sha256=fp)
        except Exception as e:
            err=repr(e)
    return k,None,dict(month=k,status="FAILED",url=u,error=err)
def mean(x):return float(np.mean(x))
def evaluate(records,grids,tree,indices,la,lo):
    rows=[];reject=Counter()
    for source,sp,site,stage,yr,dep,anchor,kind,d in records:
        # Equal-area EASE2 cells, distance calculated on WGS84.
        candidates=indices[tree.query_ball_point(xyz([anchor[0]],[anchor[1]])[0],2*np.sin(110/6371.0088/2))]
        near=candidates[distance(*anchor,la[candidates],lo[candidates])<=100]
        for month,z in d.groupby("month"):
            key=f"{source}:{sp}:{site}:{stage}:{yr}"
            if month not in grids:reject[(key,"month_missing")]+=1;continue
            _,_,sic,good,_=grids[month]
            _,ix=tree.query(xyz(z.lat,z.lon));ix=indices[ix]
            dd=GD.inv(z.lon.to_numpy(),z.lat.to_numpy(),lo[ix],la[ix])[2]/1000
            valid=good[ix]&(dd<=25)&np.isfinite(dd)
            r=z.r.to_numpy();v=sic[ix];inner=r<=100;outer=~inner
            if valid.sum()<5 or valid.mean()<.8 or (valid&inner).sum()<5 or valid[inner].mean()<.8 or (outer.any() and valid[outer].mean()<.8):
                reject[(key,"matched_support")]+=1;continue
            full=mean(v[valid]);within=mean(v[valid&inner])
            i150=r<=150
            w150=mean(v[valid&i150]) if (valid&i150).sum()>=5 and valid[i150].mean()>=.8 else None
            area=mean(sic[near[good[near]]]) if len(near)>=3 and good[near].sum()>=3 and good[near].mean()>=.8 else None
            rows.append(dict(source=source,species=sp,site=site,stage=stage,season=yr,dep=dep,month=int(month),anchor_kind=kind,
                             n=int(len(z)),n_valid=int(valid.sum()),outside_fraction=mean(outer),full_sic=full,within_sic=within,
                             full_minus_100=full-within,full_minus_150=None if w150 is None else full-w150,
                             full_minus_area=None if area is None else full-area,within_minus_area=None if area is None else within-area,
                             outside_minus_inside=mean(v[valid&outer])-within if (valid&outer).sum()>=5 else None))
    return rows,[dict(group=k[0],reason=k[1],n=v) for k,v in sorted(reject.items())]
def summarize(rows):
    if not rows:return [],[]
    df=pd.DataFrame(rows)
    keys=["source","species","site","stage","season","dep"]
    metrics=["outside_fraction","full_sic","within_sic","full_minus_100","full_minus_150","full_minus_area","within_minus_area","outside_minus_inside"]
    by=df.groupby(keys,dropna=False)[metrics].mean().reset_index()
    out=[]
    for labels,z in by.groupby(keys[:-1],dropna=False):
        rec=dict(zip(keys[:-1],labels));rec["n_deployments"]=len(z)
        rec["n_with_outside"]=int((z.outside_fraction>0).sum())
        rec["n_abs_change_ge5pp"]=int((z.full_minus_100.abs()>=5).sum())
        for m in metrics:
            a=z[m].dropna()
            rec[m+"_mean"]=mean(a) if len(a) else None
            rec[m+"_median"]=float(a.median()) if len(a) else None
            rec[m+"_n"]=len(a)
        out.append(rec)
    overall=[]
    for labels,z in by.groupby(keys[:-2],dropna=False):
        rec=dict(zip(keys[:-2],labels));rec["n_deployments"]=len(z);rec["n_seasons"]=int(z.season.nunique());rec["n_with_outside"]=int((z.outside_fraction>0).sum());rec["n_abs_change_ge5pp"]=int((z.full_minus_100.abs()>=5).sum())
        for m in metrics:
            a=z[m].dropna()
            rec[m+"_mean"]=mean(a) if len(a) else None
            rec[m+"_median"]=float(a.median()) if len(a) else None
            rec[m+"_n"]=len(a)
        overall.append(rec)
    return out,overall
def main():
    root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
    a,aa=read_bas(root/"bas");b,bb=read_raatd(root/"raatd");records=a+b
    support=Counter((x[0],x[1],x[2],x[3],x[4]) for x in records)
    print("TRACK_SUPPORT",json.dumps({"BAS":aa,"RAATD":bb,"groups":[[*k,v] for k,v in sorted(support.items())]}),flush=True)
    months=sorted(set(int(k) for x in records for k in x[-1].month.unique()))
    with ThreadPoolExecutor(max_workers=6) as ex:r=list(ex.map(acquire,months))
    grids={k:d for k,d,_ in r if d is not None}
    receipts=[q for _,_,q in r]
    assert grids,"no verified SIC files"
    la,lo,_,_,fp=next(iter(grids.values()));assert all(x[-1]==fp for x in grids.values())
    indices=np.flatnonzero(np.isfinite(la)&np.isfinite(lo)&(la<-50)&(lo>=-180)&(lo<=360))
    tree=cKDTree(xyz(la[indices],lo[indices]))
    rows,reject=evaluate(records,grids,tree,indices,la,lo)
    seasonal,overall=summarize(rows)
    result=dict(status="EXECUTED" if rows else "NO_MATCHED_SUPPORT",bas_audit=aa,raatd_audit=bb,
                pre_environment_support=[[*k,v] for k,v in sorted(support.items())],n_month_files_verified=len(grids),n_month_files_requested=len(months),n_deployment_months=len(rows),
                n_deployments=len(set((x["source"],x["dep"]) for x in rows)),seasonal=seasonal,overall=overall,rejections=reject,
                limits="DJF monthly SIC, not instantaneous conditions; no foraging classification. BAS raw GPS hourly fixes; RAATD provider SSM positions, unknown breeding stage. Same deployment-month comparison, paired support only; no extrapolation to future or other regions. Not exact reproduction of previous stricter anchor gate (Signy island-centre fallback within 10km rather than full coastal tile atlas). No row-level data output.")
    def conv(x):
        if isinstance(x,np.generic):return x.item()
        raise TypeError(type(x))
    (out/"summary.json").write_text(json.dumps(result,indent=2,default=conv,allow_nan=False)+"\n")
    (out/"source_receipts.json").write_text(json.dumps(receipts,indent=2)+"\n")
    print("TRUNCATION_RESULT",json.dumps(result,default=conv,allow_nan=False),flush=True)
if __name__=="__main__":main()
