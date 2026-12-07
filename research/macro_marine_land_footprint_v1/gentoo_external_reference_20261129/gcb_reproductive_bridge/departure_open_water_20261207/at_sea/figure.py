"""Show the optical focal comparison and the two independent coarse-grid effort endpoints."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from match_days import records

root=Path(__file__).resolve().parent
_,trips,_=next(records())
p=pd.read_csv(root/'coarse_pairs.csv').query("method=='primary'")
fig,axes=plt.subplots(1,3,figsize=(10.7,3.55),layout='constrained')
ax=axes[0]
for ix,(day,label) in enumerate([('2017-01-03','Far\n2.14 km'),('2017-01-10','Near\n0.32 km')]):
    y=trips.loc[trips.date.eq(day),'first_to_bout_min']
    ax.scatter(np.repeat(ix,len(y)),y,color=['#923a21','#17676a'][ix],s=48,zorder=3)
    for v in y:ax.annotate(f'{v:.1f}',(ix,v),xytext=(6,0),textcoords='offset points',va='center',fontsize=9)
ax.set(xlim=(-.35,1.55),ylim=(0,42),xticks=[0,1],xticklabels=['Far\n2.14 km','Near\n0.32 km'],
       ylabel='First descent to foraging bout (min)',title='Crozier · 30 m images')
for ax,site,metric,title,ylabel in zip(axes[1:],['Crozier','Petrels'],['F_h_per_24span','feed_h_per_day'],
       ['Crozier · 5 date pairs','Petrels · 22 date pairs'],
       ['Foraging-type dive hours / 24 h','Estimated feeding hours / 24 h']):
    a=p.query('site==@site and metric==@metric')
    for r in a.itertuples():
        ax.plot([0,1],[r.near,r.far],color='#a9b0b0',lw=1,alpha=.75)
    means=a.groupby('season')[['near','far']].mean().mean()
    ax.plot([0,1],means,color='#17676a',marker='o',lw=2.5)
    ax.set(xticks=[0,1],xticklabels=['Near','Far'],xlim=(-.22,1.22),ylabel=ylabel,title=title)
    ax.set_ylim(bottom=0)
for ax in axes:
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y',alpha=.18)
fig.savefig(root/'at_sea_contrasts.png',dpi=170)
