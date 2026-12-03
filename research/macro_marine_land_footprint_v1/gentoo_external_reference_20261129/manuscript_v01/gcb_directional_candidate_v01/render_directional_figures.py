"""Render aggregate-only author-review figures for the directional candidate.
Inputs are exact verified joint and strict75 aggregate artifacts. No new
statistical models; all plotted values written to figure-specific CSV files.
Never treat bounds as ecological tolerances or 1000 km as travel capacity.
"""
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"axes.spines.top":False,
    "axes.spines.right":False,"axes.labelsize":9,"axes.titlesize":10,
    "axes.titleweight":"bold","figure.dpi":120,"savefig.dpi":300,
    "svg.fonttype":"none","axes.axisbelow":True})
COHORTS=("all","recorded")
NAMES={"all":"All coast","recorded":"Breeding-recorded"}
SCENARIOS=("ssp245","ssp585")
PERIODS=("2041-2060","2081-2100")
PLOTORDER=[(p,s) for p in PERIODS for s in SCENARIOS]
LABELS=["Mid\n2-4.5","Mid\n5-8.5","Late\n2-4.5","Late\n5-8.5"]
PALETTE=["#3C8E83","#B9C8D0","#E5A85A","#AB5146"]
SCOL={"ssp245":"#417EAC","ssp585":"#BE5948"}
PKEY="minimal_unique_sst_upper__sss_lower"
PATS=[(PKEY,"Warmer + fresher"),("minimal_unique_sic_lower__sst_upper","Less ice + warmer"),
      ("minimal_unique_sic_lower__sst_upper__sss_lower","Less ice + warmer + fresher"),
      ("minimal_unique_sst_upper__sss_upper","Warmer + saltier"),
      ("minimal_unique_sic_lower__sst_upper__sss_upper","Less ice + warmer + saltier")]
def select(d,c,p,s):
    z=d[(d.cohort==c)&(d.period==p)&(d.scenario==s)]
    assert len(z)==1,(c,p,s,len(z))
    return z.iloc[0]
def near(v,tol=1e-7):
    assert abs(v[0]-v[1])<tol,v
def clean(ax):
    ax.grid(axis="y",alpha=.18,linewidth=.55)
    ax.tick_params(length=3)
def panel(ax,label):
    ax.text(-.12,1.065,label,transform=ax.transAxes,fontsize=11,fontweight="bold",va="top")
def save(fig,name,out):
    for ext in ("svg","png"):
        path=out/(name+"."+ext)
        fig.savefig(path,bbox_inches="tight",pad_inches=.10,facecolor="white")
        assert path.stat().st_size>5000,path
    plt.close(fig)
