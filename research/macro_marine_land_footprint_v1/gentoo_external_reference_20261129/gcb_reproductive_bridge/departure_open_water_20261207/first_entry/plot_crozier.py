"""Show observed departures and the subset linked to an interpretable predeparture optical view."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

p=Path(__file__).resolve().parent
obs=pd.read_csv(p/'crozier_all_events.csv').query("offset==13 and detector=='both optical'").copy()
fig,ax=plt.subplots(figsize=(7.6,3.25),layout='constrained')
for i,(year,g) in enumerate(obs.groupby('season',sort=True)):
    g=g.sort_values(['first_min','gate_utc','bird'])
    y=i+np.random.default_rng(int(year)).uniform(-.16,.16,len(g))
    ax.scatter(g.first_min,y,color='#9eabb0',s=23,alpha=.7)
    ix=g.near_km.notna()
    ax.scatter(g.first_min[ix],y[ix],facecolor='#136a5c',edgecolor='white',linewidth=.5,s=37,zorder=4)
    ax.plot([g.first_min.median()]*2,[i-.22,i+.22],color='#232d35',lw=1.6,zorder=3)
ax.set_xscale('log')
ticks=[1,3,10,30,100,300,600]
ax.set_xticks(ticks,[str(k) for k in ticks])
groups=obs.groupby('season').size()
ax.set_yticks(range(len(groups)),[f'{y}/{str(y+1)[2:]}   (n={n})' for y,n in groups.items()])
ax.set_ylim(len(groups)-.55,-.45)
ax.set_xlabel('Minutes from the colony gate to first sustained 2 dbar descent')
ax.set_title('Chick-provisioning departures at Cape Crozier',loc='left')
ax.grid(axis='x',alpha=.18)
ax.spines[['top','right','left']].set_visible(False)
ax.legend(handles=[Line2D([0],[0],marker='o',lw=0,color='#9eabb0',label='Pressure onset'),
                   Line2D([0],[0],marker='o',lw=0,color='#136a5c',label='Predeparture optical distance'),
                   Line2D([0],[0],marker='|',lw=0,color='#232d35',label='Season median')],loc='upper center',
          bbox_to_anchor=(.48,-.24),ncol=3,fontsize=8,frameon=False)
fig.savefig(p/'crozier_departures.png',dpi=170)
