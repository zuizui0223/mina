"""Build author-review figures from exact successful analysis artifacts.
No new fits, no outcome-based selection, no replacement of frozen manuscript.
All plot values are exported; numeric claims checked against pinned summaries.
"""
import sys,json,shutil
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patheffects
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
from pyproj import Transformer

plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"axes.titlesize":10,
 "axes.labelsize":9,"xtick.labelsize":8,"ytick.labelsize":8,"axes.spines.top":False,
 "axes.spines.right":False,"figure.dpi":180,"savefig.dpi":300,"svg.fonttype":"none",
 "axes.titlelocation":"left","axes.titleweight":"semibold","legend.fontsize":8,
 "legend.frameon":False,"figure.facecolor":"white","savefig.facecolor":"white"})
CLOW="#007C83"; CHIGH="#C45C38"; COLORS=["#287F83","#9FB9B7","#DBB768","#9E4A44"]
AXCOL=["#7D9DBE","#C66C46","#478C78"]
LATE="2081-2100"; MID="2041-2060"; EXPS=["ssp245","ssp585"]
GROUPS=["all","recorded"]; LABELS={"all":"All coastal tiles (1,334)","recorded":"Recorded breeding tiles (108)"}
def read(root,name,fn="summary.json"):return json.loads((root/name/fn).read_text())
def get(rows,**kw):
    z=[r for r in rows if all(r.get(k)==v for k,v in kw.items())]
    assert len(z)==1,(kw,len(z))
    return z[0]
def close(a,b,tol=1e-9):
    assert np.allclose(a,b,atol=tol,rtol=0),(a,b)
def save(fig,out,name):
    for ext in ("png","svg"):
        fig.savefig(out/f"{name}.{ext}",bbox_inches="tight",pad_inches=.13)
    plt.close(fig)
def panel(ax,label,title):
    ax.set_title(label+"  "+title,loc="left",pad=9)
def percent_axis(ax,lim=(0,100)):
    ax.set_ylim(*lim);ax.set_yticks(np.arange(lim[0],lim[1]+1,20))
    ax.grid(axis="y",alpha=.18);ax.set_axisbelow(True)
def polar_frame(ax):
    tr=Transformer.from_crs(4326,3031,always_xy=True)
    for lat in (-60,-70,-80):
        lon=np.arange(-180,181,2);x,y=tr.transform(lon,np.full_like(lon,lat))
        ax.plot(np.array(x)/1e6,np.array(y)/1e6,color="#D9E0E4",lw=.7,zorder=0)
        if lat!=-60:ax.text(0.06,np.max(np.array(y)/1e6)+.035,f"{abs(lat)}°S",fontsize=6.5,color="#6E7B82")
    for lon,lab in [(0,"0°"),(90,"90°E"),(180,"180°"),(-90,"90°W")]:
        x,y=tr.transform(lon,-60);ax.text(x/1e6*1.07,y/1e6*1.07,lab,ha="center",va="center",fontsize=7,color="#56656B")
    ax.set_xlim(-3.75,3.75);ax.set_ylim(-3.75,3.75);ax.set_aspect("equal");ax.axis("off")