def main(joint,strict,out):
    out.mkdir(exist_ok=True,parents=True)
    q=json.loads((joint/"receipt.json").read_text());r=json.loads((strict/"receipt.json").read_text())
    assert q["status"]=="EXECUTED" and q["n_models"]==27 and q["tiles"]==1346 and q["recorded"]==108
    assert r["status"]=="EXECUTED" and r["models"]==27 and r["tiles"]==1124 and r["recorded"]==77
    d=pd.read_csv(joint/"joint_ensemble_summary.csv")
    m=pd.read_csv(joint/"model_joint.csv")
    t=pd.read_csv(strict/"strict_joint_summaries.csv")
    ct=pd.read_csv(strict/"strict_joint_contrasts.csv")
    assert len(d)==72 and len(m)==648 and len(t)==144 and len(ct)==72
    h=d[(d.weight=="tile_model")&(d.multiplier==1)].copy()
    assert len(h)==8
    for c in COHORTS:
        for p in PERIODS:
            for s in SCENARIOS:
                z=select(h,c,p,s)
                near((sum(z["min"+str(k)] for k in range(4)),1))
                near((z.compound_unmatched1000+z.min1_beyond1000,1-z.a1000))
                near((z.compound_recovered1000+z.compound_unmatched1000,z.no_single))
                near((z.compound_recovery_ratio,z.compound_recovered1000/z.no_single))
    # Figure 2: one set of reference queries, two exact mass decompositions.
    rows=[]
    fig,axs=plt.subplots(2,2,figsize=(7.4,6.4),sharey="row")
    xx=np.arange(4)
    for col,c in enumerate(COHORTS):
        zz=[select(h,c,p,s) for p,s in PLOTORDER]
        ax=axs[0,col];bottom=np.zeros(4)
        for k in range(4):
            v=np.array([z["min"+str(k)] for z in zz])*100
            ax.bar(xx,v,bottom=bottom,color=PALETTE[k],width=.69,edgecolor="white",linewidth=.5)
            bottom+=v
        ax.set_title(NAMES[c]);ax.set_ylim(0,100);ax.set_xticks(xx,LABELS);clean(ax)
        panel(ax,"ab"[col])
        if col==0:ax.set_ylabel("Local reference vectors (%)")
        ax=axs[1,col]
        vals=[("a1000","#3C8E83"),("min1_beyond1000","#B9C8D0"),("compound_unmatched1000","#AB5146")]
        bottom=np.zeros(4)
        for key,color in vals:
            v=np.array([z[key] for z in zz])*100
            ax.bar(xx,v,bottom=bottom,color=color,width=.69,edgecolor="white",linewidth=.5)
            bottom+=v
        ax.set_ylim(0,100);ax.set_xticks(xx,LABELS);clean(ax);panel(ax,"cd"[col])
        if col==0:ax.set_ylabel("All reference vectors (%)")
        for z in zz:
            rows.append({k:z[k] for k in ["cohort","period","scenario","min0","min1","min2","min3","a1000","min1_beyond1000","compound_unmatched1000","compound_recovery_ratio"]})
    fig.legend([Patch(color=c) for c in PALETTE],["K = 0","K = 1","K = 2","K = 3"],
        loc="upper center",bbox_to_anchor=(.5,.987),ncol=4,frameon=False,title="Minimum local signed bounds violated")
    fig.legend([Patch(color=c) for _,c in vals],["Strict analogue within 1,000 km","Single-bound, unmatched","Compound, unmatched"],
        loc="lower center",bbox_to_anchor=(.5,.015),ncol=2,frameon=False)
    fig.subplots_adjust(left=.12,right=.98,bottom=.145,top=.865,wspace=.22,hspace=.48)
    pd.DataFrame(rows).to_csv(out/"Fig2_source.csv",index=False)
    save(fig,"Fig2_compound_geography",out)

    # Figure 3: all compound patterns represented, five named patterns and
    # disjoint other-unique / alternative-minimum groups, no double counting.
    fig,axs=plt.subplots(1,2,figsize=(8.1,3.85),gridspec_kw={"width_ratios":[1.4,1]})
    colors=["#C65C4B","#729DB4","#A66B9B","#D4AD63","#567C83","#D5D9D9","#7C8085"]
    zrows=[]
    ax=axs[0]
    for j,(c,s) in enumerate([(c,s) for c in COHORTS for s in SCENARIOS]):
        z=select(h,c,"2081-2100",s)
        named=[float(z[k]) for k,_ in PATS]
        unique=float(z.min2_unique_pattern+z.min3_unique_pattern)
        alternative=float(z.min2_alternative_patterns+z.min3_alternative_patterns)
        values=named+[unique-sum(named),alternative]
        assert min(values)>-1e-9
        near((sum(values),z.no_single))
        start=0.
        for v,color in zip(values,colors):
            ax.barh(j,100*v,left=100*start,color=color,height=.68,edgecolor="white",linewidth=.5)
            start+=v
        zrows.append(dict(cohort=c,scenario=s,**{k:v for (k,_),v in zip(PATS,named)},other_unique=values[-2],alternative_minimum_sets=alternative))
    ax.set_yticks(range(4),["Coast 2-4.5","Coast 5-8.5","Recorded 2-4.5","Recorded 5-8.5"])
    ax.invert_yaxis();ax.set_xlim(0,100);ax.set_xlabel("All historical vectors (%)")
    ax.grid(axis="x",alpha=.18);panel(ax,"a")
    ax=axs[1];mm=m[(m.period=="2081-2100")&(m.multiplier==1)]
    modelrows=[]
    for i,c in enumerate(COHORTS):
        z=mm[mm.cohort==c]
        l=z[z.scenario=="ssp245"].set_index("model");u=z[z.scenario=="ssp585"].set_index("model")
        assert len(l)==len(u)==27 and set(l.index)==set(u.index)
        for j,k in enumerate(("compound_unmatched1000",PKEY)):
            dv=(u[k]-l[k]).sort_index()*100
            x=i*2+j
            jitter=np.linspace(-.125,.125,len(dv))
            ax.scatter(x+jitter,dv.values,s=13,color=("#AB5146","#C65C4B")[j],alpha=.72,linewidth=0)
            ax.hlines(dv.mean(),x-.23,x+.23,color="#222222",linewidth=2.1)
            modelrows.extend(dict(cohort=c,endpoint=k,model=key,delta_pp=float(v)) for key,v in dv.items())
            near((dv.mean()/100,select(h,c,"2081-2100","ssp585")[k]-select(h,c,"2081-2100","ssp245")[k]))
    ax.axhline(0,color="#555555",linewidth=.7);ax.set_xticks(range(4),["U_C","WF","U_C","WF"])
    ax.set_ylabel("SSP5-8.5 minus SSP2-4.5 (pp)")
    ax.text(.5,-.17,"Coast",transform=ax.get_xaxis_transform(),ha="center")
    ax.text(2.5,-.17,"Recorded",transform=ax.get_xaxis_transform(),ha="center")
    clean(ax);panel(ax,"b")
    legend=[label for _,label in PATS]+["Other unique patterns","Alternative minimal sets"]
    fig.legend([Patch(color=c) for c in colors],legend,loc="lower center",ncol=3,bbox_to_anchor=(.5,.015),frameon=False,fontsize=8)
    fig.subplots_adjust(left=.16,right=.98,bottom=.32,top=.94,wspace=.42)
    pd.DataFrame(zrows).to_csv(out/"Fig3_patterns_source.csv",index=False)
    pd.DataFrame(modelrows).to_csv(out/"Fig3_model_contrasts_source.csv",index=False)
    save(fig,"Fig3_signed_patterns",out)

    # Fig S3: matched coast across cutoffs, all fixed tolerance multipliers.
    fig,axs=plt.subplots(1,2,figsize=(7.4,3.45),sharey=True)
    src=ct[(ct.period=="2081-2100")&(ct.weight=="tile_model")].copy()
    assert len(src)==12
    for i,c in enumerate(COHORTS):
        ax=axs[i];ax.set_title(NAMES[c]);panel(ax,"ab"[i])
        z=src[src.cohort==c]
        for cut,marker,col in [(100,"o","#417EAC"),(75,"s","#BE5948")]:
            a=z[z.cutoff==cut].sort_values("multiplier")
            assert list(a.multiplier)==[.5,1,2]
            ax.plot(range(3),a.compound_unmatched1000_delta*100,marker=marker,color=col,label=str(cut)+" km",linewidth=1.6,markersize=5)
        ax.set_xticks(range(3),["0.5","1","2"]);ax.set_xlabel("Climate tolerance multiplier")
        ax.axhline(0,color="#555555",linewidth=.7);clean(ax)
    axs[0].set_ylabel("Compound unmatched: scenario difference (pp)")
    axs[1].legend(frameon=False,title="Mapping cutoff",loc="best")
    fig.subplots_adjust(left=.14,bottom=.18,right=.98,top=.87,wspace=.20)
    src.to_csv(out/"FigS3_source.csv",index=False)
    save(fig,"FigS3_mapping_sensitivity",out)
    files={x.name:x.stat().st_size for x in sorted(out.iterdir()) if x.is_file()}
    receipt=dict(status="RENDERED",figures=3,files=files,limits="Aggregate source-value checks only. Visual inspection and source release clearance remain pending.")
    (out/"figure_receipt.json").write_text(json.dumps(receipt,indent=2))
    print("DIRECTIONAL_FIGURES",json.dumps(receipt),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:4]))
