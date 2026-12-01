"""Geographic figure polish only: fixed v02 numerical evidence; no new modeling."""
import argparse,hashlib,zipfile
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from pyproj import Transformer, Geod
PIN="13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060"
COL=["#367c90","#b45743"];E=["ssp245","ssp585"];PER=["2041-2060","2081-2100"]
GEO=Transformer.from_crs(4326,6932,always_xy=True)
GRID=Transformer.from_crs(3031,6932,always_xy=True)
def save(fig,out,name):
    for ext in ["png","svg"]:fig.savefig(out/(name+"."+ext),dpi=300,bbox_inches="tight")
    plt.close(fig)
def xy(tile):
    tile=np.asarray(tile);x=-3500000+(tile%700+.5)*10000;y=3500000-(tile//700+.5)*10000
    u,v=GRID.transform(x,y);return np.asarray(u)/1000,np.asarray(v)/1000
def geo(lon,lat):
    x,y=GEO.transform(lon,lat);return np.asarray(x)/1000,np.asarray(y)/1000
def map_points(ax,tile,values,title,rings):
    for lat in [-80,-70,-60]:
        l=np.linspace(-180,180,361);x,y=geo(l,np.full_like(l,lat));ax.plot(x,y,lw=.55,color="#c7cbd0",zorder=0)
        x,y=geo(38,lat);ax.text(float(x)+32,float(y)+30,f"{abs(lat)}°S",fontsize=7,color="#666b73",ha="left",va="bottom",zorder=1)
    for lon in range(-180,180,45):
        a=np.linspace(-90,-60,61);x,y=geo(np.full_like(a,lon),a);ax.plot(x,y,lw=.5,color="#d8dbe0",zorder=0)
        if lon in [-180,-90,0,90]:
            x,y=geo(lon,-58.0);label="180°" if lon==-180 else ("0°" if lon==0 else f"{abs(lon)}°{'E' if lon>0 else 'W'}")
            ax.text(float(x),float(y),label,ha="center",va="center",fontsize=8,color="#555b64")
    x,y=xy(tile);sc=ax.scatter(x,y,c=values,s=9,cmap="viridis",vmin=0,vmax=1,linewidths=0,zorder=2)
    ax.scatter(x[rings],y[rings],s=20,facecolors="none",edgecolors="#222222",linewidths=.55,zorder=3)
    ax.set(xlim=(-3700,3700),ylim=(-3700,3700),aspect="equal");ax.axis("off")
    ax.set_title(title,loc="left",fontweight="bold",fontsize=10)
    # Representative local east-west geodesic reference length at 70 S.
    # Equal-area display does not preserve distance globally.
    geod=Geod(ellps="WGS84")
    lon2,lat2,_=geod.fwd(0.,-70.,90.,1_000_000.)
    x1,y1=geo(0.,-70.);x2,y2=geo(lon2,lat2)
    length=float(np.hypot(x2-x1,y2-y1))
    assert 850<length<1150
    start=-3350.; yy=-3250.
    ax.plot([start,start+length],[yy,yy],color="#42474e",lw=2,zorder=5,solid_capstyle="butt")
    ax.text(start+length/2,yy-110,"1,000 km at 70°S",ha="center",va="top",fontsize=7,color="#42474e",zorder=5)
    return sc
def one(p,**keys):
    for k,v in keys.items():p=p.loc[p[k]==v]
    assert len(p)==1,(keys,len(p));return p.iloc[0]
def run(evidence,framezip,out):
    out.mkdir(parents=True,exist_ok=True)
    assert hashlib.sha256(framezip.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(framezip) as z:
        assert z.testzip() is None
        f=pd.read_csv(z.open("opportunity_tiles.csv")).query("band_km==5")
    assert len(f)==1722 and f.tile.is_unique
    P=pd.read_csv(evidence/"paired_period_summary.csv");M=pd.read_csv(evidence/"per_model_period.csv")
    tilep=pd.read_csv(evidence/"primary_tile_periods.csv");curves=pd.read_csv(evidence/"primary_curves.csv")
    q=P.query("roster=='expanded_common' and mode=='held_block' and q==.95 and agreement==.8 and weighting=='model_equal'")
    late=tilep.loc[tilep.period==PER[1]].sort_values("tile").merge(f[["tile","recorded_ADPE","recorded_CHPE","recorded_GEPE"]],on="tile",validate="one_to_one")
    sel=late.common.to_numpy(bool);rec=late[["recorded_ADPE","recorded_CHPE","recorded_GEPE"]].any(axis=1).to_numpy(bool)
    assert len(late)==1401 and sel.sum()==1362 and (rec&sel).sum()==108
    plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,"svg.fonttype":"none"})
    fig,ax=plt.subplots(2,2,figsize=(12.5,10),layout="constrained")
    for a,col,title in [(ax[0,0],"model_frac_245","a  SSP2-4.5, 2081–2100"),(ax[0,1],"model_frac_585","b  SSP5-8.5, 2081–2100")]:
        sc=map_points(a,late.tile[sel],late[col][sel],title,rec[sel])
    fig.colorbar(sc,ax=ax[0,:].tolist(),shrink=.72,label="Fraction of 27 models flagging joint novelty")
    a=ax[1,0];d=q.query("scope=='complete' and cohort=='all_coast'").sort_values("period");assert len(d)==2
    xx=np.arange(2)
    for i,(k,l) in enumerate([("moderate_area_pct","SSP2-4.5"),("high_area_pct","SSP5-8.5")]):
        bars=a.bar(xx+(i-.5)*.31,d[k],width=.30,color=COL[i],label=l);a.bar_label(bars,fmt="%.1f",padding=2)
    a.set(xticks=xx,xticklabels=PER,ylabel="Agreed mapped-rock area (%)",ylim=(0,65));a.legend(frameon=False);a.set_title("c  At least 22 of 27 models",loc="left",fontweight="bold")
    a=ax[1,1];m=M.query("roster=='expanded_common' and period=='2081-2100'").pivot(index="model",columns="experiment",values="area_pct").sort_values("ssp245")
    assert len(m)==27 and (m.ssp585>m.ssp245).all()
    for r in m.itertuples():
        a.plot([0,1],[r.ssp245,r.ssp585],color="#929ca1",lw=.9,alpha=.78);a.scatter([0,1],[r.ssp245,r.ssp585],c=COL,s=15)
    a.set(xticks=[0,1],xticklabels=["SSP2-4.5","SSP5-8.5"],ylabel="Model-specific mapped-rock area (%)",ylim=(0,100));a.set_title("d  27 paired model contrasts",loc="left",fontweight="bold")
    save(fig,out,"Fig3_expanded_coastal_novelty")
    fig,ax=plt.subplots(1,3,figsize=(13.6,4.9),layout="constrained")
    sc=map_points(ax[0],late.tile[sel],late.model_frac_585[sel],"a  Recorded breeding geography",rec[sel])
    fig.colorbar(sc,ax=ax[0],shrink=.64,label="Model fraction, late SSP5-8.5")
    cohorts=["recorded_ADPE","recorded_CHPE","recorded_GEPE"];labels=["Adélie","Chinstrap","Gentoo"]
    for a,p,title in [(ax[1],PER[0],"b  2041–2060"),(ax[2],PER[1],"c  2081–2100")]:
        rows=[one(q,scope="complete",cohort=k,period=p) for k in cohorts]
        for i,(col,l) in enumerate([("moderate_n_flag","SSP2-4.5"),("high_n_flag","SSP5-8.5")]):
            yy=[100*r[col]/r.n for r in rows];bar=a.bar(np.arange(3)+(i-.5)*.33,yy,width=.32,color=COL[i],label=l);a.bar_label(bar,labels=[f"{int(r[col])}/{int(r.n)}" for r in rows],padding=2,fontsize=8)
        a.set(xticks=np.arange(3),xticklabels=labels,ylim=(0,115),ylabel="Recorded tiles with ≥80% agreement (%)");a.set_title(title,loc="left",fontweight="bold");a.legend(frameon=False,fontsize=8)
    fig.suptitle("Recorded-range exposure; species labels overlap. Late unclipped support: 14 Adélie, 0 chinstrap, 0 gentoo.",fontsize=11)
    save(fig,out,"Fig4_expanded_recorded_ranges")
    fig,ax=plt.subplots(1,3,figsize=(14.8,5),layout="constrained")
    for a,cohort,title in [(ax[0],"all_coast","a  Coastal onset"),(ax[2],"recorded_any","c  Recorded breeding onset")]:
        for scope,ls in [("complete","-"),("all_window_unclipped","--")]:
            for i,e in enumerate(E):
                d=curves.query("scope==@scope and cohort==@cohort and experiment==@e").sort_values("year")
                assert len(d)==63 and d.n.nunique()==1
                a.step(d.year,100*d.n_onset/d.n,where="post",color=COL[i],ls=ls,lw=1.8,label=f"{['SSP2-4.5','SSP5-8.5'][i]} (n={int(d.n.iloc[0])})")
        a.set(xlim=(2034,2096),ylim=(0,100),xticks=[2034,2050,2070,2096],ylabel="Cumulative agreed onset (%)",xlabel="20-year window end year")
        a.legend(frameon=False,fontsize=8);a.set_title(title,loc="left",fontweight="bold")
    a=ax[1];sc=map_points(a,late.tile[sel],late.earlier_frac[sel],"b  Earlier high-emissions onset",rec[sel]);fig.colorbar(sc,ax=a,shrink=.66,label="Fraction of paired model comparisons")
    assert int((late.earlier_frac[sel]>=.8-1e-12).sum())==16
    save(fig,out,"Fig5_expanded_timing")
    print("DDI_GEOGRAPHIC_FIGURE_PASS: three PNG/SVG pairs; unchanged fixed summaries; local geodesic scale reference.")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for s in ["evidence","framezip","out"]:p.add_argument(s,type=Path)
    a=p.parse_args();run(a.evidence,a.framezip,a.out)
