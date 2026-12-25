"""Render Fig. 2 from the audited primary 27-model replay and archived rank summary."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle
from matplotlib.lines import Line2D
P=Path(__file__).parent
M=pd.read_csv(P/'figure2_model.csv'); E=pd.read_csv(P/'figure2_ensemble.csv').iloc[0]
assert len(M)==27 and (M.delta_disjoint_pp>0).all() and (M.delta_distance_km>0).all()
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.labelsize':8,'axes.titlesize':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','xtick.labelsize':7,'ytick.labelsize':7,'axes.linewidth':.7})
mod,high='#8094A5','#146E83'; temp,salt='#C58A42','#28839A'; ink='#303B45'
f=plt.figure(figsize=(7.25,6.6),layout='constrained'); gs=f.add_gridspec(2,3,height_ratios=[1,1.04]); a,b,c=[f.add_subplot(gs[0,i]) for i in range(3)]; d,e,h=[f.add_subplot(gs[1,i]) for i in range(3)]
# (a) schematic, not geographic data.
a.set(xlim=(0,1),ylim=(0,1));a.axis('off');a.set_title('a  Match-set geometry',loc='left',pad=7)
for yy,title in [(0.69,'Joint match'),(0.28,'Disjoint matches')]:
 a.add_patch(Rectangle((.03,yy-.17),.94,.3,fc='#F0F4F6',ec='none'))
 centers=(.40,.60) if yy>.5 else (.24,.76)
 for x,col,t in zip(centers,[temp,salt],['T','S']):
  a.add_patch(Ellipse((x,yy-.01),.32,.21,fc=col,ec=col,alpha=.65));a.text(x,yy-.01,t,ha='center',va='center',color='white',weight='bold',fontsize=9)
 a.text(.5,yy+.16,title,ha='center',va='center',fontsize=8)
 if yy<.5:
  a.annotate('',xy=(.60,yy-.01),xytext=(.40,yy-.01),arrowprops={'arrowstyle':'<->','color':ink,'lw':.85});a.text(.50,yy-.075,'distance',ha='center',va='top',fontsize=6.5,color=ink)
a.text(.5,.025,'Schematic: T = temperature, S = salinity',ha='center',fontsize=6.5,color='#53636F')
# (b,c) each model shown separately, common paired reference set within model.
for ax,col,fac,title,ylab,lim in [(b,'paired_disjoint',100,'b  Disjoint match sets','Paired references (%)',None),(c,'paired_distance',1,'c  Minimum separation','Mean minimum distance (km)',None)]:
 lo=M['mod_'+col].to_numpy()*fac;hi=M['high_'+col].to_numpy()*fac
 for l,r in zip(lo,hi):ax.plot([0,1],[l,r],color='#AAB7C1',lw=.65,alpha=.75,zorder=1)
 ax.scatter(np.zeros(27),lo,s=12,c=mod,edgecolor='white',linewidth=.25,zorder=2);ax.scatter(np.ones(27),hi,s=12,c=high,edgecolor='white',linewidth=.25,zorder=2)
 av=np.array([E['mod_'+col],E['high_'+col]])*fac;ax.plot([0,1],av,color=ink,lw=1.6,zorder=3);ax.scatter([0,1],av,marker='D',s=35,c=[mod,high],edgecolor=ink,linewidth=.6,zorder=4)
 ax.set(xticks=[0,1],xticklabels=['SSP2-4.5','SSP5-8.5'],xlim=(-.18,1.20),ylim=(0,max(hi)*1.2),ylabel=ylab,title=title);ax.grid(axis='y',color='.9',lw=.35);ax.set_axisbelow(True)
 ax.text(.04,.96,'27 / 27 increase',transform=ax.transAxes,ha='left',va='top',fontsize=7,color=ink)
 ax.annotate(f'{av[0]:.2f}',(.0,av[0]),xytext=(5,9),textcoords='offset points',fontsize=7,color=ink);ax.annotate(f'{av[1]:.2f}',(1,av[1]),xytext=(-6,10),textcoords='offset points',ha='right',fontsize=7,color=ink)
# (d) overlapping flags, unconditional 3-axis reference denominator.
labels=['Ice–T','Ice–S','T–S']; keys=['ice_temp','ice_salt','temp_salt']; xx=np.arange(3);width=.33
for s,co,off in [('mod',mod,-width/2),('high',high,width/2)]:
 y=[100*E[s+'_'+k] for k in keys];d.bar(xx+off,y,width,color=co,label='SSP2-4.5' if s=='mod' else 'SSP5-8.5')
 for x,v in zip(xx+off,y):d.text(x,v+.22,f'{v:.1f}',ha='center',va='bottom',fontsize=6.4)
d.set(xticks=xx,xticklabels=labels,ylabel='All references (%)',title='d  Empty pair intersections',ylim=(0,16.4));d.legend(frameon=False,fontsize=6.5,loc='upper left');d.grid(axis='y',lw=.35,color='.9');d.set_axisbelow(True)
# (e) exact summary from noncoincidence_mechanism/RESULT.md; rank permutation not replayed here.
rank=pd.DataFrame({'term':['Marginal values','Rank arrangement'],'contribution_pp':[7.79312,1.70123],'source':['archived three-axis symmetric accounting']*2});rank.to_csv(P/'figure2_rank_archived_summary.csv',index=False)
e.bar([0,1],rank.contribution_pp,color=[temp,salt],width=.55)
for x,v in enumerate(rank.contribution_pp):e.text(x,v+.18,f'{v:+.2f}',ha='center',fontsize=7)
e.set(xticks=[0,1],xticklabels=['Marginal\nvalues','Rank\narrangement'],ylabel='Change in joint-only loss (pp)',title='e  Three-axis accounting',ylim=(0,10));e.text(.5,.95,'Archived summary',transform=e.transAxes,ha='center',va='top',fontsize=6.5,color='#53636F');e.grid(axis='y',color='.9',lw=.35);e.set_axisbelow(True)
# (f) T/S factorial accounting, independently replayed; two decompositions, not additive together.
terms=[E.TS_component1_pp,E.TS_component2_pp,E.mean_residual_component1_pp,E.mean_residual_component2_pp]; x=[0,1,2.5,3.5];h.bar(x,terms,color=[temp,salt,'#607A8D','#9BAEBB'],width=.65)
for xi,v in zip(x,terms):h.text(xi,v+.18,f'{v:+.2f}',ha='center',fontsize=7)
h.set(xticks=x,xticklabels=['T','S','Mean','Residual'],ylabel='Change in T–S disjoint loss (pp)',title='f  Two-axis field swaps',ylim=(0,10));h.axvline(1.75,color='.8',lw=.65);h.text(.5,9.4,'Fields',ha='center',fontsize=6.5);h.text(3,9.4,'Spatial terms',ha='center',fontsize=6.5);h.grid(axis='y',color='.9',lw=.35);h.set_axisbelow(True)
for ax in [b,c,d,e,h]:ax.tick_params(length=2.5,pad=2)
f.savefig(P/'Figure2_v08.svg');f.savefig(P/'Figure2_v08.png',dpi=450);f.savefig(P/'preview.png',dpi=145);plt.close(f)
print('rendered Figure 2')
