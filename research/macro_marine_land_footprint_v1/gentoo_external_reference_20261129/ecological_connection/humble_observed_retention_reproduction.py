"""Regional proof of concept; frozen before any climate/outcome association.
Humble Island only; NOT the five-block reproductive bridge, not a new
circumpolar validation. Source Fraser/Palmer LTER DOI
10.6073/pasta/f9cb36ca8e097389b8525286b0e7cff7; ATCM XLIV ASMA7 Humble
island anchor 64°45.9'S 64°05.2'W (fixed, not fitted). Raw source hash must
match prior event audit. Only explicit two-positive-egg nests; both fates
resolved with positive ordered terminal events (strict same source audit).
Sensitivity bounds include all explicitly two-egg nests, unknown fate
treated as either success/failure at each unresolved egg. Do not call
selected two-egg outcome population-wide breeding success.
Observed December of season start (avoid February post-creche; December
association may still overlap outcome timing). 1995-2004 annual reference
snapshots, 2005-2017 target seasons. Same WGS84 2-100km reference /
2-300km target; fixed OSI grid and historical mask >=8/10 reference Decembers.
Nearest EN4 1deg grid <=80km, no wet rescue; top potential T and salinity.
Primary objective-analysis fields; observed weights >=.1 sensitivity,
same historical geographic mask, both years, >=80% coverage of each radius,
>=5 reference and >=20 search cells. >=8/10 baseline years per target;
no imputation. .5/1/2 fixed thresholds, no tuned biological tolerance.
Annual loss = mean over eligible reference years of fraction of past local
vectors lacking analogue inside300km in that December. Distinct annual
estimand, not CMIP6 20-year climatology comparison.
Require >=10 outcome+environment years (>=10 fully resolved two-egg nests
per year). Equal years; descriptive Spearman and adjusted year-only OLS.
Forward expanding-window ridge (alpha=1; train scaling only) year + local
SIC/T/S vs same plus loss. >=7 earlier seasons, >=3 test seasons.
No significance claim; no alternative outcome chosen after looking.
All scales/modes and failed support reported; no individual raw release.
"""
import sys,io,json,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import spearmanr
import xarray as xr
import icechunk
import gps_sic_truncation as old
import gps_three_axis_niche as en4
import direct_reproduction_event_source_audit as source
ANCHOR=(-64-45.9/60,-64-5.2/60)
BASE=list(range(1995,2005));TEST=list(range(2005,2018))
SCALE=np.array([10.,.25,.1]);MULT=(.5,1.,2.)
PIN="261d678cabb6386d6b5bf0f2e725bd957eb83380ba13a4c0a63680b58de1d822"
def outcome():
    b,rc=source.get(source.PAL+".csv?"+",".join(source.KEYS+source.EVENTS))
    assert hashlib.sha256(b).hexdigest()==PIN,rc
    d=pd.read_csv(io.BytesIO(b),skiprows=[1],dtype=str,keep_default_na=False)
    assert list(d)==source.KEYS+source.EVENTS and len(d)==1726 and d.island_name.eq("HUM").all()
    d["season"]=d.study_name.str.extract(r"^PAL(\d{2})\d{2}$")[0].astype(int)
    d["season"]=np.where(d.season>=90,d.season+1900,d.season+2000)
    assert np.all((d.season+1)%100==d.study_name.str[-2:].astype(int))
    d=d.drop_duplicates();d=d.loc[~d.duplicated(source.KEYS,keep=False)].copy()
    assert len(d)==1704
    ev=d[source.EVENTS].apply(pd.to_numeric,errors="coerce")
    p=ev.gt(0)&ev.le(366)&ev.mod(1).eq(0)
    for n in (1,2):
        a,e,h,l,c=[f"{s}{n}_{z}_date" for s,z in [("egg","lay"),("egg","loss"),("chick","hatch"),("chick","loss"),("chick","creche")]]
        egg=p[a]&p[e]&~p[h]&~p[l]&~p[c]&(ev[e]>=ev[a])
        loss=p[a]&p[h]&p[l]&~p[e]&~p[c]&(ev[h]>=ev[a])&(ev[l]>=ev[h])
        creche=p[a]&p[h]&p[c]&~p[e]&~p[l]&(ev[h]>=ev[a])&(ev[c]>=ev[h])
        d[f"laid{n}"]=p[a];d[f"resolved{n}"]=egg|loss|creche;d[f"success{n}"]=creche
    d=d[d.laid1&d.laid2].copy()
    rows=[]
    for y,g in d.groupby("season"):
        z=g[g.resolved1&g.resolved2]
        success=g.success1.astype(int)+g.success2.astype(int)
        uncertain=2-g.resolved1.astype(int)-g.resolved2.astype(int)
        rows.append(dict(year=int(y),two_egg_n=len(g),resolved_n=len(z),resolved_fraction=len(z)/len(g),outcome=float((z.success1.astype(int)+z.success2.astype(int)).mean()) if len(z) else None,lower=float(success.mean()),upper=float((success+uncertain).mean())))
    return pd.DataFrame(rows),rc
