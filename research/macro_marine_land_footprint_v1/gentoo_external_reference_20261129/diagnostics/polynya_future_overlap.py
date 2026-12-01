import argparse
import itertools
import hashlib
import zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from joint_novelty import KEYS, OBS, FUT, nearest

PINS={
    "polynya":"5f883169cc78726d80f17a9427738a28da87a139233e049fe9201b83795e765f",
    "future":"bac958ee1c96168e730a1f5c23c13614da6d3da322d04ee29ee504d857466e94",
    "ACCESS-CM2":"1c7d282e4d77930679b1bd444f624fc7aa513f1f2b70c857e6e8254defb79bd5",
    "BCC-CSM2-MR":"57d1b908cb18a0e8f6cd4a3fab116220915e28daacf707bb7639629c87c7cca3",
    "CESM2":"f514be11e1ad3d175631a994a326981e6ddd11d75c5ff661212f10c082b2ee87",
}
MODES=["shared_aug_oct","winter_vs_aug_nov"]
FEATURES=["p100_residual_within_block_z","p100"]
MODELS=["ACCESS-CM2","BCC-CSM2-MR","CESM2"]
def read(root,stem,member):
    p=root/(stem+".zip")
    if hashlib.sha256(p.read_bytes()).hexdigest()!=PINS[stem]:raise ValueError("digest "+stem)
    with zipfile.ZipFile(p) as z:
        if z.testzip() is not None:raise ValueError("CRC "+stem)
        n=[x for x in z.namelist() if Path(x).name==member]
        if len(n)!=1:raise ValueError("member "+member)
        # Preserve serialized binary64 values; default parser may reverse near ties.
        return pd.read_csv(z.open(n[0]), float_precision="round_trip")
def summaries(d,ident,feature,metric,blocks):
    rows=[]
    for b,g in d.groupby("block"):
        if len(g)<5 or g[feature].nunique()<2 or g[metric].nunique()<2:continue
        rho=float(spearmanr(g[feature],g[metric]).statistic)
        if not np.isfinite(rho):raise ValueError("correlation")
        rows.append(rho)
        blocks.append(ident|dict(feature=feature,metric=metric,block=b,n=len(g),rho=rho))
    lo=[np.mean(rows[:i]+rows[i+1:]) for i in range(len(rows))] if len(rows)>1 else []
    return ident|dict(feature=feature,metric=metric,n=len(d),blocks=len(rows),rho=np.mean(rows) if rows else np.nan,positive=sum(v>1e-12 for v in rows),negative=sum(v< -1e-12 for v in rows),lobo_min=min(lo) if lo else np.nan,lobo_max=max(lo) if lo else np.nan)
def quartile(g,feature):
    lo,hi=g[feature].quantile([.25,.75])
    if lo>=hi:return None
    return g[g[feature]<=lo],g[g[feature]>=hi],lo,hi
def rates(g):
    return dict(n=len(g),novel_pct=g.novel.mean()*100,novel_area_pct=np.average(g.novel,weights=g.rock_area_m2)*100,mean_change=g.change.mean(),mean_p100=g.p100.mean())
