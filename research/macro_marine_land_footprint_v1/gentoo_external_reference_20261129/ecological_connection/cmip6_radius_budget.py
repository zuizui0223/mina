"""Exact fixed-query radius curves. No fitted niche, path, or abundance forecast."""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT
RADII=(25.,25.825,50.,63.928,99.287,100.,150.,300.,500.,1000.)
SCENARIOS=(("historical_split","2005-2014","early","late"),("ssp245","2041-2060","past","ssp245_2041-2060"),("ssp585","2041-2060","past","ssp585_2041-2060"),("ssp245","2081-2100","past","ssp245_2081-2100"),("ssp585","2081-2100","past","ssp585_2081-2100"))
def minrad(q,z,r,f):
    u,inv=np.unique(z,axis=0,return_inverse=True)
    nearest=np.full(len(u),np.inf)
    np.minimum.at(nearest,inv,r)
    hits=cKDTree(u/SCALE).query_ball_point(q/SCALE,r=f+1e-10,p=np.inf)
    return np.array([nearest[h].min() if len(h) else np.inf for h in hits])
def partition(d0,d1,R,C):
    assert len(d0)==len(d1) and R<=C
    base=d0<=R; local=d1<=R
    if not base.any():return float(local.mean()),0.,np.nan,np.nan,np.nan
    lost=float((~local[base]).mean())
    recover=float(((d1[base]>R)&(d1[base]<=C)).mean())
    no=float((d1[base]>C).mean())
    assert abs(lost-recover-no)<1e-12
    return float(local.mean()),float(base.mean()),lost,recover,no
def selftest():
    d0=np.array([10,20,30,40]);d1=np.array([10,80,400,np.inf])
    assert np.allclose(partition(d0,d1,50,1000),[.25,1,.75,.5,.25])
    assert np.allclose(partition(d0,d1,50,300),[.25,1,.75,.25,.5])
    assert np.isnan(partition(d0,d1,5,300)[2])
