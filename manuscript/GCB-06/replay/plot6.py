from pathlib import Path
import pandas as pd, numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
p=Path('results')
a=pd.read_csv(p/'profile.csv')
b=pd.read_csv(p/'background.csv')
fig=plt.figure(figsize=(7.4,8.55))
fig.subplots_adjust(left=.13,right=.956,top=.944,bottom=.065,wspace=.34,hspace=.7)
gs=fig.add_gridspec(3,2,height_ratios=[1.48,.86,.92])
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

df=pd.read_csv(p/'band.csv').query('sec==300 and radius==50').set_index('species').loc[['SIA','SIC','SIG','All']]
assert df.band.tolist()==[25,81,5,111] and df.n.tolist()==[34,105,11,150]
ax=fig.add_subplot(gs[2,:])
ax.set_title('g   Signy Island     |     At least 10 dive maxima at 40 to <50 m',weight='bold',fontsize=10.5,loc='left',pad=9)
for i,r in enumerate(df.itertuples()):
    ax.barh(i,100,color='#e8eff0',height=.62)
    ax.barh(i,100*r.band/r.n,color='#156957' if i<3 else '#163850',height=.62)
    ax.text(102,i,f'{r.band}/{r.n}',fontsize=9,va='center')
ax.set(yticks=range(4),yticklabels=['Adélie','Chinstrap','Gentoo','All'],xlim=(0,116),ylim=(3.5,-.5),xticks=range(0,101,20))
ax.tick_params(labelsize=9,length=0)
ax.set_xlabel('Share of deployments (%)',fontsize=9)
ax.spines[:].set_visible(False)
fig.savefig(p/'figure2dg.png',dpi=320)
import zipfile,io
from PIL import Image, ImageChops
with zipfile.ZipFile('../mina_GCB_manuscript.docx') as doc:
    rebuilt=Image.open(p/'figure2dg.png').convert('RGB')
    for entry in doc.namelist():
        if not entry.startswith('word/media/') or not entry.endswith('.png'): continue
        im=Image.open(io.BytesIO(doc.read(entry)))
        if im.size==rebuilt.size and ImageChops.difference(im.convert('RGB'),rebuilt).getbbox() is None:
            print('Figure 2d–g matches the manuscript pixel for pixel.')
            break
    else: raise ValueError('Figure mismatch')
