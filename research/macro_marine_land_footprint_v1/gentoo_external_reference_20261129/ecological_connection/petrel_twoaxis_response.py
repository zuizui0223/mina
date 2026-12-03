"""Separate two-axis (SIC and potential temperature) historical response.
Frozen after the physical mask diagnosis demonstrated full temperature support
and missing historical salinity support, before reading any response effects.
Do not substitute this for the failed original three-axis observational test.
Identical dates, geometry, thresholds (10 pp SIC, .25 C T), GPS roster,
common-support gate, stage/season summaries and LOYO diagnostics.
Temperature support no longer depends on salinity validity.
This is a bounded secondary estimand, not a model-selection exercise.
"""
import json,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.spatial import cKDTree
import petrel_longterm_response as r
import petrel_longterm_response_repaired as osi
import petrel_longterm_response_nsidc as nsidc
def count(mask,near):
    return [int((mask&near).sum()),int(mask.sum())]
def audit_mask(g,near):
    n=len(r.REF)
    ref=g[:n].sum(0)>=16
    target=g[n:].all(0)
    fixed=ref&target
    cov={}
    for label,mask in [("reference",ref)]+[(str(y),g[n+i]) for i,y in enumerate(r.YEARS)]:
        cov[label]=[float((fixed&z).sum()/(mask&z).sum()) if (mask&z).sum() else 0. for z in (near,np.ones(len(near),bool))]
    pass_gate=bool((fixed&near).sum()>=5 and fixed.sum()>=20 and min(x for v in cov.values() for x in v)>=.8)
    audit=dict(ref_counts=count(ref,near),all_target_counts=count(target,near),fixed_counts=count(fixed,near),
               reference_by_year={str(y):count(g[i],near) for i,y in enumerate(r.REF)},
               target_by_year={str(y):count(g[n+i],near) for i,y in enumerate(r.YEARS)},
               coverage=cov,gate=pass_gate)
    return audit,fixed
def exposure2(x,z,radius):
    scale=np.array([10.,.25])
    near=radius<=100
    q=x[near]
    dloc=cKDTree(z[near]/scale).query(q/scale,p=np.inf)[0]
    dwide=cKDTree(z/scale).query(q/scale,p=np.inf)[0]
    def minradius(v,f):
        hits=cKDTree(v/scale).query_ball_point(q/scale,r=f+1e-10,p=np.inf)
        return np.array([radius[h].min() if len(h) else np.inf for h in hits])
    row=dict(local_mismatch=float(dloc.mean()),wide_mismatch=float(dwide.mean()),
             local_spatial_penalty=float(np.mean(dloc-dwide)),
             signed_local_change=(z[near].mean(0)-q.mean(0)).tolist(),analogue={})
    for f in (.5,1.,2.):
        d0=minradius(x,f);d1=minradius(z,f)
        assert np.isfinite(d0).all() and (d0<=100+1e-8).all()
        finite=np.isfinite(d1)
        row["analogue"][str(f)]=dict(local_loss=float(np.mean(d1>100)),
            missing_wide=float(np.mean(~finite)),matched_wide=float(np.mean(finite)),
            conditional_shift=float(np.mean(d1[finite]-d0[finite])) if finite.any() else None,
            restricted_shift=float(np.mean(np.minimum(d1,300)-d0)))
    return row
def selftest():
    x=np.array([[0.,0.],[30.,0.],[60.,0.],[90.,0.]])
    rr=np.array([10.,60.,160.,250.])
    z=exposure2(x,x,rr);assert z["local_mismatch"]==0 and z["analogue"]["1.0"]["local_loss"]==0
    z=exposure2(x,x+np.array([0.,.5]),rr);assert z["local_mismatch"]==2 and z["analogue"]["1.0"]["missing_wide"]==1