def get_fields(out):
    months=[100*y+12 for y in BASE+TEST]
    with ThreadPoolExecutor(max_workers=4) as ex:r=list(ex.map(old.acquire,months))
    # One retry of failed source retrieval, not change in dataset/version.
    r=[old.acquire(k) if v is None else (k,v,rc) for k,v,rc in r]
    (out/"osi_receipts.json").write_text(json.dumps([rc for k,v,rc in r],indent=2))
    ice={k:v for k,v,_ in r if v is not None}
    assert set(ice)==set(months),("missing_osi",sorted(set(months)-set(ice)))
    la,lo,_,_,fp=ice[months[0]];assert all(v[-1]==fp for v in ice.values())
    ids=np.flatnonzero(np.isfinite(la)&np.isfinite(lo)&(la>=ANCHOR[0]-4)&(la<=ANCHOR[0]+4))
    rad=old.distance(*ANCHOR,la[ids],lo[ids]);ids=ids[(rad>2)&(rad<=300)]
    rad=old.distance(*ANCHOR,la[ids],lo[ids])
    store=icechunk.s3_storage(bucket=en4.BUCKET,prefix=en4.PREFIX,region="us-east-1",endpoint_url=en4.ENDPOINT,anonymous=True,force_path_style=True)
    repo=icechunk.Repository.open(store);sess=repo.readonly_session(snapshot_id="H814RNXYPFAQAESQAH00")
    ds=xr.open_zarr(sess.store,consolidated=False,chunks=None)
    depth=float(ds.depth.values[0]);assert 0<=depth<=10
    elat=ds.latitude.values;elon=ds.longitude.values
    ilat=np.flatnonzero(abs(elat-ANCHOR[0])<=5)
    ilon=np.flatnonzero(abs((elon-ANCHOR[1]+180)%360-180)<=10)
    a,b=np.meshgrid(elat[ilat],elon[ilon],indexing="ij")
    a,b=a.ravel(),b.ravel()
    _,j=cKDTree(old.xyz(a,b)).query(old.xyz(la[ids],lo[ids]))
    sep=old.GD.inv(lo[ids],la[ids],b[j],a[j])[2]/1000
    y=pd.DatetimeIndex(ds.time.values);labels=y.year*100+y.month
    variables=["thetao","so","thetao_obs_weights","so_obs_weights"]
    assert all(v in ds for v in variables)
    receipt=dict(snapshot=str(sess.snapshot_id),depth_m=depth,units={v:str(ds[v].attrs.get("units")) for v in variables},months=[])
    fields={}
    for m in months:
        ix=np.flatnonzero(labels==m);assert len(ix)==1
        arr=[]
        for v in variables:
            q=ds[v].isel(time=int(ix[0]),depth=0,latitude=ilat,longitude=ilon).transpose("latitude","longitude").values.astype(float)
            if v=="thetao":
                u=str(ds[v].attrs.get("units","")).lower()
                if u in ("k","kelvin"):q-=273.15
                else:assert u in ("degc","degree_celsius","degrees_celsius","degree_c","degrees_c","celsius","°c","c"),u
            if v=="so":assert str(ds[v].attrs.get("units","")).lower() in ("1","psu","0.001","g kg-1","g/kg","1e-3","practical_salinity_unit")
            arr.append(q.ravel()[j])
        _,_,sic,good,_=ice[m]
        z=np.column_stack([sic[ids]]+arr[:2]);w=np.column_stack(arr[2:])
        ok=good[ids]&(sep<=80)&np.isfinite(z).all(1)&(z[:,1]>=-5)&(z[:,1]<=30)&(z[:,2]>0)&(z[:,2]<=45)
        obs=ok&np.isfinite(w).all(1)&(w>=.1).all(1)
        fields[m//100]=(z,ok,obs)
        receipt["months"].append(dict(month=m,sha256=en4.hasharr(np.column_stack([z,w])),valid=int(ok.sum()),observed=int(obs.sum())))
        print("REGIONAL_MONTH",m,"valid",int(ok.sum()),"observed",int(obs.sum()),flush=True)
    (out/"en4_receipt.json").write_text(json.dumps(receipt,indent=2))
    return fields,rad
def regional_exposure(fields,rad):
    frame=np.stack([fields[y][1] for y in BASE]).sum(0)>=8
    near=frame&(rad<=100)
    assert near.sum()>=5 and frame.sum()>=20
    rows=[];support=[]
    for mode,idx in [("objective_analysis",1),("observed_weight_ge0.1",2)]:
        for y in TEST:
            z=fields[y][0];ok=fields[y][idx]&frame
            good=[];means=[]
            for by in BASE:
                a=fields[by][0];common=ok&fields[by][idx]
                q=common&near
                if q.sum()<5 or common.sum()<20 or q.sum()/near.sum()<.8 or common.sum()/frame.sum()<.8:continue
                dist=cKDTree(z[common]/SCALE).query(a[q]/SCALE,k=1,p=np.inf)[0]
                good.append([float(np.mean(dist>f+1e-10)) for f in MULT])
                means.append(z[q].mean(0))
            rec=dict(mode=mode,year=y,ref_years=len(good),fixed_near=int(near.sum()),fixed_search=int(frame.sum()),target_near=int((ok&near).sum()),target_search=int(ok.sum()))
            support.append(rec)
            if len(good)<8:continue
            mu=np.mean(means,axis=0)
            for f,val in zip(MULT,np.mean(good,axis=0)):rows.append(rec|dict(multiplier=f,loss=float(val),sic=float(mu[0]),thetao=float(mu[1]),salinity=float(mu[2])))
    return pd.DataFrame(rows),support
def fit_predict(train,test,features,target):
    x=train[features].to_numpy(float);z=test[features].to_numpy(float)
    mu=x.mean(0);sd=x.std(0);sd[sd<1e-10]=1
    x=(x-mu)/sd;z=(z-mu)/sd
    yy=train[target].to_numpy(float);m=yy.mean()
    beta=np.linalg.solve(x.T@x+np.eye(x.shape[1]),x.T@(yy-m))
    return float((m+z@beta)[0])
def stats(d,target):
    d=d.sort_values("year").reset_index(drop=True);n=len(d)
    y=d[target].to_numpy(float);x=d.loss.to_numpy(float)
    X=np.column_stack([np.ones(n),d.year.to_numpy(float)-d.year.mean(),x])
    def beta(t):
        z=t.sort_values("year")
        xx=np.column_stack([np.ones(len(z)),z.year.to_numpy(float)-z.year.mean(),z.loss])
        return float(np.linalg.lstsq(xx,z[target],rcond=None)[0][-1]) if np.linalg.matrix_rank(xx)==3 else None
    slope=beta(d);loo=[beta(d.drop(i)) for i in d.index]
    p=[];q=[];pred_years=[];actual=[]
    for i in range(7,n):
        a,b=d.iloc[:i],d.iloc[i:i+1]
        p.append(fit_predict(a,b,["year","sic","thetao","salinity"],target));q.append(fit_predict(a,b,["year","sic","thetao","salinity","loss"],target));actual.append(float(b[target].iloc[0]));pred_years.append(int(b.year.iloc[0]))
    p,q,actual=map(np.array,(p,q,actual));mae0=float(np.mean(abs(p-actual))) if len(p)>=3 else None;mae1=float(np.mean(abs(q-actual))) if len(q)>=3 else None
    rho=float(spearmanr(x,y).statistic) if np.unique(x).size>1 and np.unique(y).size>1 else None
    return dict(n=n,years=d.year.tolist(),spearman=rho,year_adjusted_slope=slope,loo_slope_range=[min(v for v in loo if v is not None),max(v for v in loo if v is not None)] if any(v is not None for v in loo) else None,forward_years=pred_years,baseline_mae=mae0,with_loss_mae=mae1,mae_improvement=mae0-mae1 if mae0 is not None else None)
def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    # Freeze exposure support before reading outcome values.
    fields,rad=get_fields(out);e,s=regional_exposure(fields,rad)
    (out/"environment_support.json").write_text(json.dumps(s,indent=2))
    print("REGIONAL_ENV_SUPPORT",json.dumps(s),flush=True)
    o,rc=outcome()
    result=[]
    for mode in ("objective_analysis","observed_weight_ge0.1"):
        for f in MULT:
            a=e[(e.mode==mode)&(e.multiplier==f)] if len(e) else pd.DataFrame(columns=["year","loss","sic","thetao","salinity"])
            d=a.merge(o,on="year",validate="one_to_one");d=d[d.resolved_n>=10]
            if len(d)<10:result.append(dict(mode=mode,multiplier=f,status="SUPPORT_HOLD",n=len(d),years=d.year.tolist()));continue
            for target in ("outcome","lower","upper"):
                result.append(dict(mode=mode,multiplier=f,status="REGIONAL_EXPLORATORY",target=target,**stats(d,target)))
    e.to_csv(out/"annual_environment.csv",index=False)
    # Only aggregate support and fitted descriptive statistics; no nest data.
    rec=dict(status="EXECUTED",anchor=ANCHOR,source=rc,results=result,limits="One region, selected explicitly two-egg clutches, objective analysis not direct observations, sparse annual forward tests. Historical snapshots not comparable to CMIP6 20-year climatologies. No causal/population or circumpolar biological validation.")
    (out/"summary.json").write_text(json.dumps(rec,indent=2,allow_nan=False))
    print("REGIONAL_BIO_RESULT",json.dumps(rec,allow_nan=False),flush=True)
if __name__=="__main__":main()
