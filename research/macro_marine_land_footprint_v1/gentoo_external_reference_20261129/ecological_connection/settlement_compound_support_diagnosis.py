"""Post-result support and influence diagnosis, not a new hypothesis test.
Replay frozen paired-year cohort and original M3 coefficients. Quantify
where nonzero compound changes occur and whether different thresholds
share the same support. Do not substitute a favorable threshold, change
outcome, or fit a new ecological model. No p-values or raw outcomes exported.
"""
import json,sys
from pathlib import Path
import numpy as np,pandas as pd
import settlement_paired_year_response as p
BASE=p.BASE+["signed_thetao"]
SCALES=(0.5,1.,2.)
def safe(v):return float(v) if np.isfinite(v) else None
def summarize(d,k,mode):
    v=d[k].to_numpy(float);nonzero=np.abs(v)>1e-12
    # One climate exposure per tile and transition-year, regardless of species.
    assert (d.groupby(["tile","year"])[k].agg(lambda x:x.max()-x.min())<1e-10).all()
    u=d.drop_duplicates(["tile","year"]).copy()
    us=u[np.abs(u[k])>1e-12]
    # FWL: residual predictor information after precisely the original M2 design.
    A,_,names,sd,w=p.matrices(d,d,BASE,mode)
    assert A is not None
    q=np.sqrt(w);x=v*q;y=d.delta_settlement.to_numpy(float)*q;Z=A*q[:,None]
    xr=x-Z@np.linalg.lstsq(Z,x,rcond=None)[0];yr=y-Z@np.linalg.lstsq(Z,y,rcond=None)[0]
    ss=float(xr@xr);assert ss>1e-20
    beta=float((xr@yr)/ss)
    fit=p.coef(d,BASE+[k],mode)
    assert fit["status"]=="EXPLORATORY"
    assert abs(beta-fit["slopes"][k])<1e-7
    # Raw concentration refers to nonzero exposure and not residualized FWL
    # values, which spread across rows after projecting out nuisance covariates.
    t=d[["tile","block","year"]].copy();t["raw_mass"]=w*v*v;t["partial_mass"]=xr*xr
    def mass(col):
        z=t.groupby(col)[["raw_mass","partial_mass"]].sum()
        return {str(i):dict(raw_fraction=safe(a/t.raw_mass.sum()),partial_fraction=safe(b/ss)) for i,(a,b) in z.iterrows()}
    omit={}
    for group in ("block","year","tile"):
        z=[]
        for g in sorted(d[group].unique()):
            sub=d[d[group]!=g].copy();r=p.coef(sub,BASE+[k],mode)
            z.append(dict(omitted=str(g),n=len(sub),nonzero_tile_years=int(sub.loc[np.abs(sub[k])>1e-12,["tile","year"]].drop_duplicates().shape[0]),status=r["status"],slope=r.get("slopes",{}).get(k)))
        a=[r["slope"] for r in z if r["slope"] is not None]
        omit[group]=dict(n=len(z),defined=len(a),negative=sum(x<0 for x in a),min=min(a) if a else None,max=max(a) if a else None,holds=[r for r in z if r["status"]!="EXPLORATORY"])
    return dict(scale=float(k.split("_")[1]),weight=mode,n_species_pairs=len(d),n_tile_year=len(u),n_nonzero_species_pairs=int(nonzero.sum()),n_nonzero_tile_year=len(us),n_nonzero_tiles=int(us.tile.nunique()),n_nonzero_blocks=int(us.block.nunique()),n_nonzero_years=int(us.year.nunique()),nonzero_by_block={str(i):int(v) for i,v in us.groupby("block").size().items()},nonzero_by_year={str(i):int(v) for i,v in us.groupby("year").size().items()},change_range=[float(v.min()),float(v.max())],coefficient_per_1pp=beta/100.,raw_and_partial_information_by_block=mass("block"),raw_and_partial_information_by_year=mass("year"),max_raw_tile_fraction=float(t.groupby("tile").raw_mass.sum().max()/t.raw_mass.sum()),omission=omit)
def main(frame,physical,previous,out):
    out.mkdir(exist_ok=True,parents=True)
    prev=json.loads((previous/"result.json").read_text())
    d,alt,r=p.panel(frame,physical)
    assert r==prev["support"],"original cohort failed replay"
    assert len(d)==89 and d.block.nunique()==6
    checks={}
    for f in SCALES:
        k=f"scale_{f}_compound_unmatched300"
        checks[str(f)]=summarize(d,k,"tile_equal")
        z=prev["primary"] if f==1 else prev["sensitivity"]["half" if f==.5 else "double"]
        assert abs(checks[str(f)]["coefficient_per_1pp"]-z["fits"]["M3"]["slopes"][k]/100.)<1e-8
    k1="scale_1.0_compound_unmatched300";k2="scale_2.0_compound_unmatched300"
    x=d[k1].to_numpy(float);y=d[k2].to_numpy(float)
    factor=float((x@y)/(x@x));err=float(np.max(np.abs(y-factor*x)))
    b=prev["sensitivity"]["half"]["cv"]["mae"]
    result=dict(status="POST_RESULT_SUPPORT_DIAGNOSIS",cohort_replay=True,n=len(d),n_tiles=int(d.tile.nunique()),n_blocks=int(d.block.nunique()),
        scales=checks,standard_double_proportionality=dict(factor=factor,max_absolute_residual=err,same_nonzero_pattern=bool(np.array_equal(np.abs(x)>1e-12,np.abs(y)>1e-12))),
        half_scale_existing_cv=dict(M0=b["M0"],M2=b["M2"],M3=b["M3"],improvement_over_M2=b["M2"]-b["M3"],improvement_over_M0=b["M0"]-b["M3"]),
        limits="Post-result identifiability diagnosis. Original primary CV hold remains; no favorable threshold promoted. FWL information shares are not independent observations or causal effects. Six adjacent blocks; provisional encoding and camera identity; no observed salinity or DJF validation.")
    (out/"result.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    print("SETTLEMENT_COMPOUND_SUPPORT_DIAGNOSIS",json.dumps(result,allow_nan=False,separators=(",",":")),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:5]))
