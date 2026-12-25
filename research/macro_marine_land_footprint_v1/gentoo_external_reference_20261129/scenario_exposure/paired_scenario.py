"""Frozen paired-scenario contrast. Source-only replay; no demographic outcome."""
import argparse
import itertools
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from pyproj import Proj, Transformer
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"diagnostics"))
from thermal_gap import source
from joint_novelty import KEYS, OBS, FUT, nearest

MODELS=["ACCESS-CM2","BCC-CSM2-MR","CESM2"]
EXPS=["ssp245","ssp585"]
PERIODS=["2041-2060","2081-2100"]
LABELS=["recorded_ADPE","recorded_CHPE","recorded_GEPE"]
CATS=["shared","unanimous_high_only","unanimous_moderate_only","neither","model_disagreement"]
BIN=["shared_all","high_only_all","moderate_only_all","neither_all"]

def classify(l,h):
    l=np.asarray(l);h=np.asarray(h)
    if l.shape!=h.shape or not np.isin(l,[0,1,2,3]).all() or not np.isin(h,[0,1,2,3]).all():
        raise ValueError("Invalid flags")
    strict=np.select([(l==3)&(h==3),(l==0)&(h==3),(l==3)&(h==0),(l==0)&(h==0)],CATS[:4],default=CATS[4])
    binary=np.select([(l==3)&(h==3),(l!=3)&(h==3),(l==3)&(h!=3)],BIN[:3],default=BIN[3])
    return strict,binary

def self_test():
    l,h=np.array(list(itertools.product(range(4),repeat=2))).T
    s,b=classify(l,h)
    assert [(s==c).sum() for c in CATS]==[1,1,1,1,12]
    assert [(b==c).sum() for c in BIN]==[1,3,3,9]
    assert np.array_equal((b==BIN[0])|(b==BIN[1]),h==3)
    assert np.array_equal((b==BIN[0])|(b==BIN[2]),l==3)
    assert ((h==3).sum()-(l==3).sum())==((b==BIN[1]).sum()-(b==BIN[2]).sum())

def measure(g,flag):
    flag=np.asarray(flag,bool)
    if not len(g):return dict(n=0,blocks=0,n_flag=0,area_km2=0.,area_flag_km2=0.,tile_pct=np.nan,area_pct=np.nan,corrected_area_pct=np.nan,block_equal_pct=np.nan)
    w=g.rock_area_m2.to_numpy(float);a=g.corrected_area_m2.to_numpy(float)
    return dict(n=len(g),blocks=g.block.nunique(),n_flag=int(flag.sum()),area_km2=w.sum()/1e6,
        area_flag_km2=w[flag].sum()/1e6,tile_pct=100*flag.mean(),area_pct=100*np.average(flag,weights=w),
        corrected_area_pct=100*np.average(flag,weights=a),
        block_equal_pct=100*pd.Series(flag,index=g.index).groupby(g.block).mean().mean())

