"""Figures and numerical QA for the completed 108 recorded breeding-tile cohort.

Only read the hash-pinned recorded-evidence artifact. No new climate matching.
No inferred all-coast results, no extrapolated movement distributions.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

LO="#0072B2"; HI="#D55E00"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,
    "axes.spines.top":False,"axes.spines.right":False,
    "axes.labelsize":9,"axes.titlesize":10,"svg.fonttype":"none",
    "svg.hashsalt":"mina-gcb-radius-v01","savefig.dpi":300})

def save(fig,out,name):
    for ext in ("svg","png"):
        fig.savefig(out/(name+"."+ext),bbox_inches="tight",facecolor="white")
    plt.close(fig)

def select(d,period,cap=1000,weighting="tile_equal",scale=1):
    q=d[(d.period==period)&(d.cap_km==cap)&(d.weighting==weighting)&np.isclose(d.multiplier,scale)].sort_values("model")
    assert len(q)==27 and q.model.nunique()==27 and q.institution.nunique()==16
    return q

def tag(ax,label,title):
    ax.set_title(label+"  "+title,loc="left",fontweight="bold",pad=10)

def main(src,out):
    out.mkdir(parents=True,exist_ok=True)
    d=pd.read_csv(src/"recorded_model_metrics.csv")
    c=pd.read_csv(src/"recorded_paired_contrasts.csv")
    assert d.group.eq("recorded").all() and d.n_tiles.eq(108).all() and d.n_blocks.eq(13).all()
    assert len(d)==648 and not d.duplicated(["model","period","multiplier","weighting","cap_km"]).any()
    assert np.allclose(d.both+d.lo_only+d.hi_only+d.neither,1,atol=1e-9)
    assert np.allclose(d.wide_lo,d.both+d.lo_only,atol=1e-9)
    assert np.allclose(d.wide_hi,d.both+d.hi_only,atol=1e-9)
    mid=select(d,"2041-2060")
    late=select(d,"2081-2100")
    late300=select(d,"2081-2100",300)
    def eq(v,x,tol=0.00015):assert abs(v-x)<tol,(v,x)
    for q,ex in [(mid,[.2767,.5819,.8040,.2061,.4962,.7773]),
                 (late,[.1274,.3431,.6669,.0360,.1529,.4606])]:
        vals=q[["a100_lo","a300_lo","wide_lo","a100_hi","a300_hi","wide_hi"]].mean().to_numpy()
        assert np.allclose(vals,ex,rtol=0,atol=.00015),vals
    eq(late.cond_shift_sum.mean(),187.27457,.01)
    eq(late300.cond_shift_sum.mean(),65.85452,.01)
    assert late.cond_shift_sum.notna().sum()==27 and late300.cond_shift_sum.notna().sum()==22
    assert (late.cond_shift_sum>0).sum()==26 and (late300.cond_shift_sum>0).sum()==21
    assert ((late.wide_hi-late.wide_lo)<0).sum()==26
    # A and B use exactly three evaluated radii; faint traces are individual models.
    fig,axes=plt.subplots(2,2,figsize=(7.35,6.35),layout="constrained")
    for ax,q,lab,period in [(axes[0,0],mid,"a","2041–2060"),(axes[0,1],late,"b","2081–2100")]:
        for suffix,col,label in [("lo",LO,"SSP2-4.5"),("hi",HI,"SSP5-8.5")]:
            a=q[["a100_"+suffix,"a300_"+suffix,"wide_"+suffix]].to_numpy()
            for row in a:ax.plot([100,300,1000],100*row,color=col,alpha=.10,lw=.65)
            ax.plot([100,300,1000],100*a.mean(axis=0),color=col,marker="o",lw=2,label=label,zorder=4)
        ax.set(xlabel="Search radius (km)",ylabel="Historical vectors matched (%)",xticks=[100,300,1000],ylim=(0,100))
        ax.yaxis.set_major_formatter(PercentFormatter(100,decimals=0))
        ax.grid(axis="y",alpha=.15)
        tag(ax,lab,period)
    axes[0,0].legend(loc="lower right",frameon=False,fontsize=8)
    ax=axes[1,0]
    cats=["both","lo_only","hi_only","neither"]
    labels=["Both","SSP2-4.5 only","SSP5-8.5 only","Neither"]
    colors=["#009E73",LO,HI,"#D0D0D0"]
    left=np.zeros(2)
    for k,lab,col in zip(cats,labels,colors):
        val=100*np.array([late300[k].mean(),late[k].mean()])
        ax.barh([0,1],val,left=left,color=col,height=.53,label=lab)
        for i,(start,v) in enumerate(zip(left,val)):
            if v>=9:ax.text(start+v/2,i,f"{v:.1f}",ha="center",va="center",fontsize=8,color="black" if k=="neither" else "white")
        left+=val
    ax.set(yticks=[0,1],yticklabels=["300 km","1000 km"],xlim=(0,100),xlabel="Historical vectors (%)")
    ax.xaxis.set_major_formatter(PercentFormatter(100,decimals=0))
    ax.invert_yaxis()
    ax.legend(loc="upper center",bbox_to_anchor=(.5,-.23),ncol=2,fontsize=7.5,frameon=False)
    tag(ax,"c","Matched-reference outcomes")
    ax=axes[1,1]
    for i,cap,q in [(0,300,late300),(1,1000,late)]:
        vals=q.cond_shift_sum.dropna().to_numpy()
        jitter=np.linspace(-.15,.15,len(vals))
        ax.scatter(vals,i+jitter,s=13,color="#777777",alpha=.72,lw=0)
        ax.scatter(vals.mean(),i,marker="D",s=50,color="#111111",zorder=4,label="Equal-model mean" if i==0 else None)
        block=select(d,"2081-2100",cap,"block_equal").cond_shift_sum.mean()
        ax.scatter(block,i-.22,marker="s",s=42,facecolor="white",edgecolor="#111111",zorder=4,label="Equal-block mean" if i==0 else None)
    ax.axvline(0,color="#888888",lw=.8,ls="--")
    ax.set(yticks=[0,1],yticklabels=["300 km (22/27)","1000 km (27/27)"],xlabel="Minimum-radius change (km)\nSSP5-8.5 minus SSP2-4.5",ylim=(-.5,1.5))
    ax.invert_yaxis()
    ax.legend(loc="upper center",bbox_to_anchor=(.5,-.30),ncol=1,fontsize=7.5,frameon=False)
    tag(ax,"d","Jointly matched vectors only")
    save(fig,out,"Figure_1_recorded")
    # Supplement: predeclared matching-scale sensitivity, equal spatial blocks.
    fig,axs=plt.subplots(1,2,figsize=(7.35,3.15),layout="constrained")
    scales=[.5,1,2]
    for x,scale in enumerate(scales):
        q=select(d,"2081-2100",1000,"block_equal",scale)
        y=100*(q.wide_hi-q.wide_lo)
        z=q.cond_shift_sum.dropna()
        for ax,v in [(axs[0],y),(axs[1],z)]:
            ax.scatter(x+np.linspace(-.14,.14,len(v)),v,s=15,color="#858585",alpha=.65,lw=0)
            ax.scatter(x,v.mean(),s=48,marker="D",color="#111111",zorder=4)
        axs[1].text(x,.96,f"n={len(z)}",transform=axs[1].get_xaxis_transform(),ha="center",va="top",fontsize=8)
    for ax in axs:
        ax.axhline(0,color="#888888",lw=.8,ls="--")
        ax.set(xticks=range(3),xticklabels=["0.5×","1×","2×"],xlabel="Climate matching scale",xlim=(-.5,2.5))
        ax.grid(axis="y",alpha=.12)
    axs[0].set_ylabel("Availability change (percentage points)")
    axs[1].set_ylabel("Conditional minimum-radius change (km)")
    tag(axs[0],"a","Wider-domain availability")
    tag(axs[1],"b","Paired distance shift")
    save(fig,out,"Figure_S1_matching_sensitivity")
    d.to_csv(out/"figure_model_data.csv",index=False)
    c.to_csv(out/"figure_contrasts.csv",index=False)
    report={"source_artifact":15695490447,"models":27,"institutions":16,"tiles":108,"blocks":13,
      "rows":len(d),"late_1000_availability":[float(late.wide_lo.mean()),float(late.wide_hi.mean())],
      "late_1000_conditional_shift_km":float(late.cond_shift_sum.mean()),
      "late_300_conditional_shift_km":float(late300.cond_shift_sum.mean()),
      "late_300_defined":int(late300.cond_shift_sum.notna().sum()),
      "late_1000_defined":int(late.cond_shift_sum.notna().sum()),
      "scope":"recorded breeding tiles only; no all-coast or biological forecasts"}
    (out/"figure_qa.json").write_text(json.dumps(report,indent=2)+"\n")
    for f in out.glob("*.svg"):assert "<svg" in f.read_text() and f.stat().st_size>1000
    for f in out.glob("*.png"):assert f.read_bytes()[:8]==b"\x89PNG\r\n\x1a\n" and f.stat().st_size>1000
    print("FIGURE_QA",json.dumps(report,allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:3]))
