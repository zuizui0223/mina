"""Exploratory annual Petrel GPS radial response, not prey or fitness inference.
Frozen support run 47137857587; all roster counts must reproduce before analysis.
Only three December panels with >=5 seasons; no 8-season predictive gate met.
Fixed antecedent 1995-2014 December climatology (same era as projection), not
year-specific observed use. Environmental cells fixed across reference and
ALL nine 2015-2023 Decembers; >=16/20 valid reference months, >=80% coverage
of each annual valid domain and reference domain, >=5 near and >=20 wide.
Same OSI/EN4 native mapping as prior pilot. Primary continuous mean scaled
Chebyshev nearest environmental distance within 100 km, independent of tracks.
Annual snapshot vs climatology includes interannual variation; no trend attribution.
Physical radius displacement is secondary, conditional on analogue survival;
bounded restricted mean uses 300 km only as physical integration cap.
Outcomes median deployment Q90 and log1p Q90; fixed-12 Q90 and Q50 sensitivity.
Equal years; stage panels separate; report every panel, effect size and LOYO
direction only, no p-values, no threshold search, no validated prediction.
"""
import json,sys
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.spatial import cKDTree
from scipy.stats import spearmanr
import petrel_response_ingest as ing
import gps_climate_accessibility as ac
import gps_niche_transfer as base
import gps_sic_truncation as old
YEARS=list(range(2015,2024))
REF=list(range(1995,2015))
SCALE=np.array([10.,.25,.1])
EXPECTED={"F1":[2015,2017,2019,2020,2021,2023],
          "M1":[2015,2017,2018,2019,2021,2022,2023],
          "CR":[2019,2020,2021,2022,2023]}
def climate(out):
    months=[y*100+12 for y in REF+YEARS]
    with ThreadPoolExecutor(max_workers=6) as ex:rr=list(ex.map(old.acquire,months))
    ice={k:d for k,d,_ in rr if d is not None}
    (out/"osi_receipts.json").write_text(json.dumps([q for _,_,q in rr],indent=2))
    assert len(ice)==len(months),"missing December ice fields"
    ela,elo,en,receipt=base.load_en4(months)
    (out/"en4_receipt.json").write_text(json.dumps(receipt,indent=2))
    la,lo,_,_,fp=next(iter(ice.values()))
    assert all(x[-1]==fp for x in ice.values())
    ii=np.flatnonzero(np.isfinite(la)&np.isfinite(lo)&(la<-50)&(lo>=-180)&(lo<=360))
    rad=old.distance(*ing.ANCHOR,la[ii],lo[ii])
    ii=ii[(rad>2)&(rad<=300)]
    la,lo=la[ii],lo[ii];rad=old.distance(*ing.ANCHOR,la,lo)
    near=rad<=100
    a,b=np.meshgrid(ela,elo,indexing="ij");a,b=a.ravel(),b.ravel()
    et=cKDTree(old.xyz(a,b));_,j=et.query(old.xyz(la,lo))
    sep=old.GD.inv(lo,la,b[j],a[j])[2]/1000
    vv=[];gg=[]
    for m in months:
        _,_,sic,good,_=ice[m];d=en[m]
        v=np.column_stack([sic[ii],d["thetao"].ravel()[j],d["so"].ravel()[j]])
        w=np.column_stack([d["thetao_obs_weights"].ravel()[j],d["so_obs_weights"].ravel()[j]])
        g=good[ii]&(sep<=80)&np.isfinite(v).all(1)&(v[:,1]>=-5)&(v[:,1]<=30)&(v[:,2]>0)&(v[:,2]<=45)&np.isfinite(w).all(1)&(w>=.1).all(1)
        vv.append(v);gg.append(g)
    v=np.stack(vv);g=np.stack(gg)
    n=len(REF);baseline_mask=g[:n].sum(0)>=16
    fixed=baseline_mask&g[n:].all(0)
    coverage={}
    for label,mask in [("reference",baseline_mask)]+[(str(y),g[n+i]) for i,y in enumerate(YEARS)]:
        coverage[label]=[float((fixed&z).sum()/(mask&z).sum()) if (mask&z).sum() else 0. for z in (near,np.ones(len(rad),bool))]
    gate=bool((fixed&near).sum()>=5 and fixed.sum()>=20 and min(x for a in coverage.values() for x in a)>=.8)
    audit=dict(status="PASS" if gate else "FIXED_ENV_SUPPORT_HOLD",reference_years=REF,target_years=YEARS,n_near=int((fixed&near).sum()),n_wide=int(fixed.sum()),coverage=coverage,geometry_anchor=ing.ANCHOR)
    if not gate:return audit,{}
    # Each reference grid cell averaged over its valid months; same spatial
    # cells in every annual comparison. Reference climatology is not a single year.
    r=rad[fixed];near=r<=100
    x=np.nanmean(np.where(g[:n,fixed,None],v[:n,fixed],np.nan),axis=0)
    data={}
    for i,y in enumerate(YEARS):
        data[y]=exposure(x,v[n+i,fixed],r)
    return audit,data
