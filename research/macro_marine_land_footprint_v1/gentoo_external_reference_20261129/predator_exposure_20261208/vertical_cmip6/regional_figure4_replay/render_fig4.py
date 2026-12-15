"""Draw manuscript Figure 4 from the verified 13-model, 38-tile SD1 replay."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
P=Path(__file__).parent
M=pd.read_csv(P/'figure4_model.csv'); E=pd.read_csv(P/'figure4_ensemble.csv')
assert len(M)==104 and len(E)==8 and M.groupby(['scenario','radius']).model.nunique().eq(13).all()
cols=['fixed_loss','cap50_loss','cap100_loss','deeper_only','shallower_only','both','adj_lower_only','adj_upper_only','adj_delta']
np.testing.assert_allclose(M.groupby(['scenario','radius'])[cols].mean().values,E.sort_values(['scenario','radius'])[cols].values,atol=1e-12,equal_nan=True)
assert np.allclose(E.fixed_loss,E.cap100_loss+E.deeper_only+E.shallower_only+E.both)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.labelsize':8,'axes.titlesize':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','xtick.labelsize':7,'ytick.labelsize':7,'axes.linewidth':.7})
f=plt.figure(figsize=(7.25,7.6),layout='constrained'); gs=f.add_gridspec(2,2,height_ratios=[1,1.48]); a=f.add_subplot(gs[0,0]); b=f.add_subplot(gs[0,1]); c=f.add_subplot(gs[1,:])
sc=['ssp245','ssp585']; lab=['SSP2-4.5','SSP5-8.5']; cl=['#8094A5','#146E83']; rads=[100,300,500,1000]
# (a) Mean losses: identical queries, increasing search cap; six curves.
styles=[('fixed_loss','Fixed depth','o','-'),('cap50_loss','≤50 m','s','--'),('cap100_loss','≤100 m','^',':')]
for i,h in enumerate(sc):
 rr=E[E.scenario.eq(h)].sort_values('radius'); assert rr.radius.tolist()==rads
 for col,_,mark,ls in styles:a.plot(rr.radius,100*rr[col],marker=mark,ls=ls,color=cl[i],ms=3.7,lw=1.35)
a.set(xticks=rads,xlabel='Search radius from anchor (km)',ylabel='Analogue loss (%)',ylim=(-2,80),title='a  Depth and horizontal search radius');a.grid(axis='y',lw=.35,color='.9');a.set_axisbelow(True)
leg=a.legend([Line2D([],[],color=x,lw=1.8) for x in cl],lab,fontsize=6.8,frameon=False,loc='upper right');a.add_artist(leg)
a.legend([Line2D([],[],color='.3',marker=m,ls=l,ms=3.5) for _,_,m,l in styles],[x[1] for x in styles],fontsize=6.6,frameon=False,loc='center right')
# (b) Partition the entire historical reference set; unconditional percentages.
colors=['#DFE5E8','#28839A','#D1A864','#9175AD','#3A4653']; labels=['Fixed-depth match','Deeper-only recovery','Shallower-only recovery','Both-direction recovery','No match to 100 m']
for i,h in enumerate(sc):
 rr=E.query('scenario==@h and radius==100').iloc[0]; vals=[1-rr.fixed_loss,rr.deeper_only,rr.shallower_only,rr.both,rr.cap100_loss]; assert abs(sum(vals)-1)<1e-9
 bot=0
 for v,co in zip(vals,colors):
  b.bar(i,100*v,bottom=bot,width=.6,color=co,edgecolor='white',linewidth=.45)
  if v>.035:b.text(i,bot+50*v,f'{100*v:.1f}',ha='center',va='center',fontsize=7,color='white' if co in [colors[1],colors[-1]] else '#20272D')
  bot+=100*v
b.set(xticks=[0,1],xticklabels=lab,ylim=(0,100),ylabel='Historical references (%)',title='b  Recovery direction at 100 km')
b.legend([Patch(fc=co) for co in colors],labels,loc='upper center',bbox_to_anchor=(.5,-.14),ncol=1,frameon=False,fontsize=6.5)
# (c) One adjacent level in either direction, individual model differences.
# Sort on high scenario difference; both scenarios display same roster/order.
high=M.query("scenario=='ssp585' and radius==100").sort_values(['adj_delta','model']); names=high.model.tolist(); assert len(names)==13
# Derive exact offset subset from actual tile output, not model names.
S=pd.read_csv(P/'figure4_support.csv'); J=S.groupby('model')[['offset_up','offset_down']].first(); exact=J.index[np.isclose(J.offset_up,J.offset_down,atol=1e-6,rtol=0)].tolist();assert len(exact)==6
for i,h in enumerate(sc):
 rr=M.query('scenario==@h and radius==100').set_index('model').loc[names]; y=np.arange(len(names))+(-.14 if i==0 else .14)
 c.scatter(100*rr.adj_delta,y,marker=['o','D'][i],s=20,c=cl[i],edgecolor='white',linewidth=.35,zorder=3)
 for k,(xx,yy) in enumerate(zip(100*rr.adj_delta,y)):
  if names[k] in exact:c.scatter(xx,yy,marker=['o','D'][i],s=43,facecolors='none',edgecolors=cl[i],linewidth=.55,zorder=2)
 mean=100*rr.adj_delta.mean(); c.axvline(mean,color=cl[i],ls='--',lw=.8,alpha=.8)
c.axvline(0,color='.55',lw=.7);c.set_yticks(range(len(names)),names);c.set_ylim(-.75,len(names)-.25);c.set_xlabel('Lower-only minus upper-only recovery (percentage points)');c.set_title('c  Equal adjacent-layer opportunity at 100 km',loc='left');c.grid(axis='y',lw=.35,color='.91');c.set_axisbelow(True)
c.legend([Line2D([],[],marker=m,color=co,ls='',ms=4) for co,m in zip(cl,['o','D'])]+[Line2D([],[],marker='o',color='.35',mfc='none',ls='',ms=6),Line2D([],[],color='.4',ls='--')],lab+['Exact equal offsets','Model mean'],frameon=False,fontsize=7,ncol=2,loc='upper center',bbox_to_anchor=(.5,-.13))
for ax in [a,b,c]:ax.tick_params(length=2.5,pad=2)
f.savefig(P/'Figure4_v08.svg');f.savefig(P/'Figure4_v08.png',dpi=450);plt.close(f)
print('Rendered Figure 4; exact-offset models:', ', '.join(exact))
