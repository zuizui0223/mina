"""Outcome-blind three-axis summer marine-use feasibility and within-ring comparison.
Primary: exact previous GPS/SSM inclusion, DJF, nearest native OSI cell <=25km,
then nearest EN4 1-degree grid centre to that cell <=80km (no nearest wet rescue).
EN4 uppermost layer <=10 m, potential temperature not skin SST, practical salinity.
Primary all jointly valid cells; sensitivity both EN4 observation weights >=0.1.
No biological inference if sparse observed support; no suitability/forecast claim.
Availability: equal-area valid OSI centres within 300km of anchor, same 50km
distance bin and month, >=3 eligible cells. All used positions beyond 300km
reported, not silently discarded. Require >=5 used fixes and >=80% joint validity
per deployment-month; equal months then deployments. Compare used minus
distance-matched available environment; no p-values or outcome-selected groups.
Cross-region model postponed until actual support and source correspondence known.
"""
import json, sys, hashlib, traceback, zipfile, io, urllib.request
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
import xarray as xr
import icechunk
import gps_sic_truncation as old
from scipy.optimize import minimize
from scipy.special import logsumexp
KEYS=["thetao","so","thetao_obs_weights","so_obs_weights","thetao_uncertainty","so_uncertainty"]
ENDPOINT="https://noc-msm-o.s3-ext.jc.rl.ac.uk"
BUCKET="en4.2.2"
PREFIX="en4.2.2_analysis_g10_monthly"
def hasharr(a):return hashlib.sha256(np.ascontiguousarray(a,dtype="<f8").tobytes()).hexdigest()
def load_en4(months):
    store=icechunk.s3_storage(bucket=BUCKET,prefix=PREFIX,region="us-east-1",endpoint_url=ENDPOINT,anonymous=True,force_path_style=True)
    repo=icechunk.Repository.open(store)
    sess=repo.readonly_session(snapshot_id="H814RNXYPFAQAESQAH00")
    ds=xr.open_zarr(sess.store,consolidated=False,chunks=None)
    assert all(k in ds for k in KEYS),list(ds)
    depth=float(ds.depth.values[0]);assert 0<=depth<=10,depth
    la=ds.latitude.values;lo=ds.longitude.values
    assert np.allclose(np.diff(la),1) and np.allclose(np.diff(lo),1)
    y=pd.DatetimeIndex(ds.time.values);labels=y.year*100+y.month
    ix=[int(np.flatnonzero(labels==k)[0]) for k in months]
    assert all((labels==k).sum()==1 for k in months)
    ilat=np.flatnonzero((la>=-83)&(la<=-45))
    # Load one time slice at a time, surface only. All southern longitudes.
    out={}; receipt=dict(endpoint=ENDPOINT,bucket=BUCKET,prefix=PREFIX,snapshot=str(sess.snapshot_id),depth_m=depth,units={k:str(ds[k].attrs.get("units")) for k in KEYS},dims={k:list(ds[k].dims) for k in KEYS},grid_sha256=hasharr(np.r_[la[ilat],lo]),months=[])
    print("EN4_META",json.dumps(receipt),flush=True)
    for k,i in zip(months,ix):
        arrays={}
        for v in KEYS:
            a=ds[v].isel(time=i,depth=0,latitude=ilat).transpose("latitude","longitude").values.astype(float)
            if v=="thetao":
                u=str(ds[v].attrs.get("units","")).lower()
                if u in ("k","kelvin"):a-=273.15
                else:assert u in ("degc","degree_celsius","degrees_celsius","degree_c","degrees_c","celsius","°c","c"),u
            if v=="so":assert str(ds[v].attrs.get("units","")).lower() in ("1","psu","0.001","g kg-1","g/kg","1e-3","practical_salinity_unit"),ds[v].attrs
            arrays[v]=a
        out[k]=arrays
        receipt["months"].append(dict(month=k,hashes={v:hasharr(a) for v,a in arrays.items()}))
        print("EN4_MONTH",k,flush=True)
    return la[ilat],lo,out,receipt
