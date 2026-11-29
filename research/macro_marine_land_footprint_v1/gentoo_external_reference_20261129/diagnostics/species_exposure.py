import argparse
from pathlib import Path
from itertools import combinations, product
import numpy as np
import pandas as pd
from joint_novelty import KEYS, OBS, FUT, nearest
from thermal_gap import source

SPECIES=["ADPE","CHPE","GEPE"]
LABELS=["recorded_"+s for s in SPECIES]
def run(root):
    panel=source(root,"future","primary_tile_scenarios.csv")
    frame=source(root,"frame","opportunity_tiles.csv")
    frame=frame.loc[frame.band_km==5,["tile","block"]+LABELS]
    if frame.tile.duplicated().any(): raise ValueError("Duplicate label")
    groups=list(panel.groupby(KEYS))
    expected=set(product(["ACCESS-CM2","BCC-CSM2-MR","CESM2"],["ssp245","ssp585"],["2041-2060","2081-2100"]))
    if {k for k,g in groups}!=expected: raise ValueError("Scenario grid")
    base=groups[0][1].sort_values("tile").merge(frame,on=["tile","block"],how="left",validate="one_to_one")
    if len(base)!=1401 or base.block.nunique()!=56 or base.tile.duplicated().any(): raise ValueError("Frame")
    if not base[LABELS].isin([0,1]).all().all() or base[LABELS].sum().tolist()!=[31,62,37]: raise ValueError("Labels")
    x=base[OBS].to_numpy(float)
    block=base.block.to_numpy()
    sd=x.std(axis=0); mu=x.mean(axis=0); z=(x-mu)/sd
    if not np.isfinite(z).all() or np.any(sd<=0): raise ValueError("Baseline")
    masks={"held_block":block[:,None]==block[None,:],"held_tile":np.eye(len(x),dtype=bool)}
    history={k:nearest(z,z,v) for k,v in masks.items()}
    common={}
    for key,g in groups:
        g=g.sort_values("tile")
        if not np.array_equal(g.tile,base.tile) or not np.array_equal(g.block,block) or not np.allclose(g[OBS],x,rtol=0,atol=1e-10): raise ValueError("Panel mismatch")
        if not g.SIC_clipped.isin([0,1]).all(): raise ValueError("Clipping flags")
        k=key[1:]; flag=~g.SIC_clipped.to_numpy(bool)
        common[k]=common.get(k,np.ones(len(x),bool)) & flag
    own=[]; contrast=[]
    for key,g in groups:
        g=g.sort_values("tile"); y=g[FUT].to_numpy(float)
        if not np.isfinite(y).all(): raise ValueError("Nonfinite future")
        marginal=((y<x.min(axis=0))|(y>x.max(axis=0))).any(axis=1)
        for mode,mask in masks.items():
            h=history[mode]; f=nearest((y-mu)/sd,z,mask)
            for q in [.9,.95,.99]:
                threshold=np.quantile(h,q)
                hn=h>threshold+1e-12; fn=f>threshold+1e-12
                d=base[["tile","block"]+LABELS].copy()
                d["hist"]=hn.astype(float)*100;d["future"]=fn.astype(float)*100
                d["delta"]=d["future"]-d["hist"];d["joint_only"]=(fn&~marginal)*100.
                d["marginal"]=marginal*100.;d["distance_delta"]=f-h
                metrics=["hist","future","delta","joint_only","marginal","distance_delta"]
                for scope,keep in [("all",np.ones(len(x),bool)),("common_unclipped",common[key[1:]])]:
                    a=d.loc[keep]; ident=dict(zip(KEYS,key))|dict(mode=mode,q=q,scope=scope,threshold=threshold)
                    for s in SPECIES:
                        u=a.loc[a["recorded_"+s]==1]
                        occ=u.groupby("block")[metrics].mean()
                        avail=a.loc[a.block.isin(occ.index)].groupby("block")[metrics].mean()
                        for weighting,v in [("tile",u[metrics].mean()),("block",occ.mean()),("local_background",avail.mean())]:
                            own.append(ident|dict(species=s,weighting=weighting,n=len(u),blocks=len(occ),background_n=int(a.block.isin(occ.index).sum()))|v.to_dict())
                    for s,t in combinations(SPECIES,2):
                        u=a.loc[a["recorded_"+s]==1];v=a.loc[a["recorded_"+t]==1]
                        for labels in ["shared_retained","exclusive"]:
                            b,c=u,v
                            if labels=="exclusive":
                                b=u.loc[u["recorded_"+t]==0];c=v.loc[v["recorded_"+s]==0]
                            diff=b.groupby("block")[metrics].mean().subtract(c.groupby("block")[metrics].mean()).dropna()
                            blocks=diff.index
                            discriminating=sum(set(b.loc[b.block==k,"tile"])!=set(c.loc[c.block==k,"tile"]) for k in blocks)
                            lo=[diff.drop(index=k).delta.mean() for k in blocks] if len(blocks)>1 else []
                            contrast.append(ident|dict(pair=s+"-"+t,labels=labels,blocks=len(blocks),discriminating=discriminating,
                                n_first=int(b.block.isin(blocks).sum()),n_second=int(c.block.isin(blocks).sum()),
                                delta_lobo_min=min(lo) if lo else np.nan,delta_lobo_max=max(lo) if lo else np.nan)|diff.mean().to_dict())
    return pd.DataFrame(own),pd.DataFrame(contrast)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("artifacts",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    own,con=run(a.artifacts)
    own.to_csv(a.output/"species_exposure.csv",index=False);con.to_csv(a.output/"common_block.csv",index=False)
    select="mode=='held_block' and q==0.95 and scope=='all' and experiment=='ssp585' and period=='2081-2100'"
    print("OWN LATE");print(own.query(select).drop(columns=["mode","q","scope","threshold","experiment","period"]).round(3).to_string(index=False))
    print("COMMON LATE");print(con.query(select).drop(columns=["mode","q","scope","threshold","experiment","period"]).round(3).to_string(index=False))
    print("ALL PANELS TILE EXPOSURE");print(own.query("mode=='held_block' and q==0.95 and scope=='all' and weighting=='tile'")[KEYS+["species","n","blocks","hist","future","delta"]].round(3).to_string(index=False))