def run(root):
    panel=read(root,"future","primary_tile_scenarios.csv")
    groups=list(panel.groupby(KEYS))
    expected=set(itertools.product(MODELS,["ssp245","ssp585"],["2041-2060","2081-2100"]))
    if {k for k,g in groups}!=expected:raise ValueError("scenario grid")
    base=groups[0][1].sort_values("tile")
    if len(base)!=1401 or base.block.nunique()!=56 or base.tile.duplicated().any():raise ValueError("frame")
    x=base[OBS].to_numpy(float);mu=x.mean(axis=0);sd=x.std(axis=0);z=(x-mu)/sd
    if not np.isfinite(z).all() or np.any(sd<=0):raise ValueError("baseline")
    b=base.block.to_numpy();masks={"held_block":b[:,None]==b[None,:],"held_tile":np.eye(len(x),dtype=bool)}
    h={k:nearest(z,z,v) for k,v in masks.items()};q={k:np.quantile(v,.95) for k,v in h.items()}
    common={}
    for k,g in groups:
        g=g.sort_values("tile")
        if not np.array_equal(g.tile,base.tile) or not np.array_equal(g.block,b) or not np.allclose(g[OBS+["rock_area_m2","rock_pixels"]],base[OBS+["rock_area_m2","rock_pixels"]],atol=1e-10,rtol=0):raise ValueError("panel mismatch")
        if not g.SIC_clipped.isin([0,1]).all():raise ValueError("clipping")
        common[k[1:]]=common.get(k[1:],np.ones(len(x),bool)) & ~g.SIC_clipped.to_numpy(bool)
    mappings={}
    for m in MODELS:
        t=read(root,m,"mapping.csv")
        if t.tile.duplicated().any() or len(t)!=1722:raise ValueError("native mapping")
        mappings[m]=t[["tile","grid_y","grid_x"]]
    inputs={}
    for mode in MODES:
        p=read(root,"polynya",mode+"_tiles.csv")
        if len(p)!=1525 or p.tile.duplicated().any() or p.block.nunique()!=57:raise ValueError("polynya frame")
        fields=["tile","block","rock_pixels","recorded_ADPE","recorded_CHPE","recorded_GEPE"]+FEATURES
        if not np.isfinite(p[FEATURES]).all().all():raise ValueError("polynya values")
        check=base[["tile","block","rock_pixels"]].merge(p[fields],on=["tile","block","rock_pixels"],validate="one_to_one")
        expected_n=len(set(base.tile)&set(p.tile))
        if len(check)!=expected_n:raise ValueError("key mismatch")
        inputs[mode]=check
        print("SUPPORT",mode,len(check),check.block.nunique(),check[["recorded_ADPE","recorded_CHPE","recorded_GEPE"]].sum().to_dict())
    stats=[];blocks=[];quartiles=[];local=[];species=[];tileout=[]
    for k,g in groups:
        g=g.sort_values("tile");y=g[FUT].to_numpy(float)
        if not np.isfinite(y).all():raise ValueError("future")
        for distance,mask in masks.items():
            f=nearest((y-mu)/sd,z,mask)
            env=base[["tile","block","rock_area_m2"]].copy()
            env["hist"]=h[distance];env["future"]=f;env["change"]=f-h[distance];env["novel"]=(f>q[distance]+1e-12).astype(float)
            env["unclipped"]=common[k[1:]]
            env=env.merge(mappings[k[0]],on="tile",validate="one_to_one")
            if len(env)!=1401:raise ValueError("native match")
            for mode,p in inputs.items():
                d=p.merge(env,on=["tile","block"],validate="one_to_one")
                ident=dict(zip(KEYS,k))|dict(season=mode,distance=distance)
                if distance=="held_block":
                    tileout.append(d.assign(**ident))
                    for feature in FEATURES:
                        qg=quartile(d,feature)
                        if qg:
                            a,c,lo,hi=qg
                            for label,t in [("low",a),("high",c)]:
                                quartiles.append(ident|dict(feature=feature,group=label,lower=lo,upper=hi)|rates(t))
                        for block,v in d.groupby("block"):
                            if len(v)<8:continue
                            qq=quartile(v,feature)
                            if qq:
                                a,c,lo,hi=qq
                                local.append(ident|dict(feature=feature,block=block,n_low=len(a),n_high=len(c),delta_change=c.change.mean()-a.change.mean(),delta_novel_pp=100*(c.novel.mean()-a.novel.mean())))
                    for s in ["ADPE","CHPE","GEPE"]:
                        v=d[d["recorded_"+s]==1]
                        if len(v):species.append(ident|dict(species=s,blocks=v.block.nunique())|rates(v))
                for scope,t in [("all",d),("common_unclipped",d[d.unclipped]),("native_cell_block",d.groupby(["block","grid_y","grid_x"],as_index=False)[FEATURES+["change","future","novel"]].mean())]:
                    for feature in FEATURES:
                        for metric in ["change","future","novel"]:
                            stats.append(summaries(t,ident|dict(scope=scope),feature,metric,blocks))
    return {k:pd.DataFrame(v) for k,v in [("summary",stats),("blocks",blocks),("quartiles",quartiles),("local_quartiles",local),("species",species)]}|{"tiles":pd.concat(tileout,ignore_index=True)}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("artifacts",type=Path);p.add_argument("output",type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    out=run(a.artifacts)
    for name,d in out.items():d.to_csv(a.output/(name+".csv"),index=False)
    s=out["summary"];late="experiment=='ssp585' and period=='2081-2100'"
    print("LATE CHANGE");print(s.query(late+" and metric=='change'").round(4).to_string(index=False))
    print("ALL PRIMARY");print(s.query("season=='shared_aug_oct' and distance=='held_block' and scope=='all' and feature=='p100_residual_within_block_z' and metric=='change'").round(4).to_string(index=False))
    print("LATE RAW QUARTILES");print(out["quartiles"].query(late+" and season=='shared_aug_oct' and feature=='p100'").round(4).to_string(index=False))
    print("LATE LOCAL QUARTILES");print(out["local_quartiles"].query(late+" and season=='shared_aug_oct'").groupby(["model","feature"]).agg(blocks=("block","size"),change=("delta_change","mean"),novel_pp=("delta_novel_pp","mean")).round(4).to_string())
    print("LATE SPECIES");print(out["species"].query(late+" and season=='shared_aug_oct'").round(4).to_string(index=False))
