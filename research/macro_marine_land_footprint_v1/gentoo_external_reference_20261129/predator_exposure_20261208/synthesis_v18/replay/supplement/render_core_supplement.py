"""Render supplemental figures from verified prior replay outputs and archived result receipts.
No new climate extraction, model fitting, or ecological endpoint.
"""
from pathlib import Path
import hashlib, zipfile, sys, json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from pyproj import Transformer
P=Path(__file__).resolve().parent

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.titlesize':9,'axes.labelsize':8,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','axes.linewidth':.7,'xtick.labelsize':7,'ytick.labelsize':7})
def save(f,n):
 f.savefig(P/(n+'.svg')); f.savefig(P/(n+'.png'),dpi=450);plt.close(f)
# S1: exact, noninterpolated coastal sample locations.
D=pd.read_csv(P.parent/'fig1'/'figure1_tile.csv.gz',compression='gzip')
assert len(D)==545130 and D.model.nunique()==27 and D.tile.nunique()==1346
Q=D.query('scale==1 and period in ["ssp245_late","ssp585_late"]')
assert Q.groupby(['tile','period']).model.nunique().eq(27).all()
M=Q.groupby(['tile','period'])[['joint_loss','joint_only','scalar_union']].mean().unstack('period')*100
M.columns=['_'.join(c) for c in M.columns]; M=M.reset_index()
G=pd.read_csv(P/'coastal_frame_projection.csv').query('band_km==5').copy();assert len(G)==1722 and G.tile.is_unique
A=G.merge(M,on='tile',how='left',validate='one_to_one');A['eligible']=A.joint_loss_ssp585_late.notna();A['joint_only_delta']=A.joint_only_ssp585_late-A.joint_only_ssp245_late
B=A[A.eligible].copy();assert len(B)==1346 and int(B.recorded_modern.sum())==108
assert abs(B.joint_loss_ssp585_late.mean()-30.44)<.0051 and abs(B.joint_only_ssp585_late.mean()-16.19)<.0051
for sel,joint,only,n in [(B.query('30<=lon<=150'),46.10,20.97,339),(B[B.recorded_modern==1],19.43,13.10,108)]:
 assert len(sel)==n and abs(sel.joint_loss_ssp585_late.mean()-joint)<.0051 and abs(sel.joint_only_ssp585_late.mean()-only)<.0051
A.to_csv(P/'S1_coastal_tiles.csv',index=False)
f,ax=plt.subplots(2,2,figsize=(7.4,7.8),layout='constrained');trans=Transformer.from_crs(4326,3031,always_xy=True)
for a in ax.flat:
 for lat in [-60,-70,-80]:
  x,y=trans.transform(np.linspace(-180,180,361),np.full(361,lat));a.plot(np.array(x)/1e6,np.array(y)/1e6,color='.88',lw=.5,zorder=0)
 for lon in range(-180,180,45):
  x,y=trans.transform(np.full(91,lon),np.linspace(-90,-60,91));a.plot(np.array(x)/1e6,np.array(y)/1e6,color='.9',lw=.4,zorder=0)
 for lon,label in [(0,'0°'),(90,'90°E'),(180,'180°'),(-90,'90°W')]:
  x,y=trans.transform(lon,-59);a.text(x/1e6,y/1e6,label,fontsize=6,ha='center',va='center',color='.42')
 a.set(xlim=(-3.55,3.55),ylim=(-3.55,3.55),aspect='equal');a.axis('off')
 a.scatter(A.loc[~A.eligible,'x']/1e6,A.loc[~A.eligible,'y']/1e6,s=2,c='.79',lw=0)
for a,col,title in zip(ax.flat[:3],['joint_loss_ssp585_late','joint_only_ssp585_late','joint_only_delta'],['a  Total joint loss, SSP5-8.5','b  Joint-only loss, SSP5-8.5','c  Joint-only change, high − moderate']):
 v=B[col].to_numpy();norm=TwoSlopeNorm(vcenter=0,vmin=-max(abs(v)),vmax=max(abs(v))) if col.endswith('delta') else Normalize(0,100)
 sc=a.scatter(B.x/1e6,B.y/1e6,s=4,c=v,cmap='RdBu_r' if col.endswith('delta') else 'viridis',norm=norm,lw=0);a.set_title(title,loc='left');cb=f.colorbar(sc,ax=a,orientation='horizontal',fraction=.055,pad=.01,shrink=.8);cb.set_label('Percentage points' if col.endswith('delta') else 'Historical references (%)')
