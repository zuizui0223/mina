import argparse
import itertools
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from polynya_future_overlap import read,PINS,MODELS
from joint_novelty import KEYS, OBS, FUT, nearest

PINS["terrain"]="531b94c8f38b4117d54bb9f3de0f293fdcf3120d1a7f991fb7eb8926e4536511"
LAND=["median_slope_deg","relief_p90_p10_m","median_coastal_distance_km"]
SPECIES=["ADPE","CHPE","GEPE"]
def measure(g,flag):
    w=g.rock_area_m2.to_numpy(float)
    a=np.asarray(flag,bool)
    return dict(n=len(g),area_km2=w.sum()/1e6,tile_pct=100*a.mean(),area_pct=100*np.average(a,weights=w),novel_km2=w[a].sum()/1e6)
def calc(g):
    r=measure(g,g.novel)
    return r|dict(gap_pp=r["area_pct"]-r["tile_pct"],mean_change=g.change.mean())
def stable(v):
    a=np.array(v,float)
    l=[np.delete(a,i).mean() for i in range(len(a))] if len(a)>1 else []
    return dict(blocks=len(a),mean=a.mean() if len(a) else np.nan,lobo_min=min(l) if l else np.nan,lobo_max=max(l) if l else np.nan)
def quart(g,col):
    l,h=g[col].quantile([.25,.75])
    if l>=h:return None
    return g[g[col]<=l],g[g[col]>=h]
