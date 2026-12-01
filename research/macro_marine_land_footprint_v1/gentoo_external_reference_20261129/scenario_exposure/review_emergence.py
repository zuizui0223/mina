"""Post-estimation review of frozen sensitivity designs and conservative paired delays."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

MODELS=["ACCESS-CM2","BCC-CSM2-MR","CESM2"]
EXPS=["ssp245","ssp585"]
COHORTS=["all_coast","recorded_any","recorded_ADPE","recorded_CHPE","recorded_GEPE"]
CENSOR=2096

def run(root,out):
    out.mkdir(parents=True,exist_ok=True)
    pairs=pd.read_csv(root/"paired_delay_summary.csv")
    ens=pd.read_csv(root/"ensemble_summary.csv")
    d=pd.read_csv(root/"tile_events.csv")
    keys=["mode","q","scope","cohort"]
    p=pairs.query("model=='all_three_direction'").copy()
    a=ens.pivot(index=keys,columns="experiment",values=["confirmed_all_2050_n","confirmed_all_2070_n","confirmed_all_2096_n","permanent_all_2096_n"])
    for metric in ["confirmed_all_2050_n","confirmed_all_2070_n","confirmed_all_2096_n","permanent_all_2096_n"]:
        s=a[metric]["ssp585"]-a[metric]["ssp245"]
        p=p.merge(s.rename(metric+"_delta").reset_index(),on=keys,validate="one_to_one")
    p.to_csv(out/"timing_sensitivity.csv",index=False)
    cols=["n","high_earlier_all_n","high_earlier_all_pct","moderate_earlier_all_n","confirmed_all_2050_n_delta","confirmed_all_2070_n_delta","confirmed_all_2096_n_delta","permanent_all_2096_n_delta"]
    print("SENSITIVITY_RANGES\n"+p.groupby(["cohort","scope"])[cols].agg(["min","max"]).round(2).to_string())
    results=[];tileout=[]
    for (mode,q),g in d.groupby(["mode","q"]):
        a=g.pivot(index="tile",columns=["model","experiment"],values="onset").reindex(columns=pd.MultiIndex.from_product([MODELS,EXPS],names=["model","experiment"]))
        meta=g.drop_duplicates("tile").set_index("tile").loc[a.index]
        assert len(meta)==1401 and len(g)==1401*6
        assert g.status.isin(["event","right_censored","unsupported"]).all()
        lo=a.xs("ssp245",axis=1,level="experiment").to_numpy(float)
        hi=a.xs("ssp585",axis=1,level="experiment").to_numpy(float)
        common=meta.common_complete.to_numpy(bool)
        valid=np.isfinite(hi)&(np.isfinite(lo)&(lo>hi)|~np.isfinite(lo))&common[:,None]
        delta=np.where(np.isfinite(lo)&np.isfinite(hi),lo-hi,np.where(np.isfinite(hi)&~np.isfinite(lo),CENSOR+1-hi,np.nan))
        all_later=valid.all(axis=1)
        lower=np.where(all_later,np.min(delta,axis=1),np.nan)
        all_exact=all_later&np.isfinite(lo).all(axis=1)
        meta["all_three_high_earlier"]=all_later
        meta["all_three_delay_lower_bound_years"]=lower
        meta["all_three_exact"]=all_exact
        meta["unanimous_onset_245"]=np.where(np.isfinite(lo).all(axis=1),np.max(lo,axis=1),np.nan)
        meta["unanimous_onset_585"]=np.where(np.isfinite(hi).all(axis=1),np.max(hi,axis=1),np.nan)
        meta["x3031_km"]=-3500+(meta.index.to_numpy(int)%700+.5)*10
        meta["y3031_km"]=3500-(meta.index.to_numpy(int)//700+.5)*10
        tileout.append(meta.reset_index()[["tile","block","rock_area_m2","mode","q","recorded_any","recorded_ADPE","recorded_CHPE","recorded_GEPE","historical_novel","common_complete","common_unclipped","all_three_high_earlier","all_three_delay_lower_bound_years","all_three_exact","unanimous_onset_245","unanimous_onset_585","x3031_km","y3031_km"]])
        for scope,scopeflag in [("all_complete",common),("historical_non_novel",common&~meta.historical_novel.to_numpy(bool)),("common_unclipped",meta.common_unclipped.to_numpy(bool)),("historical_non_novel_unclipped",meta.common_unclipped.to_numpy(bool)&~meta.historical_novel.to_numpy(bool))]:
            for cohort in COHORTS:
                k=scopeflag&(np.ones(len(meta),bool) if cohort=="all_coast" else meta[cohort].to_numpy(bool))
                f=k&all_later;v=lower[f]
                expected=p.query("mode==@mode and q==@q and scope==@scope and cohort==@cohort")
                assert len(expected)==1 and int(expected.n.iloc[0])==k.sum() and int(expected.high_earlier_all_n.iloc[0])==f.sum()
                results.append(dict(mode=mode,q=q,scope=scope,cohort=cohort,n=int(k.sum()),unanimous_delay_n=int(f.sum()),all_exact_n=int((k&all_exact).sum()),at_least_5y_n=int((f&(lower>=5)).sum()),at_least_10y_n=int((f&(lower>=10)).sum()),median_lower_bound=float(np.median(v)) if len(v) else np.nan,min_lower_bound=float(v.min()) if len(v) else np.nan,max_lower_bound=float(v.max()) if len(v) else np.nan))
    res=pd.DataFrame(results);tiles=pd.concat(tileout,ignore_index=True)
    res.to_csv(out/"conservative_delay_summary.csv",index=False);tiles.to_csv(out/"tile_timing.csv",index=False)
    print("DELAY_PRIMARY\n"+res.query("mode=='held_block' and q==.95")[["scope","cohort","n","unanimous_delay_n","all_exact_n","at_least_5y_n","at_least_10y_n","median_lower_bound","min_lower_bound","max_lower_bound"]].to_string(index=False))
    primary=tiles.query("mode=='held_block' and q==.95")
    fig,axs=plt.subplots(1,3,figsize=(14,5),layout="constrained")
    for ax,e in zip(axs[:2],["245","585"]):
        c="unanimous_onset_"+e
        u=primary.loc[primary[c].notna()];v=primary.loc[primary[c].isna()]
        ax.scatter(v.x3031_km,v.y3031_km,c="#d0d0d0",s=5)
        sc=ax.scatter(u.x3031_km,u.y3031_km,c=u[c],vmin=2034,vmax=2096,cmap="viridis_r",s=8)
        ax.set_title("SSP"+("2-4.5" if e=="245" else "5-8.5")+" unanimous onset")
    fig.colorbar(sc,ax=axs[:2],shrink=.65,label="Latest confirmed onset among 3 models (window end year)")
    ax=axs[2];u=primary.loc[primary.all_three_high_earlier];v=primary.loc[~primary.all_three_high_earlier]
    ax.scatter(v.x3031_km,v.y3031_km,c="#d0d0d0",s=5)
    sc=ax.scatter(u.x3031_km,u.y3031_km,c=u.all_three_delay_lower_bound_years,vmin=1,cmap="plasma",s=9)
    ax.set_title("All 3 models: later under SSP2-4.5")
    fig.colorbar(sc,ax=ax,shrink=.65,label="Minimum known delay across models (years)")
    for ax in axs:
        r=primary.loc[primary.recorded_any]
        ax.scatter(r.x3031_km,r.y3031_km,s=16,facecolors="none",edgecolors="black",linewidths=.45)
        ax.set_aspect("equal");ax.set_xlabel("EPSG:3031 x (km)");ax.set_ylabel("y (km)")
    fig.suptitle("Conditional marine novelty, not biological forecasts. Black rings: recorded breeding tiles.")
    fig.savefig(out/"emergence_geography.png",dpi=200,bbox_inches="tight");plt.close(fig)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("out",type=Path);a=p.parse_args();run(a.root,a.out)
