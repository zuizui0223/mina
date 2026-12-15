from pathlib import Path
import pandas as pd,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
P=Path(__file__).resolve().parent
M=pd.read_csv(P/'bridge_model.csv'); E=pd.read_csv(P/'bridge_ensemble.csv')
assert len(M)==104 and len(E)==8
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'axes.titlesize':9,'axes.labelsize':8,'xtick.labelsize':7,'ytick.labelsize':7,'svg.fonttype':'none'})
f,ax=plt.subplots(2,2,figsize=(7.5,6.2),layout='constrained',gridspec_kw={'height_ratios':[1.03,1]})
sc=['ssp245','ssp585'];lab=['SSP2-4.5','SSP5-8.5'];rad=[100,1000]; cl=['#8094A5','#146E83'];colors=['#DCE5E8','#24839A','#A6B6C0','#CE8D48','#3A4653']; labels=['Fixed-depth joint match','Split, recovered deeper only','Other split recovery','Scalar absent, recovered','No joint match to 100 m']
# a,b: same historical references; all mass including absence; identical y scale.
for a,ref,title in [(ax[0,0],'shallow','a  Shallowest-layer references'),(ax[0,1],'near30','b  Near-30-m references')]:
 for j,r in enumerate(rad):
  for i,e in enumerate(sc):
   z=E.query('radius==@r and ref==@ref and scenario==@e').iloc[0]
   vs=[z.fixed_match,z.split_deep_only,z.split_recovered-z.split_deep_only,z.absent_recovered,z.cap100_loss];assert abs(sum(vs)-1)<1e-10
   bottom=0;x=j*2.3+i*.88
   for v,co in zip(vs,colors):
    a.bar(x,100*v,bottom=bottom,width=.76,color=co,edgecolor='white',linewidth=.4);bottom+=100*v
   if z.split_deep_only>.05:a.text(x,100*(z.fixed_match+z.split_deep_only/2),f'{100*z.split_deep_only:.1f}',ha='center',va='center',color='white',fontsize=7)
 a.set(xticks=[0,.88,2.3,3.18],xticklabels=['2–4.5','5–8.5','2–4.5','5–8.5'],ylim=(0,110),ylabel='All historical references (%)',title=title)
 a.text(.44,104,'100 km',ha='center',fontsize=7);a.text(2.74,104,'1,000 km',ha='center',fontsize=7)
 a.tick_params(axis='x',length=0);a.set_yticks([0,25,50,75,100]);a.set_axisbelow(True)
ax[0,0].legend([Patch(fc=c) for c in colors],labels,frameon=False,fontsize=6.4,loc='upper center',bbox_to_anchor=(.5,-.19),ncol=1)
# c: conditional paired set; same query in two scenarios, support displayed separately.
a=ax[1,0]
for j,r in enumerate(rad):
 for i,ref in enumerate(['shallow','near30']):
  z=E.query('radius==@r and ref==@ref').set_index('scenario').loc[sc];x=j*2.2+i*.85
  a.plot([x-.16,x+.16],100*z.paired_disjoint_fraction,marker='o',ms=3.5,color='#465B67',lw=1.2)
  a.scatter([x-.16,x+.16],100*z.paired_split_deep_fraction,c=cl,s=22,marker='D',edgecolors='white',linewidth=.3,zorder=3)
  a.text(x,21.3,f'{100*z.paired.iloc[0]:.1f}%',ha='center',fontsize=6.8,color='.35')
a.set(xticks=[0,.85,2.2,3.05],xticklabels=['Shallow','30 m','Shallow','30 m'],ylim=(-.7,23),ylabel='Paired references (%)',title='c  Split and deeper recovery (support above)')
a.text(.425,-3.9,'100 km',ha='center',fontsize=7,clip_on=False);a.text(2.625,-3.9,'1,000 km',ha='center',fontsize=7,clip_on=False)
a.legend(handles=[Line2D([],[],marker='o',color='#465B67',label='Split (moderate → high)',ms=3.5),Line2D([],[],marker='D',ls='',color=cl[0],label='Deeper-only (moderate)',ms=4),Line2D([],[],marker='D',ls='',color=cl[1],label='Deeper-only (high)',ms=4)],frameon=False,fontsize=6.3,loc='upper left',bbox_to_anchor=(0,-.33))
# d: individual high scenario shallow recovery; model weight sensitivity.
a=ax[1,1];z=M.query('ref=="shallow" and scenario=="ssp585"').pivot(index='model',columns='radius',values='split_deep_only')*100
for j,r in enumerate(rad):
 vals=z[r].sort_values();a.scatter(j+np.linspace(-.15,.15,len(vals)),vals,s=20,facecolor='none',edgecolor='#146E83',lw=.75);a.scatter(j,vals.mean(),marker='D',s=30,color='#146E83',zorder=4);a.scatter(j,vals.drop('MRI-ESM2-0').mean(),marker='s',s=25,color='#CE8D48',zorder=4)
a.set(xticks=[0,1],xticklabels=['100 km','1,000 km'],ylim=(-3,105),ylabel='All references recovered from split (%)',title='d  Shallow reference, high emissions');a.grid(axis='y',color='.92',lw=.4);a.set_axisbelow(True);a.legend(handles=[Line2D([],[],marker='o',mfc='none',mec='#146E83',ls='',label='Individual GCM',ms=4),Line2D([],[],marker='D',color='#146E83',ls='',label='Model mean',ms=4),Line2D([],[],marker='s',color='#CE8D48',ls='',label='Mean without MRI',ms=4)],frameon=False,fontsize=6.6,loc='upper left')
f.savefig(P/'FigureS5_bridge.png',dpi=450);f.savefig(P/'FigureS5_bridge.svg');plt.close(f)