def exposure(x,z,r):
    near=r<=100;q=x[near]
    dloc=cKDTree(z[near]/SCALE).query(q/SCALE,p=np.inf)[0]
    dwide=cKDTree(z/SCALE).query(q/SCALE,p=np.inf)[0]
    row=dict(local_mismatch=float(dloc.mean()),wide_mismatch=float(dwide.mean()),
             local_spatial_penalty=float(np.mean(dloc-dwide)),
             signed_local_change=(z[near].mean(0)-q.mean(0)).tolist(),
             analogue={})
    for f in (.5,1.,2.):
        d0=ac.minradius(q,x,r,f);d1=ac.minradius(q,z,r,f)
        assert np.isfinite(d0).all() and (d0<=100+1e-8).all()
        finite=np.isfinite(d1)
        row["analogue"][str(f)]=dict(local_loss=float(np.mean(d1>100)),
           missing_wide=float(np.mean(~finite)),matched_wide=float(np.mean(finite)),
           conditional_shift=float(np.mean(d1[finite]-d0[finite])) if finite.any() else None,
           restricted_shift=float(np.mean(np.minimum(d1,300)-d0)))
    return row
def effect(x,y):
    x=np.asarray(x,float);y=np.asarray(y,float);n=len(x)
    def slope(a,b):
        if np.ptp(a)<1e-12:return None
        return float(np.sum((a-a.mean())*(b-b.mean()))/np.sum((a-a.mean())**2))
    if n<5 or np.ptp(x)<1e-12 or np.ptp(y)<1e-12:return dict(status="UNIDENTIFIABLE",n=n)
    z=slope(x,y);loo=[slope(np.delete(x,i),np.delete(y,i)) for i in range(n)]
    valid=[v for v in loo if v is not None]
    return dict(status="EXPLORATORY",n=n,slope=z,rho=float(spearmanr(x,y).statistic),
                loo_min=min(valid) if valid else None,loo_max=max(valid) if valid else None,
                loo_defined=len(valid),loo_same_sign=sum(np.sign(v)==np.sign(z) for v in valid),
                exposure_min=float(x.min()),exposure_max=float(x.max()))
def summaries(good):
    rows=defaultdict(list)
    for t in good:
        if 12 in t["behavior"]:rows[(t["year"],t["stage"])].append(t["behavior"][12])
    out={}
    for k,rs in rows.items():
        a=np.asarray([r["q90"] for r in rs])
        out[k]=dict(n=len(rs),q90=float(np.median(a)),log_q90=float(np.median(np.log1p(a))),
                    fixed12_q90=float(np.median([r["fixed12_q90"] for r in rs])),
                    log_fixed12=float(np.median(np.log1p([r["fixed12_q90"] for r in rs]))),
                    q50=float(np.median([r["q50"] for r in rs])),
                    log_q50=float(np.median(np.log1p([r["q50"] for r in rs]))),
                    hourly_count=float(np.median([r["n"] for r in rs])))
    return out