def main():
    root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
    a,aa=old.read_bas(root/"bas");b,bb=old.read_raatd(root/"raatd");records=a+b
    months=sorted({int(k) for x in records for k in x[-1].month.unique()})
    print("PRE_ENV_SUPPORT",json.dumps(dict(BAS=aa,RAATD=bb,months=months,n=len(records))),flush=True)
    with ThreadPoolExecutor(max_workers=6) as ex:r=list(ex.map(old.acquire,months))
    ice={k:d for k,d,_ in r if d is not None}; assert len(ice)==len(months)
    (out/"osi_receipts.json").write_text(json.dumps([q for _,_,q in r],indent=2))
    elat,elon,en,receipt=load_en4(months)
    (out/"en4_receipt.json").write_text(json.dumps(receipt,indent=2))
    la,lo,_,_,fp=next(iter(ice.values()));assert all(x[-1]==fp for x in ice.values())
    ids=np.flatnonzero(np.isfinite(la)&np.isfinite(lo)&(la<-50)&(lo>=-180)&(lo<=360))
    tree=cKDTree(old.xyz(la[ids],lo[ids]))
    ela,elo=np.meshgrid(elat,elon,indexing="ij");ela=ela.ravel();elo=elo.ravel()
    et=cKDTree(old.xyz(ela,elo));_,j=et.query(old.xyz(la[ids],lo[ids]))
    sep=old.GD.inv(lo[ids],la[ids],elo[j],ela[j])[2]/1000
    grid={}
    for month in months:
        _,_,sic,good,_=ice[month];d=en[month]
        v=np.column_stack([sic[ids],d["thetao"].ravel()[j],d["so"].ravel()[j],d["thetao_obs_weights"].ravel()[j],d["so_obs_weights"].ravel()[j],d["thetao_uncertainty"].ravel()[j],d["so_uncertainty"].ravel()[j]])
        valid=good[ids]&(sep<=80)&np.isfinite(v[:,:3]).all(1)&(v[:,1]>=-5)&(v[:,1]<=30)&(v[:,2]>0)&(v[:,2]<=45)
        observed=valid&np.isfinite(v[:,3:5]).all(1)&(v[:,3:5]>=.1).all(1)
        grid[month]=(v,valid,observed)
    rows=[]; rejected=Counter(); choices=[]
    for src,sp,site,stage,yr,dep,anchor,kind,d in records:
        group=(src,sp,site,stage,yr)
        c=np.asarray(tree.query_ball_point(old.xyz([anchor[0]],[anchor[1]])[0],2*np.sin(320/6371.0088/2)),int)
        cr=old.distance(*anchor,la[ids[c]],lo[ids[c]])
        keep=(cr>2)&(cr<=300);c=c[keep];cr=cr[keep]
        rb=np.minimum((cr//50).astype(int),5)
        for month,z in d.groupby("month"):
            _,ix=tree.query(old.xyz(z.lat,z.lon));dd=old.GD.inv(z.lon.to_numpy(),z.lat.to_numpy(),lo[ids[ix]],la[ids[ix]])[2]/1000
            vals,g,h=grid[month];r=z.r.to_numpy();domain=r<=300
            basic=(dd<=25)&np.isfinite(dd)&domain
            # Ring by mapped cell centre distance so use and availability share exactly the same cell domain.
            ur=old.distance(*anchor,la[ids[ix]],lo[ids[ix]])
            basic&=(ur>2)&(ur<=300)
            ring=np.minimum((ur//50).astype(int),5)
            jv=basic&g[ix];ov=basic&h[ix]
            for mode,valid,mask in [("all",jv,g),("observed_weight_ge0.1",ov,h)]:
                rec=dict(source=src,species=sp,site=site,stage=stage,season=yr,dep=dep,month=int(month),mode=mode,
                         n_fixes=len(z),outside300=float((~domain).mean()),joint_fraction=float(jv.mean()),observed_fraction=float(ov.mean()))
                if valid.sum()<5 or valid.mean()<.8:
                    rejected[(*group,mode,"joint_support")]+=1;rows.append(rec);continue
                use=[];avail=[];n=0; rings=[]
                for k in range(6):
                    u=ix[valid&(ring==k)]
                    av=c[(rb==k)&mask[c]]
                    if len(u)==0:continue
                    if len(av)<3:continue
                    use.append(vals[u].sum(axis=0));avail.append(vals[av].mean(axis=0)*len(u));n+=len(u)
                    if mode=="observed_weight_ge0.1":
                        assert np.isin(u,av).all()
                        idx,ct=np.unique(u,return_counts=True)
                        rings.append((vals[av,:3].copy(),vals[idx,:3].copy(),ct.astype(float)))
                if n<5 or n/len(z)<.8:
                    rejected[(*group,mode,"ring_support")]+=1;rows.append(rec);continue
                u=np.sum(use,axis=0)/n;v=np.sum(avail,axis=0)/n
                rec.update(n_matched=n)
                if mode=="observed_weight_ge0.1":
                    choices.append(dict(source=src,species=sp,site=site,stage=stage,season=int(yr),dep=dep,month=int(month),rings=rings,n=n))
                for i,k in enumerate(["sic","thetao","so","thetao_weight","so_weight","thetao_unc","so_unc"]):
                    rec["used_"+k]=float(u[i]);rec["available_"+k]=float(v[i]);rec["difference_"+k]=float(u[i]-v[i])
                rows.append(rec)
    result=validate(choices)
    (out/"transfer.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    print("NICHE_TRANSFER",json.dumps(result,allow_nan=False),flush=True)
    df=pd.DataFrame(rows)
    labels=["source","species","site","stage","mode"]
    base=["outside300","joint_fraction","observed_fraction"]
    outcome=[k for k in df if k.startswith(("used_","available_","difference_"))]
    summaries=[]
    for year in (True,False):
        groupkeys=labels+(["season"] if year else [])
        for name,z in df.groupby(groupkeys):
            cols=base+outcome
            dd=z.groupby("dep")[cols].mean()
            eligible=z[z.n_matched.notna()] if "n_matched" in z else z.iloc[0:0]
            q=dict(zip(groupkeys,name));q["n_total_deployments"]=int(len(dd));q["n_matched_deployments"]=int(eligible.dep.nunique());q["n_matched_months"]=int(len(eligible))
            q["n_matched_seasons"]=int(eligible.season.nunique())
            for k in cols:
                q[k]=float(dd[k].mean()) if dd[k].notna().any() else None
            summaries.append(q)
    result=dict(status="EXECUTED",source_support=dict(BAS=aa,RAATD=bb),n_months=len(months),n_tracks=len(records),groups=summaries,rejections=[dict(group=list(k),n=v) for k,v in sorted(rejected.items())],limits="Near-surface 5m potential T and practical salinity from 1deg EN4 objective fields; monthly 25km ice; no instantaneous foraging or tolerances. Distance-matched availability within 300km, not all accessible environments. Low observation weights indicate background influence; threshold sensitivity is descriptive. No fitted SDM or future projection.")
    def convert(x):
        if isinstance(x,np.generic):return x.item()
        raise TypeError(type(x))
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False,default=convert))
    print("THREE_AXIS_RESULT",json.dumps(result,allow_nan=False,default=convert),flush=True)

# Pre-outcome model protocol for this transfer test (descriptive aggregate pilot
# was already read). Same observation-support, distance-ring and matching gates.
# Conditional log probability of used cells relative to uniform availability.
# Linear primary; fixed additive quadratic secondary (not a search for best model).
# Equal site, then season, deployment, month weights; rings weighted by used count.
# Fold definitions use only support. No fit or prediction using held data.
# Geographic ADPE: >=5 deployments per site, >=3 sites; all folds must gain >0
# and >=80% held used positions inside training available marginal range.
# Geographic holdout confounds source/stage; even passing is only provisional.
# Temporal: separate site/species/stage, >=3 deployments each eligible year,
# >=2 years, training >=5, test >=3; report every eligible fold. No global claim.
# No hyperparameter tuning or p-value; baseline ring-uniform is exact.
# The full test-domain loss is diagnostic even for extrapolation, not a
# suitable prediction. Future projections barred without stronger replication.
def weighted_rings(recs):
    sites=defaultdict(list)
    for r in recs:sites[r["site"]].append(r)
    out=[]
    for site,rr in sites.items():
        ys=defaultdict(list)
        for r in rr:ys[r["season"]].append(r)
        for y,ry in ys.items():
            deps=defaultdict(list)
            for r in ry:deps[(r["source"],r["dep"])].append(r)
            for dep,rd in deps.items():
                for r in rd:
                    for av,u,ct in r["rings"]:
                        w=ct.sum()/r["n"]/len(rd)/len(deps)/len(ys)/len(sites)
                        out.append((av,u,ct/ct.sum(),float(w)))
    assert abs(sum(r[3] for r in out)-1)<1e-8
    return out
def depcount(r):return len({(x["source"],x["dep"]) for x in r})
def fit_eval(train,test,quad):
    tr=weighted_rings(train);te=weighted_rings(test)
    mu=sum(w*a.mean(0) for a,u,c,w in tr)
    sd=np.sqrt(np.maximum(0,sum(w*((a-mu)**2).mean(0) for a,u,c,w in tr)))
    sd=np.maximum(sd,[5.,.15,.05])
    def X(a):
        x=(a-mu)/sd
        return np.column_stack([x,x*x]) if quad else x
    def prepare(rs):
        return [(X(a),c@X(u),w) for a,u,c,w in rs]
    tt=prepare(tr);vv=prepare(te)
    def objective(b,rs,ridge):
        loss=ridge/2*np.dot(b,b);grad=ridge*b.copy()
        for a,u,w in rs:
            l=a@b;z=logsumexp(l)
            loss+=w*(z-np.log(len(a))-u@b)
            grad+=w*(np.exp(l-z)@a-u)
        return loss,grad
    n=6 if quad else 3
    opt=minimize(lambda b:objective(b,tt,.05),np.zeros(n),jac=True,method="L-BFGS-B",options={"maxiter":500,"ftol":1e-11,"gtol":1e-7})
    assert opt.success,str(opt.message)
    b=opt.x
    lo=np.min(np.concatenate([a for a,u,c,w in tr]),0)
    hi=np.max(np.concatenate([a for a,u,c,w in tr]),0)
    envelope=sum(w*float(c@((u>=lo-1e-9)&(u<=hi+1e-9)).all(1)) for a,u,c,w in te)
    return dict(gain_nats_per_fix=float(-objective(b,vv,0)[0]),train_gain=float(-objective(b,tt,0)[0]),test_used_in_train_marginal_envelope=float(envelope),beta=b.tolist(),train_center=mu.tolist(),train_scale=sd.tolist(),train_available_min=lo.tolist(),train_available_max=hi.tolist())
def validate(choices):
    folds=[];support=[]
    for name,rs in [("ADPE_geographic",[x for x in choices if x["species"]=="ADPE"])]:
        sites=sorted({x["site"] for x in rs})
        sites=[s for s in sites if depcount([x for x in rs if x["site"]==s])>=5]
        support.append(dict(panel=name,eligible_sites=sites,n=len(sites),site_counts={s:depcount([x for x in rs if x["site"]==s]) for s in sites}))
        if len(sites)>=3:
            for s in sites:
                train=[x for x in rs if x["site"] in sites and x["site"]!=s];test=[x for x in rs if x["site"]==s]
                folds.append(dict(panel=name,held=s,train_n=depcount(train),test_n=depcount(test),linear=fit_eval(train,test,False),quadratic=fit_eval(train,test,True)))
    panels=defaultdict(list)
    for r in choices:panels[(r["site"],r["species"],r["stage"])].append(r)
    for key,rs in sorted(panels.items()):
        ys=sorted({r["season"] for r in rs})
        counts={y:depcount([r for r in rs if r["season"]==y]) for y in ys}
        eligible=[y for y in ys if counts[y]>=3]
        name="|".join(key)
        support.append(dict(panel=name,season_counts=counts,eligible_seasons=eligible))
        if len(eligible)<2:continue
        for y in eligible:
            train=[x for x in rs if x["season"] in eligible and x["season"]!=y];test=[x for x in rs if x["season"]==y]
            if depcount(train)<5:
                folds.append(dict(panel=name,held=y,train_n=depcount(train),test_n=depcount(test),status="TRAIN_SUPPORT_FAIL"));continue
            folds.append(dict(panel=name,held=y,train_n=depcount(train),test_n=depcount(test),linear=fit_eval(train,test,False),quadratic=fit_eval(train,test,True)))
    geo=[x for x in folds if x["panel"]=="ADPE_geographic"]
    gate=len(geo)>=3 and all(x["linear"]["gain_nats_per_fix"]>0 and x["linear"]["test_used_in_train_marginal_envelope"]>=.8 for x in geo)
    return dict(status="EXECUTED",support=support,folds=folds,geographic_primary_gate=gate,limits="Exploratory conditional within-ring choice model; source/stage confounding and only 3 candidate sites. Equal site/season/deployment/month weighting. Marginal range is necessary not sufficient for multivariate support. No inference of future habitat, abundance, or foraging. No raw positions exported.")

if __name__=="__main__":main()