def main(root,roster,models,out,cap,cutoff=100.,expected=27,previous=None):
    selftest();out.mkdir(exist_ok=True,parents=True)
    f,b=native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    c=pd.read_csv(roster/"common_support.csv")
    b=b.merge(c[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108
    frozen=json.loads((roster/"roster.json").read_text());data={};inst={};geo=None;valid=[]
    for p in sorted(models.iterdir()):
        if not p.is_dir():continue
        rec=json.loads((p/"receipt.json").read_text());m=rec["model"]
        assert rec["status"]=="EXECUTED" and m not in data and m in frozen["sets"]["expanded"]
        if cap>300:assert (p/"radius_replay.json").exists()
        with np.load(p/"offshore_fields.npz",allow_pickle=False) as x:a={k:x[k] for k in x.files}
        if geo is None:geo={k:a[k] for k in ("sample_id","lat","lon")}
        else:assert all(np.array_equal(geo[k],a[k]) for k in geo)
        for k in ("past","early","late","ssp245_2041-2060","ssp245_2081-2100","ssp585_2041-2060","ssp585_2081-2100"):
            assert a[k].shape==(3,len(a["valid"]),3)
            assert np.isfinite(a[k][:,a["valid"]]).all()
        data[m]=a;inst[m]=rec["institution"];valid.append(a["valid"]&(a["mapping_km"]<=cutoff))
    assert len(data)==expected
    if expected==27:assert set(data)==set(frozen["sets"]["expanded"])
    la,lo=geo["lat"],geo["lon"];tree=cKDTree(native.xyz(la,lo));common=np.logical_and.reduce(valid)
    rows=[];support=[];replay=[]
    radii=[R for R in RADII if R<=cap]
    for t in b.itertuples():
        k=np.asarray(tree.query_ball_point(native.xyz([t.lat],[t.lon])[0],2*np.sin((cap+30)/6371.0088/2)),int)
        d=geo_radius(t.lat,t.lon,la[k],lo[k]);g=(d>2)&(d<=cap);k,d=k[g],d[g]
        near=d<=100;ok=common[k];n100=int((near&ok).sum());ncap=int(ok.sum())
        keep=n100>=5 and ncap>=20 and n100/max(near.sum(),1)>=.8 and ncap/max(len(k),1)>=.8
        support.append(dict(tile=int(t.tile),eligible=keep,n100=n100,ncap=ncap,raw100=int(near.sum()),rawcap=len(k),recorded_any=bool(t.recorded_any),recorded_ADPE=bool(t.recorded_ADPE),recorded_CHPE=bool(t.recorded_CHPE),recorded_GEPE=bool(t.recorded_GEPE)))
        if not keep:continue
        q=k[ok&near];cc=k[ok];r=d[ok]
        native_count={R:min(len(np.unique(a["native_index"][cc[r<=R]])) for a in data.values()) for R in radii}
        for m,a in data.items():
            for scale in MULT:
                base_cache={}
                for e,p,h,z in SCENARIOS:
                    ref=a[h];target=a[z]
                    if h not in base_cache:base_cache[h]=np.concatenate([minrad(ref[j,q],ref[j,cc],r,scale) for j in range(3)])
                    d0=base_cache[h];d1=np.concatenate([minrad(ref[j,q],target[j,cc],r,scale) for j in range(3)])
                    assert np.isfinite(d0).all()
                    finite=np.isfinite(d1)
                    replay.append(dict(tile=int(t.tile),model=m,scenario=e,period=p,multiplier=scale,local=float((d1<=100).mean()),extension_100_150=float(((d1>100)&(d1<=150)).mean()),extension_150_300=float(((d1>150)&(d1<=300)).mean()),none300=float((d1>300).mean()),finite_mass=float(finite.mean()),paired_shift_km=float(np.mean(d1[finite]-d0[finite])) if finite.any() else np.nan))
                    for R in radii:
                        access,base,lost,recover,no=partition(d0,d1,R,cap)
                        rows.append(dict(tile=int(t.tile),model=m,institution=inst[m],scenario=e,period=p,multiplier=scale,radius_km=R,cap_km=cap,access=access,baseline=base,loss=lost,recoverable=recover,none_cap=no,min_distinct_native=native_count[R]))
    s=pd.DataFrame(support);s.to_csv(out/"support.csv",index=False)
    assert rows,"No eligible tiles"
    r=pd.DataFrame(replay)
    if previous is not None:
        old=pd.read_csv(previous)
        keys=["tile","model","scenario","period","multiplier"];metrics=["local","extension_100_150","extension_150_300","none300"]
        j=r.merge(old[keys+metrics],on=keys,validate="one_to_one",suffixes=("","_old"))
        matched=set(j.tile)
        assert matched and len(j)==len(matched)*len(data)*len(SCENARIOS)*len(MULT)
        if cap==300:
            assert len(j)==len(r)==len(old),(len(j),len(r),len(old))
        err=max(float(np.max(np.abs(j[v]-j[v+"_old"]))) for v in metrics)
        assert err<1e-8,err
        audit=dict(max_abs_error=err,matched_tiles=len(matched),old_tiles=int(old.tile.nunique()),new_tiles=int(r.tile.nunique()),matched_rows=len(j),old_only_tiles=int(old.tile.nunique())-len(matched),new_only_tiles=int(r.tile.nunique())-len(matched))
        (out/"matched_300_replay.json").write_text(json.dumps(audit,indent=2))
        print("LEGACY_REPLAY",json.dumps(audit),flush=True)
        s["legacy_matched"]=s.tile.isin(matched)
        s.to_csv(out/"support.csv",index=False)
    r.to_csv(out/"distance_summary.csv.gz",index=False,compression="gzip")
    d=pd.DataFrame(rows).merge(s,on="tile",validate="many_to_one");d.to_csv(out/"tile_radius.csv.gz",index=False,compression="gzip")
    metrics=["access","baseline","loss","recoverable","none_cap"]
    summaries=[]
    for label,mask in [("all",np.ones(len(d),bool)),("recorded",d.recorded_any),("ADPE",d.recorded_ADPE),("CHPE",d.recorded_CHPE),("GEPE",d.recorded_GEPE)]:
        for gate in (False,True):
            x=d[mask & ((d.min_distinct_native>=3) if gate else True)]
            if x.empty:continue
            by=x.groupby(["model","institution","scenario","period","multiplier","radius_km"],as_index=False).agg(**{v:(v,"mean") for v in metrics},n_tiles=("tile","nunique"),n_conditional=("loss","count"))
            by["group"]=label;by["native_gate"]=gate;summaries.append(by)
    by=pd.concat(summaries,ignore_index=True);by.to_csv(out/"model_summary.csv",index=False)
    keys=["group","native_gate","scenario","period","multiplier","radius_km"]
    eq=by.groupby(keys,as_index=False).agg(**{v:(v,"mean") for v in metrics},n_tiles=("n_tiles","min"),n_conditional=("n_conditional","min"),models=("model","nunique"))
    eq.to_csv(out/"model_equal.csv",index=False)
    insteq=by.groupby(keys+["institution"],as_index=False)[metrics].mean().groupby(keys,as_index=False)[metrics].mean()
    insteq.to_csv(out/"institution_equal.csv",index=False)
    join=["group","native_gate","period","multiplier","radius_km","model","institution"]
    hi=by[by.scenario=="ssp585"];lo=by[by.scenario=="ssp245"]
    contrast=hi.merge(lo,on=join,validate="one_to_one",suffixes=("_hi","_lo"))
    for v in metrics:contrast["delta_"+v]=contrast[v+"_hi"]-contrast[v+"_lo"]
    contrast.to_csv(out/"model_contrasts.csv",index=False)
    print("RADIUS_RESULT",json.dumps(dict(cap=cap,cutoff=cutoff,models=len(data),institutions=len(set(inst.values())),centers=int(common.sum()),tiles=int(s.eligible.sum()),recorded=int(s.loc[s.eligible,"recorded_any"].sum()),status="EXECUTED_PHYSICAL_DIAGNOSTIC" if expected==27 else "TECHNICAL_PILOT_ONLY")),flush=True)
if __name__=="__main__":
    main(*map(Path,sys.argv[1:5]),float(sys.argv[5]),float(sys.argv[6]),int(sys.argv[7]),Path(sys.argv[8]) if len(sys.argv)>8 else None)
