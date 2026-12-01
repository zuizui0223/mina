"""Render Fig. 5 exclusively from the verified annual emergence and timing review artifacts."""
import argparse, hashlib, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyproj import Transformer

PINS={"emergence.zip":"e9283793d610fd6c6373f3dbe88f2133c02a7e1b34111965e20e86d195039883","timing.zip":"63eae68747e7ed0e9dce417e81dc534755f0abf542ff90265980658e56bdc6dc"}
MODELS=["ACCESS-CM2","BCC-CSM2-MR","CESM2"]
EXPS=["ssp245","ssp585"]
YEARS=np.arange(2034,2097)
COLORS={"ssp245":"#327c8a","ssp585":"#ae594a"}

def checked(root,name):
    p=root/name
    assert hashlib.sha256(p.read_bytes()).hexdigest()==PINS[name],name
    z=zipfile.ZipFile(p)
    assert z.testzip() is None
    for line in z.read("SHA256SUMS").decode().splitlines():
        digest,member=line.split(maxsplit=1)
        assert hashlib.sha256(z.read(member)).hexdigest()==digest,member
    return z

def main(root,out):
    out.mkdir(parents=True,exist_ok=True)
    with checked(root,"emergence.zip") as ez,checked(root,"timing.zip") as tz:
        d=pd.read_csv(ez.open("tile_events.csv")).query("mode=='held_block' and q==.95")
        p=pd.read_csv(tz.open("tile_timing.csv")).query("mode=='held_block' and q==.95").sort_values("tile")
        ref=pd.read_csv(ez.open("ensemble_summary.csv")).query("mode=='held_block' and q==.95")
        delay=pd.read_csv(tz.open("conservative_delay_summary.csv")).query("mode=='held_block' and q==.95")
    assert len(p)==1401 and len(d)==1401*6 and p.tile.is_unique
    a=d.pivot(index="tile",columns=["model","experiment"],values="onset").reindex(columns=pd.MultiIndex.from_product([MODELS,EXPS],names=["model","experiment"])).loc[p.tile]
    assert a.shape==(1401,6) and np.array_equal(a.index,p.tile)
    masks={"all_complete":p.common_complete.to_numpy(bool),"common_unclipped":p.common_unclipped.to_numpy(bool)}
    cohorts={"all_coast":np.ones(len(p),bool),"recorded_any":p.recorded_any.to_numpy(bool)}
    assert [m.sum() for m in masks.values()]==[1401,754]
    assert [(m&cohorts["recorded_any"]).sum() for m in masks.values()]==[108,35]
    curves=[]
    fig,axs=plt.subplots(1,3,figsize=(14.5,4.9),gridspec_kw={"width_ratios":[1,1.1,1]},layout="constrained")
    for ax,cohort in zip([axs[0],axs[2]],["all_coast","recorded_any"]):
        for scope,mask in masks.items():
            k=mask&cohorts[cohort];n=int(k.sum())
            for e in EXPS:
                vals=a.xs(e,axis=1,level="experiment").to_numpy(float)
                counts=np.array([(k&np.all(np.isfinite(vals)&(vals<=yr),axis=1)).sum() for yr in YEARS])
                assert (np.diff(counts)>=0).all()
                row=ref.query("scope==@scope and cohort==@cohort and experiment==@e")
                assert len(row)==1 and int(row.n.iloc[0])==n
                for yr in (2050,2070,2096):
                    assert counts[yr-2034]==int(row[f"confirmed_all_{yr}_n"].iloc[0])
                curves.extend(dict(cohort=cohort,scope=scope,experiment=e,year=int(y),n=n,count=int(c),pct=float(100*c/n)) for y,c in zip(YEARS,counts))
                label=("SSP2-4.5" if e=="ssp245" else "SSP5-8.5")+f" (n={n})"
                ax.step(YEARS,100*counts/n,where="post",color=COLORS[e],ls="-" if scope=="all_complete" else "--",lw=2,label=label)
        ax.set(xlim=(2034,2096),ylim=(0,100),xticks=[2034,2050,2070,2096],ylabel="Cumulative all-model onset (%)",xlabel="20-year window end year")
        ax.legend(loc="upper left",fontsize=8,frameon=False)
        ax.spines[["top","right"]].set_visible(False)
    axs[0].set_title("a  All coastal tiles",loc="left",fontweight="bold")
    axs[2].set_title("c  Recorded breeding tiles",loc="left",fontweight="bold")
    ax=axs[1]
    # Geometric centres only; use equal-area coordinates for geographic display.
    tr=Transformer.from_crs(3031,6932,always_xy=True)
    xx,yy=tr.transform(p.x3031_km.to_numpy()*1000,p.y3031_km.to_numpy()*1000)
    xx=np.asarray(xx)/1000;yy=np.asarray(yy)/1000
    f=p.all_three_high_earlier.to_numpy(bool);recorded=p.recorded_any.to_numpy(bool)
    assert f.sum()==224 and (f&recorded).sum()==18
    v=p.all_three_delay_lower_bound_years.to_numpy(float)
    assert np.isfinite(v[f]).all() and np.isnan(v[~f]).all()
    assert (f&(v>=5)).sum()==139 and (f&(v>=10)).sum()==79
    assert (f&recorded&(v>=5)).sum()==9 and (f&recorded&(v>=10)).sum()==5
    for scope,mask in masks.items():
        for cohort,g in cohorts.items():
            k=mask&g
            row=delay.query("scope==@scope and cohort==@cohort")
            assert len(row)==1 and int(row.n.iloc[0])==k.sum()
            assert int(row.unanimous_delay_n.iloc[0])==(k&f).sum()
    ax.scatter(xx[~f],yy[~f],s=5,color="#cbd0d2",linewidths=0)
    c=ax.scatter(xx[f],yy[f],c=v[f],s=10,cmap="viridis",vmin=1,vmax=21,linewidths=0)
    ax.scatter(xx[recorded],yy[recorded],s=14,facecolors="none",edgecolors="#222222",linewidths=.45)
    ax.set(aspect="equal",xlabel="EPSG:6932 x (km)",ylabel="y (km)")
    ax.tick_params(labelsize=8)
    ax.set_title("b  Unanimous earlier high-emissions onset",loc="left",fontweight="bold",fontsize=10)
    fig.colorbar(c,ax=ax,shrink=.63,label="Minimum known delay under SSP2-4.5 (years)")
    pd.DataFrame(curves).to_csv(out/"Fig5_curve_values.csv",index=False)
    fig.savefig(out/"Fig5_novelty_timing.png",dpi=240,bbox_inches="tight")
    fig.savefig(out/"Fig5_novelty_timing.svg",bbox_inches="tight")
    plt.close(fig)
    print("FIG5_PASS 1401/754 coast; 108/35 recorded; all 24 milestone checks; 224/18 delays; 139/79 coast >=5/10y")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("out",type=Path);a=p.parse_args();main(a.root,a.out)