def run(out):
    selftest()
    out.mkdir(exist_ok=True,parents=True)
    months=[y*100+12 for y in r.REF+r.YEARS]
    with ThreadPoolExecutor(max_workers=6) as ex:rr=list(ex.map(r.old.acquire,months))
    ice={k:d for k,d,_ in rr if d is not None}
    (out/"osi_receipts.json").write_text(json.dumps([q for _,_,q in rr],indent=2))
    assert len(ice)==len(months),"missing ice"
    ela,elo,en,receipt=r.base.load_en4(months)
    (out/"en4_receipt.json").write_text(json.dumps(receipt,indent=2))
    la,lo,_,_,fp=next(iter(ice.values()))
    assert all(x[-1]==fp for x in ice.values())
    ii=np.flatnonzero(np.isfinite(la)&np.isfinite(lo)&(la<-50)&(lo>=-180)&(lo<=360))
    rad=r.old.distance(*r.ing.ANCHOR,la[ii],lo[ii])
    ii=ii[(rad>2)&(rad<=300)]
    la,lo=la[ii],lo[ii];rad=r.old.distance(*r.ing.ANCHOR,la,lo);near=rad<=100
    a,b=np.meshgrid(ela,elo,indexing="ij");a=a.ravel();b=b.ravel()
    _,j=cKDTree(r.old.xyz(a,b)).query(r.old.xyz(la,lo))
    sep=r.old.GD.inv(lo,la,b[j],a[j])[2]/1000
    vv=[];masks={k:[] for k in ("ice_only","ice_en4_all_valid","temperature_observed","salinity_observed","both_observed","ice_temperature")}
    for m in months:
        _,_,sic,good,_=ice[m];d=en[m]
        v=np.column_stack([sic[ii],d["thetao"].ravel()[j],d["so"].ravel()[j]])
        w=np.column_stack([d["thetao_obs_weights"].ravel()[j],d["so_obs_weights"].ravel()[j]])
        gi=good[ii]&np.isfinite(v[:,0])&(v[:,0]>=0)&(v[:,0]<=100)
        ga=gi&(sep<=80)&np.isfinite(v).all(1)&(v[:,1]>=-5)&(v[:,1]<=30)&(v[:,2]>0)&(v[:,2]<=45)
        gt=np.isfinite(w[:,0])&(w[:,0]>=.1)
        gs=np.isfinite(w[:,1])&(w[:,1]>=.1)
        masks["ice_only"].append(gi);masks["ice_en4_all_valid"].append(ga)
        masks["temperature_observed"].append(ga & gt);masks["salinity_observed"].append(ga & gs)
        masks["ice_temperature"].append(gi & (sep<=80) & np.isfinite(v[:,1]) & (v[:,1]>=-5) & (v[:,1]<=30) & gt)
        masks["both_observed"].append(ga & gt & gs)
        vv.append(v)
    v=np.stack(vv);masks={k:np.stack(x) for k,x in masks.items()}
    audits={};fixed={}
    for k,g in masks.items():audits[k],fixed[k]=audit_mask(g,near)
    # Exact primary gate replay: these counts were independently read from the original result.
    primary=audits["both_observed"]
    expected=[0,16] if sys.argv[1]=="osi" else [0,21]
    assert primary["fixed_counts"]==expected and not primary["gate"],primary
    result=dict(product=sys.argv[1],status="PRIMARY_OBSERVATIONAL_HOLD",geometry_count=count(np.ones(len(rad),bool),near),support=audits,
                panels={},annual_environment={},
                limits="Single colony; 5-7 years per stage. Two-axis observed-support sensitivity excludes salinity by physical feasibility, not response magnitude. EN4 is objective analysis even where observational weight passes. No p-values or geographic/future-impact inference.")
    (out/"petrel_twoaxis_support.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    print("PETREL_TWOAXIS_SUPPORT",json.dumps({k:v for k,v in result.items() if k not in ("panels","annual_environment")}),flush=True)
    n=len(r.REF)
    for k in ("ice_temperature",):
        if not audits[k]["gate"]:continue
        f=fixed[k];g=masks[k];rrad=rad[f]
        x=np.nanmean(np.where(g[:n,f,None],v[:n,f,:2],np.nan),axis=0)
        env={y:exposure2(x,v[n+i,f,:2],rrad) for i,y in enumerate(r.YEARS)}
        result["annual_environment"][k]=env
    if result["annual_environment"]:
        support,good=r.ing.main()
        assert support["n_source_files"]==307 and support["n_verified"]==307
        assert support["n_raw_members"]==457 and support["n_selected"]==431 and len(good)==321
        assert support["rejections"]=={"ambiguous_exact_bytes":6,"known_wrong_folder_copy":20,"endpoint gate":82,"unknown layout":3,"ambiguous or mismatched calendar":23,"few GPS positions":2,"canonical_duplicate":0}
        eligible={p["stage"]:p["years"] for p in support["panel_years"] if p["month"]==12 and p["exploratory_gate"]}
        assert eligible==r.EXPECTED
        behavior=r.summaries(good)
        for row in support["monthly_support"]:
            if row["month"]==12:assert behavior[(row["year"],row["stage"])]["n"]==row["n_candidate_tracks"]
        for k,env in result["annual_environment"].items():
            result["panels"][k]={}
            for stage,ys in r.EXPECTED.items():
                b=[behavior[(y,stage)] for y in ys];e=[env[y] for y in ys]
                if k=="ice_only":pred={"signed_local_sic":[z["signed_local_sic"] for z in e]};primary_name="signed_local_sic"
                else:
                    pred={"local_mismatch":[z["local_mismatch"] for z in e],"wide_mismatch":[z["wide_mismatch"] for z in e],
                          "spatial_penalty":[z["local_spatial_penalty"] for z in e],"local_loss":[z["analogue"]["1.0"]["local_loss"] for z in e],
                          "restricted_shift":[z["analogue"]["1.0"]["restricted_shift"] for z in e]}
                    for i,q in enumerate(("sic","thetao")):pred[q]=[z["signed_local_change"][i] for z in e]
                    primary_name="local_mismatch"
                result["panels"][k][stage]=dict(years=ys,behavior=b,primary_name=primary_name,
                     effects={q:r.effect(x,[z["log_q90"] for z in b]) for q,x in pred.items()},
                     sensitivity={q:r.effect(pred[primary_name],[z[q] for z in b]) for q in ("log_fixed12","log_q50","hourly_count")})
    # Serialization-only repair: effect() counts NumPy booleans using sum,
    # yielding np.int64. Preserve numeric values and reject non-finite results.
    def json_scalar(value):
        if isinstance(value,np.generic):return value.item()
        raise TypeError(type(value).__name__)
    (out/"petrel_twoaxis_response.json").write_text(json.dumps(result,indent=2,allow_nan=False,default=json_scalar))
    print("PETREL_TWOAXIS_RESPONSE",json.dumps(dict(product=result["product"],status=result["status"],panels=result["panels"],annual_environment=result["annual_environment"]),allow_nan=False,default=json_scalar),flush=True)
if __name__=="__main__":
    assert len(sys.argv)==2 and sys.argv[1] in ("osi","nsidc")
    # Both source adapters validate original bytes before dispatch to this function.
    r.main=run
    (osi if sys.argv[1]=="osi" else nsidc).main()
