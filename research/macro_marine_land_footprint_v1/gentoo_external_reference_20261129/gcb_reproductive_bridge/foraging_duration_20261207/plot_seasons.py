"""Plot observed durations and leave-one-season-out means at each locality."""
import sys
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

def plot(root):
    h=pd.read_csv(root/"held_seasons.csv")
    fig,axes=plt.subplots(1,2,figsize=(9.6,4.2))
    for ax,(program,g) in zip(axes,h.groupby("program",sort=True)):
        g=g.sort_values("year")
        for col,label,color,fmt in [("hours","Observed","#20252b","o"),("ice_predicted_hours","Sea ice","#ad6218","s"),("ice_compound_predicted_hours","Sea ice + compound","#006980","x")]:
            ax.plot(range(len(g)),g[col],marker=fmt,markersize=7 if fmt=="x" else 5,lw=.8,linestyle=":" if fmt=="o" else "--",color=color,label=label)
        ax.set_xticks(range(len(g)),[f"{v}/{str(v+1)[-2:]}" for v in g.year],rotation=37,ha="right")
        ax.set_title("Île des Pétrels" if program=="Michelot" else "Hukuro Cove")
        ax.spines[["top","right"]].set_visible(False)
        ax.set_ylim(bottom=0);ax.set_xlabel("Observed breeding season")
    axes[0].set_ylabel("Foraging trip duration (hours)")
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="lower center",ncol=3,frameon=False)
    fig.subplots_adjust(left=.075,right=.985,top=.9,bottom=.32,wspace=.24)
    fig.savefig(root/"held_seasons.png",dpi=160,facecolor="white")
    plt.close(fig)
if __name__=="__main__":plot(Path(sys.argv[1]))
