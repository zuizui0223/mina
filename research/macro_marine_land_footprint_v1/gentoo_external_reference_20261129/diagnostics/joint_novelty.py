"""Follow JOINT_NOVELTY_PROTOCOL.md; read pinned V32 future archive."""
import argparse
from pathlib import Path
import itertools
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from scipy.stats import rankdata
from thermal_gap import source, AXES

KEYS = ["model","experiment","period"]
OBS = [a+"_observed" for a in AXES]
FUT = [a+"_conditional" for a in AXES]

def rank_space(x):
    return rankdata(x,axis=0,method="average") / len(x)

def nearest(query, reference, mask):
    d = cdist(query, reference)
    d[mask] = np.inf
    result = d.min(axis=1)
    if not np.isfinite(result).all():
        raise ValueError("Empty reference")
    return result

def summarize(panel):
    groups = list(panel.groupby(KEYS))
    expected = set(itertools.product(["ACCESS-CM2","BCC-CSM2-MR","CESM2"],
                                      ["ssp245","ssp585"],["2041-2060","2081-2100"]))
    if {k for k,_ in groups} != expected:
        raise ValueError("Unexpected scenario grid")
    base = groups[0][1].sort_values("tile")
    if len(base)!=1401 or base.tile.duplicated().any() or base.block.nunique()!=56:
        raise ValueError("Unexpected frame")
    x = base[OBS].to_numpy(float)
    w = base.rock_area_m2.to_numpy(float)
    sd = x.std(axis=0)
    if not np.isfinite(x).all() or not np.isfinite(w).all() or np.any(w<=0) or np.any(sd<=0):
        raise ValueError("Invalid baseline")
    block = base.block.to_numpy()
    masks = {"held_block":block[:,None]==block[None,:],"held_tile":np.eye(len(x),dtype=bool)}
    z = (x-x.mean(axis=0))/sd
    rx = rank_space(x)
    hist = {mode:nearest(z,z,mask) for mode,mask in masks.items()}
    hrank = nearest(rx,rx,masks["held_block"])
    rthreshold = np.quantile(hrank,.95)
    summaries, correlations, rank_results = [],[],[]
    for key,g in groups:
        g=g.sort_values("tile")
        if not np.array_equal(g.tile,base.tile) or not np.array_equal(g.block,base.block) or not np.allclose(g[OBS+["rock_area_m2"]],base[OBS+["rock_area_m2"]],rtol=0,atol=1e-10):
            raise ValueError("Inconsistent frame")
        y=g[FUT].to_numpy(float)
        if not np.isfinite(y).all():
            raise ValueError("Nonfinite future")
        ident=dict(zip(KEYS,key))
        for mode,mask in masks.items():
            distances = {"historical":hist[mode],"future":nearest((y-x.mean(axis=0))/sd,z,mask)}
            for q in [.9,.95,.99]:
                threshold=np.quantile(hist[mode],q)
                for interval,pair in [("full_range",[0,1]),("central95",[.025,.975])]:
                    lo,hi=np.quantile(x,pair,axis=0)
                    for time,v in [("historical",x),("future",y)]:
                        marginal=((v<lo)|(v>hi)).any(axis=1)
                        joint=distances[time]>threshold+1e-12
                        cats={"joint_only":joint&~marginal,"marginal_only":marginal&~joint,
                              "both":joint&marginal,"neither":~joint&~marginal}
                        if not (np.stack(list(cats.values())).sum(axis=0)==1).all():
                            raise ValueError("Partition failure")
                        out=ident|dict(mode=mode,q=q,interval=interval,time=time,n=len(v),threshold=threshold,
                                      within_n=int((~marginal).sum()),
                                      conditional_joint_pct=100*joint[~marginal].mean() if (~marginal).any() else np.nan)
                        for name,flag in cats.items():
                            out[name+"_pct"]=100*flag.mean()
                            out[name+"_area_pct"]=100*w[flag].sum()/w.sum()
                        summaries.append(out)
        ry=rank_space(y)
        for time,v,r,d in [("historical",x,rx,hrank),("future",y,ry,nearest(ry,rx,masks["held_block"]))]:
            flag=d>rthreshold+1e-12
            rank_results.append(ident|dict(time=time,threshold=rthreshold,rank_novel_pct=100*flag.mean(),
                rank_novel_area_pct=100*w[flag].sum()/w.sum())|
                {a+"_unique":len(np.unique(v[:,i])) for i,a in enumerate(AXES)})
            for i,j in itertools.combinations(range(3),2):
                correlations.append(ident|dict(time=time,pair=AXES[i]+":"+AXES[j],
                    pearson=np.corrcoef(v[:,i],v[:,j])[0,1],
                    spearman=np.corrcoef(r[:,i],r[:,j])[0,1]))
    return tuple(pd.DataFrame(r) for r in [summaries,correlations,rank_results])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("artifacts",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    s,c,r=summarize(source(a.artifacts,"future","primary_tile_scenarios.csv"))
    for d,name in [(s,"joint_summary"),(c,"correlations"),(r,"rank_novelty")]:
        d.to_csv(a.output/(name+".csv"),index=False)
    primary=s.query("mode=='held_block' and q==0.95 and interval=='full_range'")
    print("PRIMARY")
    print(primary[KEYS+["time","joint_only_pct","marginal_only_pct","both_pct","neither_pct","conditional_joint_pct"]].to_string(index=False))
    print("RANK")
    print(r.to_string(index=False))
    print("LATE CORRELATIONS")
    print(c.query("experiment=='ssp585' and period=='2081-2100'").to_string(index=False))
