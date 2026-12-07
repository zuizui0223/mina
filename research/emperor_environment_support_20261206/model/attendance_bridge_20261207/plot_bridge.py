"""Plot the joint-draw contrast for the full fit and the prespecified region deletions."""
from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

def main():
    root=Path(sys.argv[1])
    tab=pd.read_csv(root/"conditional_attendance.csv")
    assert tab.fit.iloc[0]=="full" and len(tab)==9
    fig,ax=plt.subplots(figsize=(8,4.8),layout="constrained")
    for i,row in tab.iterrows():
        color="#005b68" if i==0 else "#546472"
        ax.plot([row.lower95,row.upper95],[i,i],color=color,lw=2.6 if i==0 else 1.3)
        ax.plot(row.median_pct,i,"o",ms=7 if i==0 else 4.5,color=color)
    labels=["Full model"]+["Omit "+x for x in tab.omitted_region.iloc[1:]]
    ax.set_yticks(range(len(tab)),labels=labels)
    ax.invert_yaxis()
    ax.axvline(0,color="#222222",ls=":",lw=1)
    ax.set_xlabel("Change in annual adult attendance growth factor (%)")
    ax.set_title("Warm, fresh years relative to colony means",loc="left",fontweight="semibold")
    fig.text(.5,.012,"Posterior medians and 95% credible intervals",ha="center",va="bottom",fontsize=9)
    fig.get_layout_engine().set(rect=(0,.065,1,.935))
    ax.spines[["top","right","left"]].set_visible(False)
    fig.savefig(root/"warm_fresh_attendance.png",dpi=170)
    plt.close(fig)

if __name__=="__main__":
    main()
