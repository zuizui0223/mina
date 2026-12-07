"""Compare observation intervals and radar-threshold sensitivity; use archived tables."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd

p=Path(__file__).resolve().parent
old=pd.read_csv(p/'external/signy_2008_exits.csv')
old=old[old.core_gap_minutes.eq(15)&old.wet_min_lo.notna()].sort_values('last_core')
rad=pd.read_csv(p/'radar_scenes.csv').sort_values('start')
fig,(ax,bx)=plt.subplots(1,2,figsize=(10,4.4),layout='constrained')
cols=['#16685f','#b65525']
for i,r in enumerate(old.itertuples()):
    for j,(lo,hi) in enumerate([(r.wet_min_lo,r.wet_min_hi),(r.dive_min_lo,r.dive_min_hi)]):
        mid=(lo+hi)/2
        ax.plot([lo,hi],[i,i],color=cols[j],lw=2.4,zorder=2)
        ax.scatter(mid,i,s=24,color=cols[j],marker='o' if j==0 else 'x',zorder=3)
ax.set_yticks(range(len(old)),[f"{pd.Timestamp(x.last_core):%d %b %H:%M}" for x in old.itertuples()])
ax.invert_yaxis()
ax.axvline(0,color='#878787',lw=.8,ls='--')
ax.set_xlabel('Minutes relative to colony-core exit')
ax.set_title('Observed sea transition and first 5 m dive\nSigny, December 2007',loc='left',fontsize=11)
ax.legend(handles=[Line2D([0],[0],marker='o',color=cols[0],label='Source sea transition'),
                   Line2D([0],[0],marker='x',color=cols[1],label='First 5 m dive')],fontsize=8)
for r in rad.itertuples():
    values=[getattr(r,'nearest_dark_m_at_'+str(v))/1000 for v in [16,18,20]]
    bx.plot([16,18,20],values,marker='o',label=f'{pd.Timestamp(r.start):%d %b} pass')
bx.set_xticks([16,18,20],['−16','−18','−20'])
bx.set_xlabel('HH backscatter threshold (dB)')
bx.set_ylabel('Nearest dark patch (km)')
bx.set_ylim(0,1.2)
bx.legend(fontsize=8)
bx.set_title('Distance to a radar-dark patch\nSigny, January 2016',loc='left',fontsize=11)
for a in (ax,bx):
    a.spines[['top','right']].set_visible(False)
    a.grid(axis='x',alpha=.15)
fig.savefig(p/'entry_evidence.png',dpi=155)
