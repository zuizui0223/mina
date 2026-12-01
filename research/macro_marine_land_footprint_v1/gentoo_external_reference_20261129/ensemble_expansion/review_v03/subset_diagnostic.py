"""Adversarial descriptive subset test, fixed historical references and common support."""
import itertools,json,sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from native_model_gate import frame,AXES
from freeze_roster import inspect_model
sys.path.insert(0,str(Path(__file__).resolve().parent.parent.parent/"diagnostics"))
from joint_novelty import nearest

SUB={''.join(str(j) for j in s):list(s) for n in range(1,4) for s in itertools.combinations(range(3),n)}
Q=[.90,.95,.99]
EPS=1e-12
EXPS=["ssp245","ssp585"]
PER=["2041-2060","2081-2100"]
def flags_dict(ds,threshold):
    return {k:d>threshold[k]+EPS for k,d in ds.items()}
def cats(f):
    any1=f["0"]|f["1"]|f["2"];any2=f["01"]|f["02"]|f["12"]
    j=f["012"]
    return dict(joint=j,sic=f["0"],sss=f["1"],sst=f["2"],any_scalar=any1,any_pair=any2,
                joint_not_sic=j&~f["0"],joint_not_sss=j&~f["1"],joint_not_sst=j&~f["2"],
                joint_not_any_scalar=j&~any1,joint_not_any_pair=j&~any2,
                scalar_not_joint=any1&~j)
