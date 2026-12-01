"""Recompute expanded descriptive range diagnostics and render v0.2 figures from pinned outputs."""
import argparse,json,sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyproj import Transformer
from scipy.spatial.distance import cdist
from native_model_gate import frame,AXES
from freeze_roster import inspect_model
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"diagnostics"))
from joint_novelty import nearest
P95=.95;AGREEMENT=.8;EPS=1e-12
E=["ssp245","ssp585"];PER=["2041-2060","2081-2100"];COL=["#367c90","#b45743"]

def save(fig,out,name):
    fig.savefig(out/(name+".png"),dpi=240,bbox_inches="tight")
    fig.savefig(out/(name+".svg"),bbox_inches="tight")
    plt.close(fig)

def xy(tile):
    tile=np.asarray(tile)
    x=-3500000+(tile%700+.5)*10000;y=3500000-(tile//700+.5)*10000
    a,b=Transformer.from_crs(3031,6932,always_xy=True).transform(x,y)
    return np.asarray(a)/1000,np.asarray(b)/1000

def map_points(ax,tile,values,title,vmin=0,vmax=1,cmap="viridis",rings=None):
    x,y=xy(tile);sc=ax.scatter(x,y,c=values,s=8,cmap=cmap,vmin=vmin,vmax=vmax,linewidths=0)
    if rings is not None:ax.scatter(x[rings],y[rings],s=15,facecolors="none",edgecolors="#222222",linewidths=.45)
    ax.set_aspect("equal");ax.set_xlabel("EPSG:6932 x (km)");ax.set_ylabel("y (km)");ax.set_title(title,loc="left",fontweight="bold",fontsize=10)
    return sc

def one(p,**keys):
    for k,v in keys.items():p=p.loc[p[k]==v]
    assert len(p)==1,(keys,len(p))
    return p.iloc[0]

def diagnostics(root,models,roster,projection,out):
    _,b=frame(root);r=json.loads((roster/"roster.json").read_text());assert r["status"]=="ROSTER_AND_SUPPORT_READY"
    g=pd.read_csv(roster/"common_support.csv").sort_values("tile").reset_index(drop=True)
    assert np.array_equal(g.tile,b.tile);common=g.expanded.to_numpy(bool);assert common.sum()==1362
    x=b[[v+"_observed" for v in AXES]].to_numpy(float);mu=x.mean(0);sd=x.std(0);z=(x-mu)/sd
    blocks=b.block.to_numpy();exclude=blocks[:,None]==blocks[None,:]
    hist=nearest(z,z,exclude);th=np.quantile(hist,.95)
    hist1=nearest(z[:,[0]],z[:,[0]],exclude);th1=np.quantile(hist1,.95)
    assert abs(th-.4148342151263905)<1e-10
    xmin=x.min(0);xmax=x.max(0);q=[]
    def row(y,model,e,period):
        zz=(y-mu)/sd
        joint=nearest(zz[common],z,exclude[common])>th+EPS
        sic=nearest(zz[common][:,[0]],z[:,[0]],exclude[common])>th1+EPS
        marginal=((y[common]<xmin)|(y[common]>xmax)).any(1)
        cats=[joint&~marginal,~joint&marginal,joint&marginal,~joint&~marginal]
        assert (np.stack(cats).sum(0)==1).all()
        n=int(common.sum());within=int((~marginal).sum());w=b.rock_area_m2.to_numpy()[common]
        d=dict(model=model,experiment=e,period=period,n=n,within_n=within,joint_n=int(joint.sum()),sic_n=int(sic.sum()),conditional_joint_pct=float(100*joint[~marginal].mean()) if within else np.nan)
        for name,f in zip(["joint_only","marginal_only","both","neither","joint_not_sic","sic_not_joint","sic_joint_both","sic_joint_neither"],cats+[joint&~sic,sic&~joint,sic&joint,~sic&~joint]):
            d[name+"_n"]=int(f.sum());d[name+"_pct"]=float(100*f.mean());d[name+"_area_pct"]=float(100*np.average(f,weights=w))
        return d,joint
    h,_=row(x,"observed","historical","1995-2014");q.append(h)
    flags={p:{e:[] for e in E} for p in PER}
    mp=pd.read_csv(projection/"per_model_period.csv").query("roster=='expanded_common'")
    for a in r["accepted"]:
        m=a["model"];info,mapd,ann,hist,ok=inspect_model(models/a["folder"],b)
        assert ok[common].all()
        lookup={c:i for i,c in enumerate(zip(ann["grid_y"],ann["grid_x"]))};ix=[lookup[c] for c in zip(mapd.grid_y,mapd.grid_x)]
        B=hist.mean(0)
        for e in E:
            a1=np.stack([ann[v+"__"+e][:,ix] for v in AXES],axis=-1)
            for p in PER:
                start=int(p[:4])-2015
                y=x+a1[start:start+20].mean(0)-B
                y[:,0]=np.clip(y[:,0],0,100)
                d,joint=row(y,m,e,p);q.append(d);flags[p][e].append(joint)
                v=one(mp,model=m,experiment=e,period=p)
                assert abs(100*joint.mean()-v.tile_pct)<1e-8,(m,e,p)
    tilep=pd.read_csv(projection/"primary_tile_periods.csv")
    for p in PER:
        s=tilep.loc[tilep.period==p].sort_values("tile")
        assert np.array_equal(s.tile,b.tile) and np.array_equal(s.common.to_numpy(bool),common)
        for e,c in zip(E,["model_frac_245","model_frac_585"]):
            assert np.allclose(np.stack(flags[p][e]).mean(0),s[c].to_numpy()[common],atol=1e-12,rtol=0)
    d=pd.DataFrame(q);d.to_csv(out/"expanded_joint_marginal_sic.csv",index=False)
    cols=["within_n","joint_only_pct","conditional_joint_pct","joint_not_sic_pct","sic_not_joint_pct","joint_n","sic_n"]
    print("MARGINAL_HIST",json.dumps({k:h[k] for k in cols}),flush=True)
    print("MARGINAL_LATE",d.query("experiment=='ssp585' and period=='2081-2100'")[cols].agg(["min","median","max"]).round(4).to_json(),flush=True)
    print("MARGINAL_LATE_DIRECTION",json.dumps({"joint_only_positive":int((d.query("experiment=='ssp585' and period=='2081-2100'").joint_only_n>0).sum()),"joint_only_above_historical":int((d.query("experiment=='ssp585' and period=='2081-2100'").joint_only_pct>h["joint_only_pct"]+1e-12).sum()),"conditional_above_historical":int((d.query("experiment=='ssp585' and period=='2081-2100'").conditional_joint_pct>h["conditional_joint_pct"]+1e-12).sum()),"sic_threshold":float(th1)}),flush=True)
    return b,common,d

def render(root,models,roster,projection,out):
    out.mkdir(parents=True,exist_ok=True);plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,"svg.fonttype":"none"})
    b,common,j=diagnostics(root,models,roster,projection,out)
    P=pd.read_csv(projection/"paired_period_summary.csv");T=pd.read_csv(projection/"onset_summary.csv")
    D=pd.read_csv(projection/"paired_delay_summary.csv");M=pd.read_csv(projection/"per_model_period.csv")
    tilep=pd.read_csv(projection/"primary_tile_periods.csv");curves=pd.read_csv(projection/"primary_curves.csv")
    q=P.query("roster=='expanded_common' and mode=='held_block' and q==.95 and agreement==.8 and weighting=='model_equal'")
    late=tilep.loc[tilep.period==PER[1]].sort_values("tile").reset_index(drop=True);assert np.array_equal(late.tile,b.tile)
    sel=late.common.to_numpy(bool);rec=b.recorded_any.to_numpy(bool);assert np.array_equal(sel,common)
    fig,ax=plt.subplots(2,2,figsize=(12.5,9),layout="constrained")
    for a,col,title in [(ax[0,0],"model_frac_245","a  SSP2-4.5, 2081–2100"),(ax[0,1],"model_frac_585","b  SSP5-8.5, 2081–2100")]:
        sc=map_points(a,late.tile[sel],late[col][sel],title,rings=rec[sel])
    fig.colorbar(sc,ax=ax[0,:].tolist(),shrink=.7,label="Fraction of 27 models flagging joint novelty")
    a=ax[1,0]
    d=q.query("scope=='complete' and cohort=='all_coast'").sort_values("period");assert len(d)==2
    xx=np.arange(2)
    for i,(k,l) in enumerate([("moderate_area_pct","SSP2-4.5"),("high_area_pct","SSP5-8.5")]):
        bars=a.bar(xx+(i-.5)*.31,d[k],width=.30,color=COL[i],label=l)
        a.bar_label(bars,fmt="%.1f",padding=2)
    a.set(xticks=xx,xticklabels=PER,ylabel="Agreed mapped-rock area (%)",ylim=(0,65))
    a.legend(frameon=False);a.set_title("c  At least 22 of 27 models",loc="left",fontweight="bold")
    a=ax[1,1];m=M.query("roster=='expanded_common' and period=='2081-2100'").pivot(index="model",columns="experiment",values="area_pct").sort_values("ssp245")
    assert len(m)==27 and (m.ssp585>m.ssp245).all()
    for i,r in enumerate(m.itertuples()):
        a.plot([0,1],[r.ssp245,r.ssp585],color="#929ca1",lw=.9,alpha=.78);a.scatter([0,1],[r.ssp245,r.ssp585],c=COL,s=15)
    a.set(xticks=[0,1],xticklabels=["SSP2-4.5","SSP5-8.5"],ylabel="Model-specific mapped-rock area (%)",ylim=(0,100))
    a.set_title("d  27 paired model contrasts",loc="left",fontweight="bold")
    save(fig,out,"Fig3_expanded_coastal_novelty")
    fig,ax=plt.subplots(1,3,figsize=(13.6,4.4),layout="constrained")
    a=ax[0];sc=map_points(a,late.tile[sel],late.model_frac_585[sel],"a  Recorded breeding geography",rings=rec[sel])
    fig.colorbar(sc,ax=a,shrink=.63,label="Model fraction, late SSP5-8.5")
    cohorts=["recorded_ADPE","recorded_CHPE","recorded_GEPE"];labels=["Adélie","Chinstrap","Gentoo"]
    for a,p,title in [(ax[1],PER[0],"b  2041–2060"),(ax[2],PER[1],"c  2081–2100")]:
        rows=[one(q,scope="complete",cohort=k,period=p) for k in cohorts]
        for i,(col,l) in enumerate([("moderate_n_flag","SSP2-4.5"),("high_n_flag","SSP5-8.5")]):
            yy=[100*r[col]/r.n for r in rows];bar=a.bar(np.arange(3)+(i-.5)*.33,yy,width=.32,color=COL[i],label=l)
            a.bar_label(bar,labels=[f"{int(r[col])}/{int(r.n)}" for r in rows],padding=2,fontsize=8)
        a.set(xticks=np.arange(3),xticklabels=labels,ylim=(0,115),ylabel="Recorded tiles with ≥80% agreement (%)");a.set_title(title,loc="left",fontweight="bold");a.legend(frameon=False,fontsize=8)
    fig.suptitle("Recorded-range exposure; species labels overlap. Late no-clipping support: 14 Adélie, 0 chinstrap, 0 gentoo.",fontsize=11)
    save(fig,out,"Fig4_expanded_recorded_ranges")
    fig,ax=plt.subplots(1,3,figsize=(14.8,4.7),layout="constrained")
    for a,cohort,title in [(ax[0],"all_coast","a  Coastal onset"),(ax[2],"recorded_any","c  Recorded breeding onset")]:
        for scope,ls in [("complete","-"),("all_window_unclipped","--")]:
            for i,e in enumerate(E):
                d=curves.query("scope==@scope and cohort==@cohort and experiment==@e").sort_values("year")
                assert len(d)==63 and d.n.nunique()==1
                a.step(d.year,100*d.n_onset/d.n,where="post",color=COL[i],ls=ls,lw=1.8,label=f"{['SSP2-4.5','SSP5-8.5'][i]} (n={int(d.n.iloc[0])})")
        a.set(xlim=(2034,2096),ylim=(0,100),xticks=[2034,2050,2070,2096],ylabel="Cumulative agreed onset (%)",xlabel="20-year window end year")
        a.legend(frameon=False,fontsize=8);a.set_title(title,loc="left",fontweight="bold")
    a=ax[1];sc=map_points(a,late.tile[sel],late.earlier_frac[sel],"b  Agreement on earlier high-emissions onset",rings=rec[sel])
    fig.colorbar(sc,ax=a,shrink=.68,label="Fraction of same-model paired comparisons")
    assert int((late.earlier_frac[sel]>=.8-EPS).sum())==16
    save(fig,out,"Fig5_expanded_timing")
    h=pd.read_csv(roster/"historical_common_diagnostics.csv").query("scope=='expanded_common' and weighting=='tile'")
    dc=pd.read_csv(roster/"observed_decade_change_diagnostics.csv").query("scope=='expanded_common' and weighting=='tile'")
    fig,ax=plt.subplots(1,3,figsize=(12,4.2),layout="constrained")
    for a,v,l in zip(ax,AXES,["Sea ice","Surface salinity","Sea temperature"]):
        u=h[h.variable==v];w=dc[dc.variable==v];assert len(u)==len(w)==27
        a.scatter(u.spatial_r,w.set_index("model").loc[u.model].spatial_r,s=23,alpha=.75,color="#367c90")
        a.axhline(0,color="#999999",lw=.8);a.set(xlim=(-.1,1),ylim=(-.7,.8),xlabel="Climatological spatial r",ylabel="Decadal-change spatial r",title=l)
    fig.suptitle("Free-running models versus observed/reanalysis 1995–2014: spatial agreement, not hindcast validation.")
    save(fig,out,"FigS1_historical_validation")
    fig,ax=plt.subplots(1,2,figsize=(11,4.5),layout="constrained");future=j.query("experiment=='ssp585' and period=='2081-2100'")
    h=j.query("experiment=='historical'").iloc[0]
    ax[0].scatter(future.joint_only_pct,future.conditional_joint_pct,color="#367c90",s=25)
    ax[0].axvline(h.joint_only_pct,ls="--",color="#777777");ax[0].axhline(h.conditional_joint_pct,ls="--",color="#777777")
    ax[0].set(xlabel="Joint-only (% of all 1362 tiles)",ylabel="Joint novelty (% within all marginal ranges)",title="a  Marginal-range diagnostic")
    ax[1].scatter(future.joint_not_sic_pct,future.sic_not_joint_pct,color="#b45743",s=25)
    ax[1].set(xlabel="Joint flagged, SIC-only not flagged (%)",ylabel="SIC-only flagged, joint not flagged (%)",title="b  Separately calibrated SIC-only diagnostic")
    save(fig,out,"FigS2_expanded_marginal_sic")
    print("FIGURES_EXPANDED_PASS",json.dumps({"primary":3,"supplementary":2,"model_flags_reconciled":108}),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for s in ["root","models","roster","projection","out"]:p.add_argument(s,type=Path)
    a=p.parse_args();render(a.root,a.models,a.roster,a.projection,a.out)