def selftest():
    r=np.array([10.,60.,160.,250.]);x=np.array([[0.,0.,0.],[30.,0.,0.],[60.,0.,0.],[90.,0.,0.]])
    z=exposure(x,x,r);assert z["local_mismatch"]==0 and z["analogue"]["1.0"]["local_loss"]==0
    z=exposure(x,x+np.array([0.,.5,0.]),r);assert z["local_mismatch"]==2 and z["analogue"]["1.0"]["missing_wide"]==1
    assert effect([1,2,3,4,5],[2,4,6,8,10])["loo_same_sign"]==5
    assert effect([1]*5,[1,2,3,4,5])["status"]=="UNIDENTIFIABLE"
def main(out):
    selftest();out.mkdir(exist_ok=True,parents=True)
    support,good=ing.main()
    assert support["n_source_files"]==307 and support["n_verified"]==307
    assert support["n_raw_members"]==457 and support["n_selected"]==431 and len(good)==321
    assert support["rejections"]=={"ambiguous_exact_bytes":6,"known_wrong_folder_copy":20,"endpoint gate":82,"unknown layout":3,"ambiguous or mismatched calendar":23,"few GPS positions":2,"canonical_duplicate":0}
    eligible={p["stage"]:p["years"] for p in support["panel_years"] if p["month"]==12 and p["exploratory_gate"]}
    assert eligible==EXPECTED,eligible
    behavior=summaries(good)
    for r in support["monthly_support"]:
        if r["month"]==12:assert behavior[(r["year"],r["stage"])]["n"]==r["n_candidate_tracks"]
    print("PETREL_ROSTER_REPLAY_PASS",json.dumps(eligible),flush=True)
    audit,env=climate(out)
    print("PETREL_CLIMATE_SUPPORT",json.dumps(audit),flush=True)
    result=dict(status=audit["status"],support=support,climate_audit=audit,panels={})
    if env:
        result["environment"]=env
        for stage,ys in EXPECTED.items():
            b=[behavior[(y,stage)] for y in ys];e=[env[y] for y in ys]
            x={"local_mismatch":[z["local_mismatch"] for z in e],
               "wide_mismatch":[z["wide_mismatch"] for z in e],
               "spatial_penalty":[z["local_spatial_penalty"] for z in e],
               "local_loss":[z["analogue"]["1.0"]["local_loss"] for z in e],
               "restricted_shift":[z["analogue"]["1.0"]["restricted_shift"] for z in e]}
            for i,k in enumerate(("sic","thetao","salinity")):x[k]=[z["signed_local_change"][i] for z in e]
            fits={k:effect(v,[z["log_q90"] for z in b]) for k,v in x.items()}
            sens={k:effect(x["local_mismatch"],[z[k] for z in b]) for k in ("log_fixed12","log_q50","hourly_count")}
            result["panels"][stage]=dict(years=ys,annual_behavior=b,primary=fits["local_mismatch"],secondary={k:v for k,v in fits.items() if k!="local_mismatch"},sensitivity=sens)
        result["status"]="EXPLORATORY_ONLY"
    result["limits"]="One site; 5-7 years per stage; 9 distinct years overall. Annual environment not independent between stages. No stage-by-climate test, p-values, future habitat or biological validation. Clock timezone and unique bird identity unconfirmed. Continuous climate-space mismatch is not travel distance. No raw trajectories exported."
    (out/"petrel_longterm_response.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    print("PETREL_LONGTERM_RESPONSE",json.dumps(result,allow_nan=False),flush=True)
if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--selftest":selftest();print("SELFTEST_PASS")
    else:main(Path("out_response"))