def main(root,models,roster,projection,out):
    out.mkdir(parents=True,exist_ok=True)
    r=json.loads((roster/"roster.json").read_text())
    assert r["status"]=="ROSTER_AND_SUPPORT_READY" and len(r["accepted"])==27
    _,b=frame(root)
    supp=pd.read_csv(roster/"common_support.csv").sort_values("tile").reset_index(drop=True)
    assert np.array_equal(supp.tile,b.tile)
    g=supp.expanded.to_numpy(bool);assert g.sum()==1362
    x=b[[a+"_observed" for a in AXES]].to_numpy(float);mu=x.mean(0);sd=x.std(0);z=(x-mu)/sd
    block=b.block.to_numpy();w=b.rock_area_m2.to_numpy(float)[g]
    old=pd.read_csv(projection/"per_model_period.csv").query("roster=='expanded_common'")
    tilep=pd.read_csv(projection/"primary_tile_periods.csv")
    Y={};clips={}
    for a in r["accepted"]:
        m=a["model"];info,mp,ann,hist,ok=inspect_model(models/a["folder"],b);assert ok[g].all()
        idx={c:i for i,c in enumerate(zip(ann["grid_y"],ann["grid_x"]))};ix=[idx[c] for c in zip(mp.grid_y,mp.grid_x)]
        B=hist.mean(0)
        for e in EXPS:
            annual=np.stack([ann[v+"__"+e][:,ix] for v in AXES],axis=-1)
            for p in PER:
                start=int(p[:4])-2015
                raw=x+annual[start:start+20].mean(0)-B
                clips[m,e,p]=((raw[:,0]<0)|(raw[:,0]>100))[g]
                raw[:,0]=np.clip(raw[:,0],0,100)
                Y[m,e,p]=(raw[g]-mu)/sd
    names=[a["model"] for a in r["accepted"]]
    common_clip={p:~np.logical_or.reduce([clips[m,e,p] for m in names for e in EXPS]) for p in PER}
    rows=[];ens=[];checks=[]
    def record(row,f,mask,coll):
        n=int(mask.sum());row=row|dict(n=n)
        for k,v in cats(f).items():
            row[k+"_n"]=int((v&mask).sum())
            row[k+"_pct"]=float(100*v[mask].mean()) if n else np.nan
            row[k+"_area_pct"]=float(100*np.average(v[mask],weights=w[mask])) if n else np.nan
        coll.append(row)
    allmask=np.ones(g.sum(),bool)
    for mode,exclude in [("held_block",block[:,None]==block[None,:]),("held_tile",np.eye(len(x),dtype=bool))]:
        h={k:nearest(z[:,s],z[:,s],exclude) for k,s in SUB.items()}
        for q in Q:
            th={k:np.quantile(d,q) for k,d in h.items()}
            hd=flags_dict({k:v[g] for k,v in h.items()},th)
            record(dict(model="observed",experiment="historical",period="1995-2014",mode=mode,q=q,scope="complete"),hd,allmask,rows)
        # Distances calculated once per reference type, reused for all q.
        dist={}
        for key,y in Y.items():
            dist[key]={k:nearest(y[:,s],z[:,s],exclude[g]) for k,s in SUB.items()}
        for q in Q:
            th={k:np.quantile(d,q) for k,d in h.items()}
            for p in PER:
                for e in EXPS:
                    full=[]
                    for m in names:
                        f=flags_dict(dist[m,e,p],th);full.append(f)
                        if mode=="held_block" and q==.95:
                            v=old[(old.model==m)&(old.experiment==e)&(old.period==p)]
                            assert len(v)==1 and abs(100*f["012"].mean()-v.tile_pct.iloc[0])<1e-8,(m,e,p)
                            checks.append((m,e,p))
                        for scope,mask in [("complete",allmask),("paired_period_unclipped",common_clip[p])]:
                            record(dict(model=m,experiment=e,period=p,mode=mode,q=q,scope=scope),f,mask,rows)
                    fractions={k:np.stack([f[k] for f in full]).mean(0) for k in SUB}
                    if mode=="held_block" and q==.95:
                        t=tilep[tilep.period==p].sort_values("tile")
                        assert np.array_equal(t.tile,b.tile)
                        col="model_frac_245" if e=="ssp245" else "model_frac_585"
                        assert np.allclose(fractions["012"],t[col].to_numpy()[g],rtol=0,atol=1e-12)
                    ag={k:v>=.8-EPS for k,v in fractions.items()}
                    # Distinguish consensus of classification from consensus of paired category.
                    cf=[cats(f) for f in full]
                    for scope,mask in [("complete",allmask),("paired_period_unclipped",common_clip[p])]:
                        record(dict(experiment=e,period=p,mode=mode,q=q,scope=scope,definition="difference_of_subset_consensus"),ag,mask,ens)
                        row=dict(experiment=e,period=p,mode=mode,q=q,scope=scope,definition="consensus_of_within_model_category",n=int(mask.sum()))
                        for k in cf[0]:
                            v=np.stack([f[k] for f in cf]).mean(0)>=.8-EPS
                            row[k+"_n"]=int((v&mask).sum());row[k+"_pct"]=float(100*v[mask].mean());row[k+"_area_pct"]=float(100*np.average(v[mask],weights=w[mask]))
                        ens.append(row)
    assert len(checks)==108
    a=pd.DataFrame(rows);e=pd.DataFrame(ens)
    a.to_csv(out/"subset_model_diagnostic.csv",index=False);e.to_csv(out/"subset_consensus_diagnostic.csv",index=False)
    cols=[k+"_pct" for k in ["joint","sic","sss","sst","any_scalar","any_pair","joint_not_sic","joint_not_sss","joint_not_sst","joint_not_any_scalar","joint_not_any_pair","scalar_not_joint"]]
    print("HISTORICAL_BASELINES",a.query("experiment=='historical' and mode=='held_block' and q==.95")[cols].round(4).to_json(orient="records"))
    f=a.query("mode=='held_block' and q==.95 and period=='2081-2100' and experiment=='ssp585' and scope=='complete'")
    assert len(f)==27
    print("LATE_MODEL_RANGE",f[cols].agg(["min","median","max"]).round(4).to_json())
    print("LATE_MODEL_NONZERO",json.dumps({k:int((f[k]>0).sum()) for k in cols}))
    print("CONSENSUS_PRIMARY\n"+e.query("mode=='held_block' and q==.95 and period=='2081-2100'")[["experiment","scope","definition","n"]+cols].round(3).to_string(index=False))
    q=e.query("period=='2081-2100' and experiment=='ssp585' and definition=='consensus_of_within_model_category'")
    print("CONSENSUS_SENSITIVITY\n"+q.groupby("scope")[[k+"_pct" for k in ["joint_not_sic","joint_not_any_scalar","joint_not_any_pair"]]].agg(["min","max"]).round(3).to_string())
    (out/"receipt.json").write_text(json.dumps(dict(status="PASS",full_axis_reconciled=108,models=27,reference=1401,common=1362,estimand="descriptive classification, not ecological accuracy"),indent=2))
if __name__=="__main__":
    main(*map(Path,sys.argv[1:6]))