a=ax[1,1];a.scatter(B.x/1e6,B.y/1e6,s=3,c='#A6BFC8',lw=0);K=B[B.recorded_modern==1];a.scatter(K.x/1e6,K.y/1e6,s=9,facecolors='none',edgecolors='#B24E37',lw=.65);a.set_title('d  Fixed support and breeding records',loc='left');a.legend(handles=[Line2D([],[],ls='',marker='o',color='#A6BFC8',label='1,346 eligible tiles',ms=4),Line2D([],[],ls='',marker='o',color='#B24E37',mfc='none',label='108 modern penguin tiles',ms=4),Line2D([],[],ls='',marker='o',color='.79',label='376 excluded opportunity tiles',ms=4)],frameon=False,fontsize=6.5,loc='lower center',bbox_to_anchor=(.5,-.24))
f.suptitle('Surface climate loss across the fixed Antarctic coastal frame',fontsize=12);save(f,'FigureS1')
# S2: unconditional 3-axis losses at tracked and matched positions, not paired TS denominator.
T=pd.read_csv(P.parent/'fig3'/'figure3_model_replay.csv');assert len(T)==594 and T.groupby(['panel','cohort']).model.nunique().eq(27).all()
cols=[p+'_'+m for p in ['moderate','high'] for m in ['scalar_union','joint_only','joint_loss']]
U=T.groupby(['panel','cohort'])[cols].mean()*100
for p in ['moderate','high']:np.testing.assert_allclose(U[p+'_scalar_union']+U[p+'_joint_only'],U[p+'_joint_loss'],atol=1e-10)
assert abs(U.loc[('NPDC restricted petrel','used'),'high_joint_loss']-49.83)<.0051 and abs(U.loc[('Hukuro ADPE unknown','used'),'high_joint_loss']-39.91)<.0051
U.to_csv(P/'S2_tracked_ensemble.csv');T[['panel','cohort','model','institution']+cols].to_csv(P/'S2_tracked_models.csv',index=False)
order=['Signy ADPE creche','Signy ADPE guard','Signy ADPE incubation','Signy CHPE creche','Signy CHPE guard','Signy CHPE incubation','Signy GEPE guard','Signy GEPE incubation','Hukuro ADPE unknown','Pointe Geologie ADPE unknown','NPDC restricted petrel'];labels=[x.replace('creche','crèche').replace('Geologie','Géologie').replace('NPDC restricted petrel','Antarctic petrel') for x in order]
f,ax=plt.subplots(1,2,figsize=(8.25,5.9),sharey=True,layout='constrained');y=np.arange(11)
for a,p,label in zip(ax,['moderate','high'],['a  SSP2-4.5','b  SSP5-8.5']):
 for co,off,alpha in [('used',-.17,1),('available',.17,.5)]:
  v=U.xs(co,level='cohort').loc[order];u=v[p+'_scalar_union'];j=v[p+'_joint_only'];a.barh(y+off,u,height=.3,color='#425563',alpha=alpha);a.barh(y+off,j,left=u,height=.3,color='#D28C35',alpha=alpha)
 a.set_title(label,loc='left');a.set(xlim=(0,65),xlabel='Historical reference conditions (%)',yticks=y,yticklabels=labels,ylim=(10.65,-.65));a.grid(axis='x',color='.9',lw=.4);a.set_axisbelow(True)
ax[0].legend(handles=[Patch(fc='#425563',label='At least one scalar absent'),Patch(fc='#D28C35',label='Individual matches, no joint match'),Patch(fc='.25',label='Used (upper bar)'),Patch(fc='.6',alpha=.5,label='Available (lower bar)')],frameon=False,fontsize=6.8,loc='upper center',bbox_to_anchor=(.55,-.14));f.suptitle('Three-axis surface loss in observed-use and matched waters',fontsize=11);save(f,'FigureS2')
