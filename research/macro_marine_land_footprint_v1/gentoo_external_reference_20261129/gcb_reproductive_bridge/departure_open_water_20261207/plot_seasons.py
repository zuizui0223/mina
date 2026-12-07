"""Plot equal-season and individual season estimates from published aggregate tables."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter
import pandas as pd

p = Path(__file__).resolve().parent
s = pd.read_csv(p/'season_effects.csv').query("variant == 'primary'")
summary = pd.read_csv(p/'contrast_summary.csv').query("variant == 'primary' and site == 'Crozier'").iloc[0]
fig,ax=plt.subplots(figsize=(7.2,4.8),layout='constrained')
labels=[]
for i,r in enumerate(s.itertuples()):
    ax.scatter(r.far_near_ratio,i,color='#137667' if r.site=='Crozier' else '#c45a25',s=38,zorder=3)
    labels.append(f'{r.site}  {r.season}/{str(r.season+1)[-2:]}   ({r.pairs})')
i=len(s)+.6
ax.plot([summary.approx_ci_low,summary.approx_ci_high],[i,i],color='#244460',lw=2)
ax.scatter(summary.far_near_ratio,i,marker='D',color='#244460',s=48,zorder=3)
ax.axvline(1,color='#737c82',lw=1,ls='--')
ax.set_xscale('log')
ax.xaxis.set_minor_formatter(NullFormatter())
ticks=[.4,.5,.75,1,1.25,1.5,2]
ax.set_xticks(ticks,[str(x) for x in ticks])
ax.set_yticks(list(range(len(s)))+[i],labels+['Crozier, equal-season estimate'])
ax.set_ylim(i+.7,-.7)
ax.set_xlim(.37,2.1)
ax.set_title('Trip duration and distance to open water',loc='left',fontsize=12)
ax.set_xlabel('Trip duration ratio (far / near), logarithmic scale')
ax.grid(axis='x',alpha=.15)
ax.spines[['top','right','left']].set_visible(False)
ax.tick_params(axis='y',length=0)
fig.savefig(p/'departure_seasons.png',dpi=160)
