import pandas as pd,numpy as np,matplotlib.pyplot as plt,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
s="scenario=='ssp585' and cap==100 and method=='annual_sd' and scale==1"
x=pd.read_csv('ensemble.csv').query(s+" and omit=='none'")
m=pd.read_csv('models.csv').query(s+" and mode=='equal'").pivot(index='model',columns='radius',values='share')
print(m, (m[1000]>m[100]).sum())
fig,(a,h,b)=plt.subplots(1,3,figsize=(13,5))
c='#087578';d='#aa4a1b'
for mode,color,label in [('full',c,'All cells'),('equal',d,'Count matched')]:
 v=x[x['mode']==mode].sort_values('radius')
 b.plot(range(4),100*v.share,'o-',lw=2,color=color,label=label)
 for i,y in enumerate(v.share*100):
  if i or mode=='full':b.text(i,y+(4 if mode=='full' else -8),f'{y:.1f}',ha='center',color=color)
 ax=a if mode=='full' else h
 ax.bar(range(4),100*v.absent,color='#cedbdc',label='At least one missing')
 ax.bar(range(4),100*v.split,bottom=100*v.absent,color=c,label='Both present but separated')
 for i,y in enumerate(v.recovery*100):ax.text(i,y+1,f'{y:.1f}',ha='center')
for ax,title,unit,lim in [(a,'A   Recovery with all cells','All references (%)',56),(h,'B   Matched cell count','All references (%)',56),(b,'C   After shallow separation','Recovered references (%)',112)]:
 ax.set(xticks=range(4),xticklabels=['100','300','500','1,000'],xlabel='Search radius (km)',ylabel=unit,ylim=(0,lim),xlim=(-.45,3.45))
 ax.set_title(title,loc='left',weight='bold',fontsize=12)
 ax.spines[['top','right']].set_visible(False)
 ax.legend(loc='upper center',bbox_to_anchor=(.5,-.22),frameon=False,fontsize=9,ncol=1)
fig.subplots_adjust(bottom=.3,wspace=.32,top=.87)
fig.savefig('radius.png',dpi=240,bbox_inches='tight')

fig.savefig('radius.svg',bbox_inches='tight')
