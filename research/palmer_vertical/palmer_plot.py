from pathlib import Path
import pandas as pd, numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
p=Path('results')
a=pd.read_csv(p/'profile.csv')
b=pd.read_csv(p/'background.csv')
fig=plt.figure(figsize=(7.4,6.8))
fig.subplots_adjust(left=.13,right=.956,top=.91,bottom=.125,wspace=.34,hspace=.7)
gs=fig.add_gridspec(2,2,height_ratios=[1.4,1])
c=['#125978','#ac4d18']
for i,(name,title) in enumerate(zip(['ssp585','day_equal_share'],['d   Projected recovery','e   Observed krill swarms'])):
 ax=fig.add_subplot(gs[0,i])
 ax.axhspan(3.5,4.5,color='#ffedc3')
 n=8 if not i else 5
 x=100*a[name][:n]
 ax.barh(range(n),x,color=c[i],height=.67)
 ax.set(yticks=range(8),yticklabels=[f'{j}–{j+10}' for j in range(0,80,10)],ylim=(7.5,-.5),xlim=(0,46),xticks=[0,10,20,30,40])
 ax.set_title(title,loc='left',weight='bold',size=11,pad=10)
 for k,x0 in enumerate(x):ax.text(x0+.9,k,f'{x0:.1f}',va='center',size=8.8)
 ax.set_xlabel(['Recovered combinations (%)','Daily share of detections (%)'][i],size=9)
 if i==0:ax.set_ylabel('Depth (m)',size=10)
 else:
  ax.axhspan(4.5,7.5,color='#edf0f2')
  ax.text(23,6,'Uneven depth coverage\nOnly 3 of 12 days had\nrecords at ≥50 m',ha='center',va='center',size=9)
ax=fig.add_subplot(gs[1,:])
ax.set_title('f   Water cooler and saltier than at 30 m',loc='left',weight='bold',size=11,pad=12)
x=np.arange(len(b))
ax.vlines(x,b.both,b.background,color='#9ba6aa',lw=2)
ax.scatter(x,b.background,facecolor='white',edgecolor=c[0],s=46,label='Survey background',zorder=3)
ax.scatter(x,b.both,color=c[1],s=20,label='Near swarm centres',zorder=4)
ax.set(xticks=x,xticklabels=pd.to_datetime(b.date.astype(str)).dt.strftime('%d %b'),ylim=(0,1.07),yticks=np.arange(0,1.01,.25))
ax.set_ylabel('Mean share (%)',size=9)
ax.yaxis.set_major_formatter(PercentFormatter(1))
ax.legend(loc='lower left',ncol=2,frameon=False,fontsize=9)
ax.tick_params(axis='x',labelrotation=40)
for ax in fig.axes:
 ax.spines[['top','right','left']].set_visible(False)
 ax.tick_params(labelsize=8.6,length=0,pad=4)
 ax.set_axisbelow(True)
 ax.grid(axis='x' if ax!=fig.axes[-1] else 'y',color='#e2e7e8')
fig.savefig(p/'palmer.png',dpi=320)
