"""Strict 75-km native mapping same-query conditional distance sensitivity.
Frozen after primary and marginal mapping results, before strict paired outcomes.
Identical expanded model fields, climate scales and future periods.
Require exact per-tile/model/period/scale replay of all 100/300/500/1000-km
marginals from completed strict radius-budget workflow. Compare with primary
on the same eligible coastal tiles. Valid marine centre sets differ; no claim
of pure remapping effect, biological tolerance or independent replication.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT
from radius_budget_paired_query import pairs

def distances(x,y,flatq,flattile,rad):
    """Nearest radius per reference query; repeated equal vectors share hits."""
    x=x[flatq]/SCALE;y=y/SCALE
    unique,inv=np.unique(x,axis=0,return_inverse=True)
    order=np.argsort(inv,kind="stable")
    starts=np.searchsorted(inv[order],np.arange(len(unique)+1))
    tree=cKDTree(y)
    hits=tree.query_ball_point(unique,r=max(MULT)+1e-10,p=np.inf)
    out=np.full((len(MULT),len(flatq)),np.inf)
    for i,h in enumerate(hits):
        if not len(h):continue
        h=np.asarray(h,int)
        ix=order[starts[i]:starts[i+1]]
        tiles,ti=np.unique(flattile[ix],return_inverse=True)
        climate=np.max(np.abs(y[h]-unique[i]),axis=1)
        rr=rad[np.ix_(tiles,h)]
        for j,f in enumerate(MULT):
            keep=climate<=f+1e-10
            if keep.any():
                out[j,ix]=rr[:,keep].min(1)[ti]
    return out

def main(root,roster,models,strict,out,shard):
    out.mkdir(exist_ok=True,parents=True)
    f,b=native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    b=b.merge(pd.read_csv(roster/"common_support.csv")[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108 and b.tile.is_unique
    assert b.block.notna().all() and b.block.astype(str).str.fullmatch(r"-?\d+:-?\d+").all()
    wanted=set(json.loads((roster/"roster.json").read_text())["sets"]["expanded"])
    data={};inst={};base=None;valid=[]
    for p in sorted(models.iterdir()):
        rec=json.loads((p/"receipt.json").read_text());m=rec["model"]
        assert m in wanted and m not in data and rec["status"]=="EXECUTED"
        r=json.loads((p/"radius_replay.json").read_text());assert r["expanded_centers"]==34135 and r["replayed_centers"]==8256
        with np.load(p/"offshore_fields.npz",allow_pickle=False) as z:a={k:z[k] for k in ["sample_id","lat","lon","valid","mapping_km","past","ssp245_2041-2060","ssp585_2041-2060","ssp245_2081-2100","ssp585_2081-2100"]}
        if base is None:base={k:a[k] for k in ("sample_id","lat","lon")}
        else:assert all(np.array_equal(a[k],base[k]) for k in base)
        data[m]=a;inst[m]=rec["institution"]
        valid.append(a["valid"]&np.isfinite(a["mapping_km"])&(a["mapping_km"]<=75))
    assert set(data)==wanted and len(data)==27 and len(set(inst.values()))==16
    common=np.logical_and.reduce(valid);la,lo=base["lat"],base["lon"]
    assert len(common)==34135
    entries=[];rad=[];support=[]
    for t in b.itertuples():
        # Full-array distances preserve the exact original geodesic support.
        r=geo_radius(t.lat,t.lon,la,lo)
        near=(r>2)&(r<=100);domain=(r>2)&(r<=1000)
        n100=int((near&common).sum());ncap=int((domain&common).sum())
        keep=n100>=5 and ncap>=20 and n100/max(near.sum(),1)>=.8 and ncap/max(domain.sum(),1)>=.8
        support.append(dict(tile=int(t.tile),block=str(t.block),recorded=bool(t.recorded_any),eligible=bool(keep),n100=n100,ncap=ncap,raw100=int(near.sum()),rawcap=int(domain.sum())))
        if not keep:continue
        q=np.flatnonzero(near[common]);d=r[common].copy()
        d[~domain[common]]=np.inf
        assert len(q)==n100 and np.isfinite(d).sum()==ncap
        entries.append((int(t.tile),str(t.block),bool(t.recorded_any),q));rad.append(d)
    s=pd.DataFrame(support);s.to_csv(out/"support.csv",index=False)
    assert int(s.loc[s.eligible,"recorded"].sum())==77 and len(entries)==1124
    rad=np.stack(rad)
    flatq=np.concatenate([v[3] for v in entries])
    flattile=np.repeat(np.arange(len(entries)),[len(v[3]) for v in entries])
    ends=np.r_[0,np.cumsum([len(v[3]) for v in entries])]
    rows=[];selected=sorted(wanted)[shard::3]
    for m in selected:
        a={k:v[:,common,:] for k,v in data[m].items() if k=="past" or k.startswith("ssp")}
        assert all(np.isfinite(v).all() for v in a.values())
        for period in ("2041-2060","2081-2100"):
            dl=np.stack([distances(a["past"][j],a["ssp245_"+period][j],flatq,flattile,rad) for j in range(3)])
            dh=np.stack([distances(a["past"][j],a["ssp585_"+period][j],flatq,flattile,rad) for j in range(3)])
            for i,f in enumerate(MULT):
                for t,(tile,block,rec,_) in enumerate(entries):
                    lo=dl[:,i,ends[t]:ends[t+1]].ravel();hi=dh[:,i,ends[t]:ends[t+1]].ravel()
                    r=pairs(lo,hi,1000)
                    rows.append(dict(tile=tile,block=block,recorded=rec,model=m,institution=inst[m],period=period,multiplier=f,**r,
                        a500_lo=float((lo<=500).mean()),a500_hi=float((hi<=500).mean())))
        print("FULL_PAIRED_MODEL",m,"rows",len(rows),flush=True)
    d=pd.DataFrame(rows)
    assert len(d)==len(entries)*9*2*3 and not d.duplicated(["tile","model","period","multiplier"]).any()
    keys=["tile","model","period","multiplier"]
    sup=pd.read_csv(strict/"support.csv")
    assert set(s.loc[s.eligible,"tile"])==set(sup.loc[sup.eligible,"tile"])
    pieces=[]
    cols=keys+["scenario","radius_km","access"]
    for chunk in pd.read_csv(strict/"tile_radius.csv.gz",usecols=cols,chunksize=300000):
        part=chunk[chunk.model.isin(selected)&chunk.scenario.isin(["ssp245","ssp585"])&chunk.radius_km.isin([100.,300.,500.,1000.])]
        if len(part):pieces.append(part.copy())
    old=pd.concat(pieces,ignore_index=True)
    assert len(old)==len(d)*8 and not old.duplicated(keys+["scenario","radius_km"]).any()
    err=[]
    for exp,side in [("ssp245","lo"),("ssp585","hi")]:
        for radius,metric in [(100,"a100"),(300,"a300"),(500,"a500"),(1000,"wide")]:
            j=d.merge(old[(old.scenario==exp)&(old.radius_km==radius)][keys+["access"]],on=keys,validate="one_to_one")
            assert len(j)==len(d)
            err.append(float(np.max(np.abs(j[metric+"_"+side]-j.access))))
    assert max(err)<1e-8,err
    d.to_csv(out/"tile_transitions.csv.gz",index=False,compression="gzip")
    receipt=dict(status="EXECUTED",models=selected,shard=shard,cutoff_km=75,centers=int(common.sum()),tiles=len(entries),recorded=77,strict_marginal_max_error=max(err),n_rows=len(d),limits="Strict mapping sensitivity, same-query pairs within each cutoff; no movement prediction or pure remapping inference.")
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2,allow_nan=False))
    print("STRICT_PAIRED_SHARD",json.dumps(receipt),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:6]),int(sys.argv[6]))
