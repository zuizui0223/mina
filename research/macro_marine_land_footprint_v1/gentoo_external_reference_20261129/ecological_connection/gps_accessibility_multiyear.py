"""Forward multi-year realized-environment reference test.
Frozen after single-year replay; same scales (0.5,1,2 times 10pp,.25C,.1 salinity).
Within exact site/species/stage/calendar month, use >=2 earlier seasons with
>=5 eligible deployments each, hold later season completely out. Eligibility
from the raw support roster; each year must pass common grid and position QA.
Require >=80% common valid candidate cells per track vs its source month,
>=5 and >=80% fixes, supported same radial rings (>=3 cells).
Compare held use vs distance-ring uniform availability against all earlier
used climate vectors, and each earlier season separately on IDENTICAL held
support. Union growth is mechanical; no inference of selection from gain.
Track reference-climate retention as separate forward directional metric.
Screen (not statistical significance): held use >=80% at primary scale in
every eligible fold needed to regard reference as covering observed use.
No stage pooling beyond separately labelled mixed/unknown-stage panels.
No retrospective optimization of tolerance, no future suitability.
"""
import sys,json
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.spatial import cKDTree
import gps_climate_accessibility as ac
def common_profile(x,grid,months,source):
    v,g=grid[source]
    c=x["cand"];r=x["rad"];u=x["ix"];rings=x["rings"]
    mask=np.logical_and.reduce([grid[m][1] for m in months])
    both=mask[c];den=int(g[c].sum())
    if den<20 or both.sum()<20 or both.sum()/den<.8:return None
    c,r=c[both],r[both];rb=np.minimum((r//50).astype(int),5)
    validrings={k for k in range(6) if (rb==k).sum()>=3}
    keep=mask[u]&np.isin(rings,list(validrings))
    if keep.sum()<5 or keep.sum()/x["n"]<.8:return None
    return dict(dep=x["dep"],u=u[keep],rings=rings[keep],c=c,r=r,rb=rb,q90=x["q90"],source=source,coverage=float(both.sum()/den),fix=float(keep.sum()/x["n"]))
def evaluate(ref,held,grid,hm):
    pools={y:np.unique(np.concatenate([grid[x["source"]][0][x["u"]] for x in rs]),axis=0) for y,rs in ref.items()}
    allpool=np.unique(np.concatenate(list(pools.values())),axis=0)
    trees={str(y):cKDTree(q/ac.SCALE) for y,q in pools.items()}
    trees["pooled"]=cKDTree(allpool/ac.SCALE)
    target=grid[hm][0]
    results=[]
    for f in ac.MULT:
        held_metrics={}
        for label,t in trees.items():
            rr=[]
            for x in held:
                a=t.query(target[x["u"]]/ac.SCALE,p=np.inf)[0]
                b=t.query(target[x["c"]]/ac.SCALE,p=np.inf)[0]
                available=sum(int((x["rings"]==k).sum())*float(np.mean(b[x["rb"]==k]<=f+1e-10)) for k in set(x["rings"]))/len(a)
                used=float(np.mean(a<=f+1e-10))
                rr.append(dict(dep=x["dep"],used=used,available=available,difference=used-available))
            held_metrics[label]=ac.avg_rows(rr)
        ref_metrics={}
        for y,rs in ref.items():
            rr=[]
            for x in rs:
                source=grid[x["source"]][0]
                ids,ct=np.unique(x["u"],return_counts=True)
                q=source[ids];w=ct/ct.sum()
                d0=ac.minradius(q,source[x["c"]],x["r"],f);d1=ac.minradius(q,target[x["c"]],x["r"],f)
                assert np.isfinite(d0).all()
                row=dict(dep=x["dep"])
                for label,r in [("100",100.),("150",150.),("300",300.),("q90",x["q90"])]:
                    row["baseline_"+label]=float(w@(d0<=r))
                    row["later_"+label]=float(w@(d1<=r))
                rr.append(row)
            ref_metrics[str(y)]=ac.avg_rows(rr)
        avg={k:float(np.mean([x[k] for x in ref_metrics.values()])) for k in next(iter(ref_metrics.values()))}
        results.append(dict(multiplier=f,held=held_metrics,reference_by_season=ref_metrics,reference_equal_year=avg))
    return dict(reference_climate_unique={str(y):len(p) for y,p in pools.items()},pooled_unique=len(allpool),results=results)
def main():
    root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
    records,la,lo,tree,grid,audit=ac.prepare(root,out)
    raw,good,reject=ac.profile(records,la,lo,tree,grid)
    groups=defaultdict(list)
    for k,rs in raw.items():
        if len(set(rs))>=5:groups[(*k[:4],k[-1])].append(k[-2])
    folds=[]
    for key,ys in sorted(groups.items()):
        group=key[:4];m=key[-1];ys=sorted(set(ys))
        for i in range(2,len(ys)):
            y=ys[i];prior=ys[:i];months=[ac.ymonth(t,m) for t in prior+[y]]
            row=dict(source=group[0],species=group[1],site=group[2],stage=group[3],month=m,held_season=y,reference_seasons=prior)
            sets={}
            for t,mon in zip(prior+[y],months):
                x=[common_profile(r,grid,months,mon) for r in good[(*group,t,m)]]
                sets[t]=[r for r in x if r is not None]
            row["support"]={str(t):len(x) for t,x in sets.items()}
            if any(len(x)<5 for x in sets.values()):row["status"]="COMMON_SUPPORT_HOLD";folds.append(row);continue
            row.update(status="EXECUTED",**evaluate({t:sets[t] for t in prior},sets[y],grid,months[-1]))
            folds.append(row)
    ok=[r for r in folds if r["status"]=="EXECUTED"]
    screen=bool(ok) and len(ok)==len(folds) and all(next(x for x in r["results"] if x["multiplier"]==1)["held"]["pooled"]["used"]>=.8 for r in ok)
    result=dict(status="EXECUTED",n_folds=len(folds),n_executed=len(ok),pooled_reference_coverage_screen=screen,folds=folds,limits="Forward reference coverage diagnostic, not a fitted SDM; union coverage grows with reference data. All eligible panels stage mixed or unknown if no stage-known multi-year support. Two locations, repeated deployments, coarse monthly SIC/EN4. No future climate projection.")
    def cv(x):
        if isinstance(x,np.generic):return x.item()
        raise TypeError(type(x))
    (out/"multiyear.json").write_text(json.dumps(result,indent=2,allow_nan=False,default=cv))
    print("MULTIYEAR_RESULT",json.dumps(result,allow_nan=False,default=cv),flush=True)
if __name__=="__main__":main()