def run(root,out):
    self_test()
    panel=source(root,"future","primary_tile_scenarios.csv")
    frame=source(root,"frame","opportunity_tiles.csv")
    frame=frame.loc[frame.band_km==5,["tile","block"]+LABELS]
    if frame.tile.duplicated().any():raise ValueError("Duplicate frame label")
    groups={k:g.sort_values("tile").reset_index(drop=True) for k,g in panel.groupby(KEYS)}
    if set(groups)!=set(itertools.product(MODELS,EXPS,PERIODS)):raise ValueError("Incomplete scenario grid")
    base=groups[(MODELS[0],EXPS[0],PERIODS[0])].merge(frame,on=["tile","block"],how="left",validate="one_to_one").sort_values("tile").reset_index(drop=True)
    if len(base)!=1401 or base.block.nunique()!=56 or base.tile.duplicated().any():raise ValueError("Frame")
    if not base[LABELS].isin([0,1]).all().all() or base[LABELS].sum().tolist()!=[31,62,37]:raise ValueError("Species support")
    base["recorded_any"]=base[LABELS].any(axis=1)
    assert base.recorded_any.sum()==108
    tile=base.tile.to_numpy(int)
    assert np.array_equal(tile,base.tile.to_numpy()) and ((tile>=0)&(tile<490000)).all()
    base["x3031"]=-3500000+(tile%700+.5)*10000
    base["y3031"]=3500000-(tile//700+.5)*10000
    base["lon"],base["lat"]=Transformer.from_crs(3031,4326,always_xy=True).transform(base.x3031.to_numpy(),base.y3031.to_numpy())
    scale=Proj("EPSG:3031").get_factors(base.lon.to_numpy(),base.lat.to_numpy()).areal_scale
    base["corrected_area_m2"]=base.rock_area_m2/scale
    assert np.isfinite(base.corrected_area_m2).all() and (base.corrected_area_m2>0).all()
    assert abs(base.rock_area_m2.sum()/1e6-3082.845053725537)<1e-5
    x=base[OBS].to_numpy(float);mu=x.mean(axis=0);sd=x.std(axis=0);z=(x-mu)/sd
    if not np.isfinite(z).all() or np.any(sd<=0):raise ValueError("Baseline")
    masks={"held_block":base.block.to_numpy()[:,None]==base.block.to_numpy()[None,:],"held_tile":np.eye(len(base),dtype=bool)}
    for k,g in groups.items():
        if not np.array_equal(g.tile,base.tile) or not np.array_equal(g.block,base.block) or not np.allclose(g[OBS+["rock_area_m2"]],base[OBS+["rock_area_m2"]],rtol=0,atol=1e-10):raise ValueError("Panel mismatch")
        if not np.isfinite(g[FUT].to_numpy()).all() or not g.SIC_clipped.isin([0,1]).all():raise ValueError("Future support")
    summary=[];detail=[]
    for mode,mask in masks.items():
        hist=nearest(z,z,mask)
        dist={k:nearest((g[FUT].to_numpy(float)-mu)/sd,z,mask) for k,g in groups.items()}
        for q in [.90,.95,.99]:
            th=np.quantile(hist,q);hn=hist>th+1e-12
            if mode=="held_block" and q==.95:
                assert abs(th-.414834)<.000002,(th,"Historical threshold")
            for period in PERIODS:
                a=base[["tile","block","rock_area_m2","corrected_area_m2","x3031","y3031","lon","lat","recorded_any"]+LABELS].copy()
                a["historical_distance"]=hist;a["historical_novel"]=hn
                clip=[]
                for exp in EXPS:
                    f=[]
                    for m in MODELS:
                        k=(m,exp,period);d=dist[k];flag=d>th+1e-12
                        a[exp+"_"+m+"_distance"]=d;a[exp+"_"+m+"_novel"]=flag
                        a[exp+"_"+m+"_SIC_clipped"]=groups[k].SIC_clipped.to_numpy(bool)
                        clip.append(groups[k].SIC_clipped.to_numpy(bool));f.append(flag)
                    a[exp+"_count"]=np.stack(f).sum(axis=0)
                a["common_unclipped"]=~np.stack(clip).any(axis=0)
                l=a.ssp245_count.to_numpy();h=a.ssp585_count.to_numpy()
                a["strict"],a["binary"]=classify(l,h)
                a["period"]=period;a["mode"]=mode;a["q"]=q;a["threshold"]=th
                if mode=="held_block" and q==.95:
                    expected={"2041-2060":[22.1,22.3],"2081-2100":[29.0,50.2]}[period]
                    got=[measure(a,t==3)["area_pct"] for t in [l,h]]
                    assert all(abs(i-j)<=.051 for i,j in zip(got,expected)),got
                    if period=="2081-2100":
                        assert int((h==3).sum())==740
                        assert [int(((h==3)&a[s]).sum()) for s in LABELS]==[14,62,35]
                    detail.append(a)
                for scope,keep in [("all",np.ones(len(a),bool)),("common_unclipped",a.common_unclipped),("historical_non_novel",~hn)]:
                    for cohort,select in [("all_coast",np.ones(len(a),bool)),("recorded_any",a.recorded_any)]+[(s,a[s]==1) for s in LABELS]:
                        g=a.loc[keep&select]
                        ll=g.ssp245_count.to_numpy();hh=g.ssp585_count.to_numpy()
                        ident=dict(mode=mode,q=q,period=period,scope=scope,cohort=cohort)
                        def add(kind,category,flag,model="all_three"):
                            summary.append(ident|dict(kind=kind,category=category,model=model)|measure(g,flag))
                        for c in CATS:add("strict",c,g.strict==c)
                        for c in BIN:add("binary",c,g.binary==c)
                        for i,j in itertools.product([0,1,3],repeat=2):
                            a1=(ll==i) if i!=1 else ((ll>0)&(ll<3))
                            a2=(hh==j) if j!=1 else ((hh>0)&(hh<3))
                            add("matrix",f"{i if i!=1 else '1-2'}/{j if j!=1 else '1-2'}",a1&a2)
                        add("scenario","ssp245_all",ll==3);add("scenario","ssp585_all",hh==3)
                        for m in MODELS:
                            u=g["ssp245_"+m+"_novel"].to_numpy(bool);v=g["ssp585_"+m+"_novel"].to_numpy(bool)
                            for c,f in zip(BIN,[u&v,~u&v,u&~v,~u&~v]):add("paired_model",c,f,m)
                        if len(g):
                            low=measure(g,ll==3)["area_pct"];high=measure(g,hh==3)["area_pct"]
                            assert abs(high-low-(measure(g,g.binary==BIN[1])["area_pct"]-measure(g,g.binary==BIN[2])["area_pct"]))<1e-9
    result=pd.DataFrame(summary);tiles=pd.concat(detail,ignore_index=True)
    out.mkdir(parents=True,exist_ok=True)
    result.to_csv(out/"summary.csv",index=False)
    tiles.to_csv(out/"tile_contrast.csv",index=False)
    primary=result.query("mode=='held_block' and q==.95 and scope=='all' and kind in ['strict','binary','scenario']")
    primary.to_csv(out/"primary_summary.csv",index=False)
    print(primary[["period","cohort","kind","category","n_flag","n","area_pct","tile_pct","corrected_area_pct"]].round(3).to_string(index=False))
    colors=["#a34a3b","#e2a83b","#7253a0","#397b91","#b4b4b4"]
    titles=["Both scenarios: all three","High only: 0 to 3","Moderate only: 3 to 0","Neither: 0 to 0","Other / disagreement"]
    fig,axs=plt.subplots(1,2,figsize=(12,7),layout="constrained")
    for ax,period in zip(axs,PERIODS):
        g=tiles.loc[tiles.period==period]
        for cat,color,label in zip(CATS,colors,titles):
            v=g.loc[g.strict==cat];ax.scatter(v.x3031/1e3,v.y3031/1e3,s=7,color=color,label=label)
        u=g.loc[g.recorded_any];ax.scatter(u.x3031/1e3,u.y3031/1e3,s=15,facecolors="none",edgecolors="black",linewidths=.45,label="Recorded breeding tiles")
        ax.set_aspect("equal");ax.set_title(period);ax.set_xlabel("EPSG:3031 x (km)");ax.set_ylabel("y (km)")
    axs[1].legend(fontsize=8,loc="upper left",bbox_to_anchor=(1,1))
    fig.suptitle("Paired CMIP6 marine novelty — fixed coastal rock tiles (not habitat suitability)")
    fig.savefig(out/"paired_scenario_map.png",dpi=180,bbox_inches="tight")
    plt.close(fig)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("artifacts",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    run(a.artifacts,a.output)