def run(root):
    f=read(root,"future","primary_tile_scenarios.csv")
    groups=list(f.groupby(KEYS))
    if {k for k,g in groups}!=set(itertools.product(MODELS,["ssp245","ssp585"],["2041-2060","2081-2100"])):raise ValueError("scenario grid")
    base=groups[0][1].sort_values("tile")
    if len(base)!=1401 or base.block.nunique()!=56 or base.tile.duplicated().any():raise ValueError("frame")
    t=read(root,"terrain","terrain_tiles.csv")
    cols=["tile","block","rock_pixels","rock_union_area_m2","terrain_complete","has_plant","plant_rock_pixels"]+LAND+["recorded_"+s for s in SPECIES]
    if len(t)!=1722 or t.tile.duplicated().any():raise ValueError("terrain")
    land=base[["tile","block","rock_pixels","rock_area_m2"]].merge(t[cols],on=["tile","block","rock_pixels"],validate="one_to_one").sort_values("tile")
    if len(land)!=1401 or not np.allclose(land.rock_area_m2,land.rock_union_area_m2,rtol=1e-10,atol=1e-6):raise ValueError("land area match")
    if not np.isfinite(land.rock_area_m2).all() or not (land.rock_area_m2>0).all():raise ValueError("area")
    if not land[["terrain_complete","has_plant"]+["recorded_"+s for s in SPECIES]].isin([0,1]).all().all():raise ValueError("flags")
    if land.terrain_complete.sum()!=1208 or land[["recorded_"+s for s in SPECIES]].sum().tolist()!=[31,62,37]:raise ValueError("support")
    if not np.isfinite(land.loc[land.terrain_complete==1,LAND]).all().all():raise ValueError("terrain values")
    print("SUPPORT",len(land),land.block.nunique(),land.rock_area_m2.sum()/1e6,int(land.terrain_complete.sum()),int(land.has_plant.sum()))
    x=base[OBS].to_numpy(float);mu=x.mean(axis=0);sd=x.std(axis=0);z=(x-mu)/sd
    if not np.isfinite(z).all() or np.any(sd<=0):raise ValueError("baseline")
    b=base.block.to_numpy();masks={"held_block":b[:,None]==b[None,:],"held_tile":np.eye(len(x),dtype=bool)}
    hist={k:nearest(z,z,v) for k,v in masks.items()}
    common={}
    maps={}
    for m in MODELS:
        q=read(root,m,"mapping.csv")
        if len(q)!=1722 or q.tile.duplicated().any():raise ValueError("native map")
        maps[m]=q[["tile","grid_y","grid_x"]]
    for k,g in groups:
        g=g.sort_values("tile")
        if not np.array_equal(g.tile,base.tile) or not np.array_equal(g.block,b) or not np.allclose(g[OBS+["rock_area_m2","rock_pixels"]],base[OBS+["rock_area_m2","rock_pixels"]],atol=1e-10,rtol=0):raise ValueError("panel")
        if not g.SIC_clipped.isin([0,1]).all():raise ValueError("clip")
        common[k[1:]]=common.get(k[1:],np.ones(len(x),bool)) & ~g.SIC_clipped.to_numpy(bool)
    stock=[];local=[];quartiles=[];traits=[];species=[];joint=[];detail=[]
    consensus={}
    for k,g in groups:
        g=g.sort_values("tile");y=g[FUT].to_numpy(float)
        if not np.isfinite(y).all():raise ValueError("future")
        for dist,mask in masks.items():
            h=hist[dist];d=nearest((y-mu)/sd,z,mask)
            a=land.copy();a["change"]=d-h;a["future_distance"]=d;a["historical_distance"]=h;a["unclipped"]=common[k[1:]]
            a=a.merge(maps[k[0]],on="tile",validate="one_to_one").sort_values("tile")
            if len(a)!=1401:raise ValueError("native join")
            for q in [.9,.95,.99]:
                th=np.quantile(h,q);a["novel"]=d>th+1e-12;a["hist_novel"]=h>th+1e-12
                ident=dict(zip(KEYS,k))|dict(distance=dist,q=q,threshold=th)
                consensus.setdefault((k[1],k[2],dist,q),[]).append(a.novel.to_numpy())
                for scope,v in [("all",a),("common_unclipped",a[a.unclipped]),("terrain_complete",a[a.terrain_complete==1])]:
                    if len(v)==0:continue
                    tag=ident|dict(scope=scope)
                    r=calc(v); hh=measure(v,v.hist_novel)
                    stock.append(tag|r|dict(hist_tile_pct=hh["tile_pct"],hist_area_pct=hh["area_pct"],new_novel_km2=measure(v,v.novel&~v.hist_novel)["novel_km2"],new_non_novel_km2=measure(v,~v.novel&v.hist_novel)["novel_km2"]))
                    vals=[];native=[]
                    for block,w in v.groupby("block"):
                        if len(w)>=5:vals.append(calc(w)["gap_pp"])
                        c=w.groupby(["grid_y","grid_x"]).novel.mean()
                        if len(c)>=5:native.append(calc(w)["area_pct"]-100*c.mean())
                    local.append(tag|dict(metric="area_minus_tile")|stable(vals))
                    local.append(tag|dict(metric="area_minus_native_cell")|stable(native))
                    if dist!="held_block" or q!=.95:continue
                    for feat in ["rock_area_m2","has_plant"]:
                        if feat=="rock_area_m2":pair=quart(v,feat)
                        else:pair=(v[v.has_plant==0],v[v.has_plant==1])
                        if pair and min(map(len,pair))>0:
                            for name,u in zip(["low","high"],pair):quartiles.append(tag|dict(feature=feat,group=name)|calc(u))
                        diff=[];cont=[]
                        for block,w in v.groupby("block"):
                            if feat=="rock_area_m2":
                                p=quart(w,feat) if len(w)>=8 else None
                            else:p=(w[w.has_plant==0],w[w.has_plant==1])
                            if not p or min(map(len,p))<(1 if feat=="rock_area_m2" else 3):continue
                            l,high=p;diff.append(100*(high.novel.mean()-l.novel.mean()));cont.append(high.change.mean()-l.change.mean())
                        traits.append(tag|dict(feature=feat,metric="local_high_low_novel_pp")|stable(diff))
                        traits.append(tag|dict(feature=feat,metric="local_high_low_change")|stable(cont))
                    for feat in LAND:
                        vals=[]
                        for block,w in v[v.terrain_complete==1].groupby("block"):
                            if len(w)>=5 and w[feat].nunique()>1 and w.change.nunique()>1:vals.append(spearmanr(w[feat],w.change).statistic)
                        traits.append(tag|dict(feature=feat,metric="local_spearman")|stable(vals))
                    for s in SPECIES:
                        w=v[v["recorded_"+s]==1]
                        if len(w):species.append(tag|dict(species=s,blocks=w.block.nunique())|calc(w))
                if dist=="held_block" and q==.95:detail.append(a.assign(**ident))
    for k,flags in consensus.items():
        if len(flags)!=3:raise ValueError("consensus")
        exp,period,dist,q=k;h=hist[dist];hn=h>np.quantile(h,q)+1e-12
        for scope,keep in [("all",np.ones(len(land),bool)),("common_unclipped",common[(exp,period)]),("terrain_complete",land.terrain_complete.to_numpy()==1)]:
            v=land.loc[keep];m=np.stack(flags)[:,keep]
            for name,flag in [("all_novel",m.all(axis=0)),("any_novel",m.any(axis=0)),("all_non_novel",~m.any(axis=0)),("disagree",m.any(axis=0)&~m.all(axis=0)),("new_all_novel",m.all(axis=0)&~hn[keep])]:
                joint.append(dict(experiment=exp,period=period,distance=dist,q=q,scope=scope,category=name)|measure(v,flag))
    return {k:pd.DataFrame(v) for k,v in [("stock",stock),("local",local),("quartiles",quartiles),("traits",traits),("species",species),("consensus",joint)]}|{"tiles":pd.concat(detail,ignore_index=True)}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("artifacts",type=Path);p.add_argument("output",type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    r=run(a.artifacts)
    for name,d in r.items():d.to_csv(a.output/(name+".csv"),index=False)
    primary="distance=='held_block' and q==0.95 and scope=='all'"
    late=" and experiment=='ssp585' and period=='2081-2100'"
    print("STOCK");print(r["stock"].query(primary).round(4).to_string(index=False))
    print("LOCAL LATE");print(r["local"].query(primary+late).round(4).to_string(index=False))
    print("QUARTILES LATE");print(r["quartiles"].query(primary+late).round(4).to_string(index=False))
    print("TRAITS LATE");print(r["traits"].query(primary+late).round(4).to_string(index=False))
    print("CONSENSUS");print(r["consensus"].query(primary).round(4).to_string(index=False))
    print("SPECIES LATE");print(r["species"].query(primary+late).round(4).to_string(index=False))
