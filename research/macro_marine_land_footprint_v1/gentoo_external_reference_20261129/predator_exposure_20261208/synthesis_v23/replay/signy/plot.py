from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
import pandas as pd,numpy as np
R=Path(__file__).resolve().parent
dest=R.parents[1]/'figures'
dest.mkdir(exist_ok=True)
t=pd.read_csv(R/'inputs/Signy_q95.csv')
d=pd.read_csv(R/'tables/TableS13_Signy.csv').query("definition=='time_q95'").set_index('comparison')
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':11.5,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.top':False,'axes.edgecolor':'#9EACB1','svg.fonttype':'none','svg.hashsalt':'Signy1612','pdf.fonttype':42,'text.color':'#16334A','xtick.color':'#315062','ytick.color':'#16334A','axes.labelcolor':'#16334A'})
fig=plt.figure(figsize=(9.0,7.0))
ax=fig.add_axes([.272,.628,.657,.240])
bx=fig.add_axes([.272,.112,.610,.318])
for a in (ax,bx):
    a.set_axisbelow(True);a.grid(axis='x',color='#E2E9EA',lw=.85)
    a.tick_params(axis='y',length=0,pad=11)
    a.tick_params(axis='x',length=3,pad=5)
for h,tag,title in [(.953,'A','Depth limits derived from individual deployments'),(.470,'B','Difference in the fraction of unmatched conditions')]:
    fig.text(.034,h,tag,color='#008477',weight='bold',fontsize=15)
    fig.text(.088,h,title,fontsize=14.3,weight='bold')
colors=['#1369A0','#BC5414']
for i,name in enumerate(['Adélie','Chinstrap']):
    x=.286+i*.183
    fig.text(x,.899,['●','▲'][i],color=colors[i],fontsize=12.3)
    fig.text(x+.027,.90,name,fontsize=11.5)
fig.text(.918,.90,'100 m cap',color='#4B6271',ha='right',fontsize=10.5)
ax.axvline(100,color='#8098A2',ls='--',lw=1.1)
for row,(y,s) in enumerate([(2011,'Guard'),(2013,'Guard'),(2013,'Incubation')]):
    for j,sp in enumerate(['ADPE','CHPE']):
        values=np.minimum(t[(t.species==sp)&(t.season==y)&(t.stage==s)].cap_time.to_numpy(),100)
        pts=[]
        for x in sorted(values):
            for offset in [0,.157,-.157,.314,-.314]:
                if all(abs(x-x2)>1.78 or abs(offset-o2)>.156 for x2,o2 in pts):break
            pts.append((x,offset))
        ax.scatter([a for a,b in pts],[2-row+.208-j*.416+b for a,b in pts],s=[38,48][j],marker=['o','^'][j],color=colors[j],ec='white',lw=.5,zorder=4)
for y in [.5,1.5]: ax.axhline(y,color='#EEF1F1')
ax.set(yticks=[2,1,0],yticklabels=['2011 guard','2013 guard','2013 incubation'],ylim=(-.56,2.56),xlim=(18,103),xticks=np.arange(20,101,10),xlabel='Deployment depth limit (m)')
ax.xaxis.labelpad=6
bx.axvline(0,color='#496877',lw=1.15)
bx.axhspan(-.5,1.5,color='#F0F5F6',zorder=0)
lab=['All deployments','2011 guard','2013 guard','2013 incubation','Equal groups','Equal years']
for i,key in enumerate(['pooled','2011_Guard','2013_Guard','2013_Incubation','common_cells_equal','common_cells_year_equal']):
    u=d.loc[key];h=5-i;x=u.gap_pp
    col='#008477' if i<4 else '#304E66'
    bx.plot([u.omit_deployment_min,u.omit_deployment_max],[h,h],color=col,lw=2,marker='|',ms=9,mew=1.6)
    bx.scatter([x],[h],s=63,marker='D',facecolor=col,ec='white',lw=.8,zorder=3)
    bx.text(21.35,h,f'{x:+.2f}'.replace('-','−'),ha='right',va='center',fontsize=10.8,weight='bold',color=col,clip_on=False)
bx.set(yticks=[5,4,3,2,1,0],yticklabels=lab,ylim=(-.52,5.52),xlim=(-15.4,16.4),xticks=np.arange(-15,16,5),xlabel='Chinstrap minus Adélie (percentage points)')
bx.xaxis.labelpad=6
for ext in ['svg','png','pdf']:
    fig.savefig(dest/('FigureS7.'+ext),dpi=250,metadata={'CreationDate':None} if ext=='pdf' else ({'Date':None} if ext=='svg' else {}))

