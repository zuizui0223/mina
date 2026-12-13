"""Render Figure 1 from the replayed 27-model three-axis partition."""
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
P=Path(__file__).parent
M=pd.read_csv(P/'figure1_model.csv');E=pd.read_csv(P/'figure1_ensemble.csv');assert len(M)==405 and len(E)==15
cols=['scalar_union','joint_only','joint_match','joint_loss']
np.testing.assert_allclose(M.groupby(['period','scale'])[cols].mean().values,E.sort_values(['period','scale'])[cols].values,atol=1e-12)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.labelsize':8,'axes.titlesize':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','xtick.labelsize':7,'ytick.labelsize':7,'axes.linewidth':.7})
f=plt.figure(figsize=(7.25,7.6),layout='constrained'); gs=f.add_gridspec(2,2,height_ratios=[1,1.55]); a=f.add_subplot(gs[0,0]); b=f.add_subplot(gs[0,1]); c=f.add_subplot(gs[1,:])
periods=['historical_split','ssp245_mid','ssp585_mid','ssp245_late','ssp585_late']; labels=['Historical\nsplit','Mid\n2–4.5','Mid\n5–8.5','Late\n2–4.5','Late\n5–8.5'];pal=['#3A4653','#D28C35','#DCE5E8'];names=['At least one scalar absent','Individual matches, no joint match','Joint match exists']
R=E.query('scale==1').set_index('period').loc[periods]; bot=np.zeros(5)
for col,co in zip(cols,pal):
 val=100*R[col].values;a.bar(range(5),val,bottom=bot,color=co,width=.69,edgecolor='white',linewidth=.45);bot+=val
for i,r in enumerate(R.itertuples()):
 a.text(i,100*r.joint_loss+1.3,f'{100*r.joint_loss:.1f}',ha='center',va='bottom',fontsize=7,fontweight='medium',color='#27333A')
a.set(xticks=range(5),xticklabels=labels,ylabel='Historical reference conditions (%)',ylim=(0,100),title='a  Surface analogue partition');a.legend([Patch(fc=co) for co in pal],names,loc='upper center',bbox_to_anchor=(.5,-.19),frameon=False,fontsize=6.7);a.tick_params(axis='x',length=0)
# b: absolute loss under all three annual-variability tolerance settings.
scenarios=[('ssp245_mid','Mid: SSP2-4.5','#8296A7','--','o'),('ssp585_mid','Mid: SSP5-8.5','#C78E48','--','s'),('ssp245_late','Late: SSP2-4.5','#176F87','-','o'),('ssp585_late','Late: SSP5-8.5','#934C32','-','s')]
for p,l,co,ls,mk in scenarios:
 x=E[E.period.eq(p)].sort_values('scale');b.plot(x.scale,100*x.joint_loss,label=l,color=co,ls=ls,marker=mk,ms=4,lw=1.4)
b.set(xticks=[.5,1,2],xticklabels=['0.5','1','2'],xlabel='Tolerance (historical annual SD)',ylabel='Joint analogue loss (%)',ylim=(-1,57),title='b  Tolerance sensitivity');b.grid(axis='y',lw=.4,color='.9');b.set_axisbelow(True);b.legend(frameon=False,fontsize=6.7,loc='upper right')
# c: paired model-wise high-minus-moderate differences at late century, identical scales.
W=M.query('scale==1').pivot(index='model',columns='period',values=['joint_loss','joint_only','scalar_union']);j=100*(W.joint_loss.ssp585_late-W.joint_loss.ssp245_late);o=100*(W.joint_only.ssp585_late-W.joint_only.ssp245_late);u=100*(W.scalar_union.ssp585_late-W.scalar_union.ssp245_late);np.testing.assert_allclose(j,o+u,atol=1e-10);order=j.sort_values().index;yy=np.arange(len(order));j=j.loc[order];o=o.loc[order];u=u.loc[order]
c.scatter(j,yy+.16,s=17,marker='o',color='#253C4A',label='Total joint loss',zorder=3);c.scatter(o,yy-.16,s=17,marker='D',color='#D28C35',label='Joint-only loss',zorder=3);c.axvline(0,color='.55',lw=.8);c.axvline(j.mean(),color='#253C4A',ls='--',lw=.9);c.axvline(o.mean(),color='#D28C35',ls='--',lw=.9);c.set(yticks=yy,yticklabels=order,ylim=(-.8,len(order)-.2),xlabel='SSP5-8.5 minus SSP2-4.5 (percentage points)',title='c  Late-century paired model contrasts (annual SD1)');c.tick_params(axis='y',labelsize=6);c.grid(axis='y',lw=.3,color='.92');c.set_axisbelow(True);c.legend(handles=[Line2D([],[],marker='o',color='#253C4A',ls='',ms=4,label='Total joint loss'),Line2D([],[],marker='D',color='#D28C35',ls='',ms=4,label='Joint-only loss'),Line2D([],[],color='.45',ls='--',label='Equal-model means')],frameon=False,fontsize=7,ncol=3,loc='upper center',bbox_to_anchor=(.5,-.12))
for ax in (a,b,c):ax.tick_params(length=2.5,pad=2)
f.savefig(P/'Figure1_v08.svg');f.savefig(P/'Figure1_v08.png',dpi=450);plt.close(f)
print('Rendered Figure 1')