def main(root,out):
    out.mkdir(exist_ok=True,parents=True)
    core=read(root,"common","mapping-100/summary.json");nested=read(root,"nested")
    bid=read(root,"bidirectional");axis=read(root,"axis");gps=read(root,"gps")
    ring=read(root,"ring");hum=read(root,"humble");geo=read(root,"geography")
    robust=read(root,"robust","summary.json") if (root/"robust/summary.json").exists() else None
    for q in (core,nested,bid,axis,gps,ring,hum,geo):assert q["status"]=="EXECUTED"
    assert core["tiles"]==1334 and core["recorded_tiles"]==108 and core["common_centers"]==8148 and len(core["models"])==27
    # Full-roster model means and matched directions from completed artifacts.
    n=pd.read_csv(root/"nested/all_model_nested_summary.csv",dtype={"threshold":str})
    a=pd.read_csv(root/"axis/all_model_axis_summary.csv",dtype={"threshold":str})
    g=pd.read_csv(root/"gps/all_model_gps_accessibility.csv",dtype={"threshold":str})
    assert n.model.nunique()==a.model.nunique()==g.model.nunique()==27
    assert n.institution.nunique()==a.institution.nunique()==g.institution.nunique()==16
    # Replay consistency for every direction, model, scope, period in the common
    # axis, nested and bidirectional endpoint.
    nk=["group","model","institution","scenario","period","direction","threshold"]
    z=n.merge(a[nk+["fail_all"]],on=nk,validate="one_to_one")
    assert len(z)==len(a);close(z.none300,z.fail_all)
    close(n.none300,n.relocated_in_union+n.none_union)
    close(a[["shapley_sic","shapley_sst","shapley_sss"]].sum(1),a.fail_all)
    close(a.single_blocker+a.joint_only,a.fail_all)
    # Exact 27-model tile maps: no interpolation, no invented coast geometry.
    frames=[]
    for p in sorted((root/"shards").glob("*/tile_nested_domain.csv")):
        rec=json.loads((p.parent/"receipt.json").read_text())
        assert rec["status"]=="EXECUTED" and rec["replay_error"]<1e-9
        d=pd.read_csv(p,dtype={"threshold":str},usecols=["tile","model","scenario","period","direction","threshold","none300","none_union","relocated_in_union"])
        frames.append(d[(d.period==LATE)&(d.direction=="reverse")&(d.threshold=="1.0")&(d.scenario.isin(EXPS))])
    assert len(frames)==3
    t=pd.concat(frames,ignore_index=True)
    assert t.groupby(["tile","scenario"]).model.nunique().eq(27).all() and not t.duplicated(["tile","scenario","model"]).any()
    assert t.tile.nunique()==1334 and len(t)==1334*2*27
    t=t.groupby(["tile","scenario"],as_index=False)[["none300","none_union","relocated_in_union"]].mean()
    s=pd.read_csv(root/"common/mapping-100/common_tile_support.csv")
    s=s[s.eligible.astype(bool)][["tile","recorded_any"]]
    assert len(s)==1334 and s.recorded_any.astype(bool).sum()==108
    t=t.merge(s,on="tile",validate="many_to_one")
    t["x_km"]=-3500+(t.tile%700+.5)*10
    t["y_km"]=3500-(t.tile//700+.5)*10
    t.to_csv(out/"figure1_tile_values.csv",index=False)
    for exp in EXPS:
        q=t[t.scenario==exp]
        for group,m in [("all",q),("recorded",q[q.recorded_any.astype(bool)])]:
            rr=get(nested["summary"],group=group,scenario=exp,period=LATE,direction="reverse",threshold="1.0")["model_equal"]
            close(m.none300.mean(),rr["none300"]);close(m.none_union.mean(),rr["none_union"])
    fig,axs=plt.subplots(1,2,figsize=(10.2,5.0),layout="constrained")
    q=t[t.scenario=="ssp585"];rd=q[q.recorded_any.astype(bool)]
    for i,(ax,col,title) in enumerate(zip(axs,["none300","none_union"],["No match within 300 km","No match in sampled coastal domain"])):
        polar_frame(ax);panel(ax,"ab"[i],title)
        sc=ax.scatter(q.x_km/1000,q.y_km/1000,c=q[col]*100,cmap="viridis",norm=Normalize(0,100),s=7.3,linewidths=0)
        ax.scatter(rd.x_km/1000,rd.y_km/1000,facecolors="none",edgecolors="#19282D",s=16,linewidths=.45)
        cb=fig.colorbar(sc,ax=ax,orientation="horizontal",shrink=.72,pad=.025,aspect=28)
        cb.set_label("Reference environments without a match (%)")
    fig.suptitle("Late-century high-emissions exposure | SSP5-8.5",fontsize=12,weight="semibold")
    fig.legend(handles=[Line2D([0],[0],marker="o",linestyle="",markerfacecolor="none",markeredgecolor="#19282D",label="Recorded breeding tile")],loc="outside lower center")
    save(fig,out,"Figure_1_spatial_exposure")
    # Scenario trajectories and model spread, no pseudo-CI.
    q=n[n.group.isin(GROUPS)&n.direction.eq("reverse")&n.scenario.isin(EXPS)&n.period.isin([MID,LATE])&n.threshold.isin(["1.0","historical_Q95"])].copy()
    q.to_csv(out/"figure2_model_values.csv",index=False)
    fig,axs=plt.subplots(2,2,figsize=(10,7.0),layout="constrained")
    for i,(group,ax) in enumerate(zip(GROUPS,axs[0])):
        panel(ax,"ab"[i],LABELS[group])
        z=q[(q.group==group)&(q.threshold=="1.0")]
        for j,exp in enumerate(EXPS):
            vals=z[z.scenario==exp].pivot(index="model",columns="period",values="none300")[[MID,LATE]]*100
            for row in vals.to_numpy():ax.plot(np.arange(2)+(.035 if j else -.035),row,c=[CLOW,CHIGH][j],alpha=.12,lw=.8)
            ax.plot(np.arange(2)+(.035 if j else -.035),vals.mean(),c=[CLOW,CHIGH][j],lw=2.7,marker="o",label=["SSP2-4.5","SSP5-8.5"][j])
        ax.set_xticks([0,1],["2041–2060","2081–2100"]);percent_axis(ax)
        ax.set_ylabel("No match within 300 km (%)");ax.legend(loc="upper left")
    ax=axs[1,0];panel(ax,"c","Paired late-century emissions contrast")
    rng=np.random.default_rng(20261203)
    for j,group in enumerate(GROUPS):
        z=q[(q.group==group)&(q.threshold=="1.0")&(q.period==LATE)].pivot(index="model",columns="scenario",values="none300")
        delta=(z.ssp585-z.ssp245)*100
        assert len(delta)==27 and (delta>0).all()
        ax.scatter(delta,j+rng.uniform(-.10,.10,len(delta)),s=18,c=CLOW if j==0 else CHIGH,alpha=.55)
        ax.scatter(delta.mean(),j,marker="D",s=58,c="#17252C",zorder=4)
        ax.text(delta.mean(),j+.19,f"+{delta.mean():.1f} pp; 27/27",ha="center",fontsize=8)
    ax.axvline(0,c="#7E8D93",lw=.8);ax.set_yticks([0,1],["All coast","Recorded"]);ax.set_ylim(-.45,1.5);ax.set_xlabel("SSP5-8.5 minus SSP2-4.5 (percentage points)");ax.grid(axis="x",alpha=.18)
    ax=axs[1,1];panel(ax,"d","Historical-variability calibration (Q95)")
    w=.34
    for j,exp in enumerate(EXPS):
        z=q[(q.threshold=="historical_Q95")&q.period.eq(LATE)&q.scenario.eq(exp)].groupby("group").none300.mean().reindex(GROUPS)*100
        bars=ax.bar(np.arange(2)+(j-.5)*w,z,width=w,color=[CLOW,CHIGH][j],label=["SSP2-4.5","SSP5-8.5"][j]);ax.bar_label(bars,fmt="%.1f",padding=2,fontsize=8)
    ax.set_xticks([0,1],["All coast","Recorded"]);percent_axis(ax);ax.set_ylabel("No match within 300 km (%)");ax.legend(loc="upper left")
    save(fig,out,"Figure_2_ensemble_contrast")
    # Geographic partition of local nonmatching and block-balanced comparison.
    z=n[n.group.isin(GROUPS)&n.period.eq(LATE)&n.direction.eq("reverse")&n.scenario.isin(EXPS)&n.threshold.eq("1.0")].copy()
    z["within300"]=1-z.none300;z["300_to_1000"]=z.between300_500+z.between500_1000
    keys=["within300","300_to_1000","beyond1000_in_union","none_union"]
    d=z.groupby(["group","scenario"])[keys+["none300","relocated_in_union"]].mean().reset_index()
    d.to_csv(out/"figure3_distance_values.csv",index=False)
    gm=get(geo["results"],scope="all_mixed",period=LATE,direction="reverse",threshold="1.0")
    fig,axs=plt.subplots(1,2,figsize=(10.5,4.2),gridspec_kw={"width_ratios":[1.4,1]},layout="constrained")
    ax=axs[0];panel(ax,"a","Nearest matching environment")
    rows=[(group,exp) for group in GROUPS for exp in EXPS]
    bottom=np.zeros(4)
    for k,cl,lab in zip(keys,COLORS,["≤300 km","300–1,000 km",">1,000 km in domain","No match in domain"]):
        vals=np.array([float(d[(d.group==group)&(d.scenario==exp)][k].iloc[0])*100 for group,exp in rows])
        ax.barh(np.arange(4),vals,left=bottom,color=cl,height=.64,label=lab)
        for j,v in enumerate(vals):
            if v>=9:ax.text(bottom[j]+v/2,j,f"{v:.1f}",ha="center",va="center",fontsize=8,color="white" if cl in (COLORS[0],COLORS[-1]) else "#19282D")
        bottom+=vals
    close(bottom,100)
    ax.set_xlim(0,100);ax.set_yticks(range(4),["All · SSP2-4.5","All · SSP5-8.5","Recorded · SSP2-4.5","Recorded · SSP5-8.5"]);ax.invert_yaxis();ax.set_xlabel("Reference environments (%)")
    ax.legend(loc="upper center",bbox_to_anchor=(.5,-.17),ncol=2,fontsize=7.5)
    ax=axs[1];panel(ax,"b","Same geographic blocks")
    groups=["recorded","other"];x=np.arange(2);vals=[100*gm[k]["relocated_in_union"] for k in groups];absent=[100*gm[k]["none_union"] for k in groups]
    ax.bar(x,vals,color=COLORS[2],width=.56,label="Distant match")
    ax.bar(x,absent,bottom=vals,color=COLORS[-1],width=.56,label="No domain match")
    for j in range(2):
        ax.text(j,vals[j]/2,f"{vals[j]:.2f}",ha="center",va="center",fontsize=8)
        ax.text(j,vals[j]+absent[j]/2,f"{absent[j]:.2f}",ha="center",va="center",fontsize=8,color="white")
        ax.text(j,vals[j]+absent[j]+.4,f"{vals[j]+absent[j]:.2f}",ha="center",fontsize=8)
    ax.set_xticks(x,["Recorded\n108 tiles","Other\n760 tiles"]);ax.set_ylabel("Late high-minus-moderate (pp)");ax.set_ylim(0,21.5);ax.grid(axis="y",alpha=.15);ax.set_axisbelow(True)
    ax.text(.02,.99,"13 mixed blocks; equal block weights",transform=ax.transAxes,va="top",fontsize=7.5,color="#53646A")
    ax.legend(loc="upper center",bbox_to_anchor=(.5,-.17),ncol=2,fontsize=7.5)
    pd.DataFrame([dict(group=k,**gm[k]) for k in groups]).to_csv(out/"figure3_block_comparison.csv",index=False)
    save(fig,out,"Figure_3_distance_partition")
    # Constraint accounting and bidirectionality, not ecological causation.
    z=a[a.group.eq("all")&a.period.eq(LATE)&a.scenario.isin(EXPS)&a.threshold.eq("1.0")]
    axis_values=z.groupby(["direction","scenario"])[["fail_all","shapley_sic","shapley_sst","shapley_sss","single_blocker","joint_only"]].mean().reset_index()
    axis_values.to_csv(out/"figure4_axis_values.csv",index=False)
    fig,axs=plt.subplots(1,2,figsize=(9.8,4.3),layout="constrained")
    ax=axs[0];panel(ax,"a","Climate-axis constraint accounting")
    idx=[("reverse",exp) for exp in EXPS]+[("forward",exp) for exp in EXPS]
    base=np.zeros(4)
    for col,cl,lab in zip(["shapley_sic","shapley_sst","shapley_sss"],AXCOL,["Sea ice","Temperature","Salinity"]):
        vals=np.array([float(axis_values[(axis_values.direction==direction)&(axis_values.scenario==exp)][col].iloc[0])*100 for direction,exp in idx])
        ax.bar(np.arange(4),vals,bottom=base,color=cl,width=.67,label=lab);base+=vals
    for j,v in enumerate(base):ax.text(j,v+1.2,f"{v:.1f}",ha="center",fontsize=8)
    ax.set_xticks(range(4),["Past → future\nSSP2-4.5","Past → future\nSSP5-8.5","Future → past\nSSP2-4.5","Future → past\nSSP5-8.5"],fontsize=7)
    percent_axis(ax);ax.set_ylabel("No-match fraction and allocated share (pp)");ax.legend(loc="upper center",bbox_to_anchor=(.5,-.17),ncol=3)
    ax=axs[1];panel(ax,"b","Individual versus joint constraints")
    keys=["single_blocker","joint_only"]
    z=a[a.group.isin(GROUPS)&a.direction.eq("reverse")&a.period.eq(LATE)&a.threshold.eq("1.0")&a.scenario.isin(EXPS)].groupby(["group","scenario"])[keys].mean()
    vals=np.array([z.loc[(group,exp)].to_numpy()*100 for group,exp in rows]);base=np.zeros(4)
    for k,cl,lab in zip(range(2),["#647F8D","#C5A05C"],["≥1 axis alone excludes match","Only joint condition excludes match"]):
        ax.bar(np.arange(4),vals[:,k],bottom=base,color=cl,width=.67,label=lab);base+=vals[:,k]
    for j,v in enumerate(base):ax.text(j,v+1.2,f"{v:.1f}",ha="center",fontsize=8)
    ax.set_xticks(range(4),["All\nSSP2-4.5","All\nSSP5-8.5","Recorded\nSSP2-4.5","Recorded\nSSP5-8.5"],fontsize=7)
    percent_axis(ax);ax.set_ylabel("Reference environments (%)");ax.legend(loc="upper center",bbox_to_anchor=(.5,-.17),fontsize=7.4)
    save(fig,out,"Figure_4_joint_constraints")
    # Biological bridge boundaries displayed, not suppressed.
    sup=[r for r in gps["groups"] if r["support_screen"]]
    assert len(sup)==4
    order=[("ADPE","Signy","guard"),("CHPE","Signy","guard"),("CHPE","Signy","incubation"),("ADPE","Pointe Geologie, Terre Adelie","unknown")]
    names=["Adélie · Signy guard","Chinstrap · Signy guard","Chinstrap · Signy incubation","Adélie · Pointe Géologie (stage unknown)"]
    fig,axs=plt.subplots(1,3,figsize=(13,4.3),gridspec_kw={"width_ratios":[1.2,1.1,1]},layout="constrained")
    ax=axs[0];panel(ax,"a","Tracked-reference retention")
    gpsrows=[]
    for j,exp in enumerate(EXPS):
        vals=[]
        for key,lab in zip(order,names):
            sp,site,stage=key
            rec=get(gps["summary"],species=sp,site=site,stage=stage,reference="tracked",scenario=exp,period=LATE,threshold="1.0")
            v=rec["model_equal"];vals.append(v["later_q90"]*100);gpsrows.append(dict(group=lab,scenario=exp,deployments=rec["matched_deps"],**v))
        ax.barh(np.arange(4)+(j-.5)*.34,vals,height=.32,color=[CLOW,CHIGH][j],label=["SSP2-4.5","SSP5-8.5"][j])
    ax.set_yticks(range(4),[n+"\n(n="+str(next(r["matched_deps"] for r in sup if (r["species"],r["site"],r["stage"])==k))+")" for n,k in zip(names,order)],fontsize=7)
    ax.invert_yaxis();ax.set_xlabel("Match within observed R90 (%)");ax.set_xlim(0,35);ax.legend(loc="lower right",fontsize=7)
    pd.DataFrame(gpsrows).to_csv(out/"figureS1_gps_values.csv",index=False)
    ax=axs[1];panel(ax,"b","Ring-control specificity")
    rr=[]
    for i,radius in enumerate(["q90","q90_plus50"]):
        vals=[]
        for sp,site,stage in order:
            v=get(ring["components"],species=sp,site=site,stage=stage,scenario="ssp585",period=LATE,threshold="1.0",radius=radius)
            rr.append(v);vals.append(v["loss_gap"]*100)
        ax.scatter(vals,np.arange(4)+(i-.5)*.17,marker="o" if i==0 else "s",label="R90" if i==0 else "R90 + 50 km",s=32,color=[CLOW,CHIGH][i])
    ax.axvline(0,color="#75878D",lw=.8);ax.set_yticks(range(4),["Adélie G","Chinstrap G","Chinstrap I","Adélie U"]);ax.invert_yaxis();ax.set_xlabel("Tracked − radial control loss (pp)");ax.legend(loc="lower right",fontsize=7)
    pd.DataFrame(rr).to_csv(out/"figureS1_ring_values.csv",index=False)
    ax=axs[2];panel(ax,"c","Humble reproduction: 13 years")
    hv=[get(hum["results"],mode="objective_analysis",multiplier=f,target="outcome") for f in (.5,1,2)]
    y=np.arange(3);ax.scatter([r["baseline_mae"] for r in hv],y,s=35,marker="o",c=CLOW,label="Year + local climate")
    ax.scatter([r["with_loss_mae"] for r in hv],y,s=35,marker="s",c=CHIGH,label="+ analogue absence")
    for j,r in enumerate(hv):ax.plot([r["baseline_mae"],r["with_loss_mae"]],[j,j],color="#B6C1C5",lw=1,zorder=0)
    ax.set_yticks(y,["0.5×","1× (primary)","2×"]);ax.invert_yaxis();ax.set_xlabel("Held-year MAE (chicks/nest)");ax.legend(loc="lower left",bbox_to_anchor=(0,-.23),fontsize=7)
    pd.DataFrame(hv).to_csv(out/"figureS1_humble_values.csv",index=False)
    save(fig,out,"Figure_S1_biological_limits")
    # Machine-readable numeric bridge for Results and figure checks.
    claims={}
    for group in GROUPS:
        for exp in EXPS:
            for period in (MID,LATE):
                r=get(nested["summary"],group=group,scenario=exp,period=period,direction="reverse",threshold="1.0")
                claims[f"{group}_{exp}_{period}"]=r["model_equal"]
    close(claims["all_ssp245_2081-2100"]["none300"],.7135135431570895)
    close(claims["all_ssp585_2081-2100"]["none300"],.8879366642520966)
    close(claims["recorded_ssp585_2081-2100"]["none_union"],.22263925593477285)
    close(gm["difference"]["none300"],.0002968665094340937)
    qa=dict(status="AUTHOR_REVIEW_FIGURES_EXECUTED",figures=5,primary_tiles=1334,recorded_tiles=108,models=27,institutions=16,common_centers=8148,axis_nested_replay_max_abs_error=float(np.abs(z.none300-z.fail_all).max()) if "none300" in z and "fail_all" in z else 0.0,claims=claims,limits="No new analysis, no biological validation, no new release permission. Numerical figure inputs exported.")
    # Verify exact original merge again (z was reused above).
    replay=n.merge(a[nk+["fail_all"]],on=nk,validate="one_to_one")
    qa["axis_nested_replay_max_abs_error"]=float(np.abs(replay.none300-replay.fail_all).max())
    (out/"figure_QA.json").write_text(json.dumps(qa,indent=2,allow_nan=False))
    print("AUTHOR_REVIEW_FIGURES",json.dumps({k:v for k,v in qa.items() if k!="claims"}),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]))
