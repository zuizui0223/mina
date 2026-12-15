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
R=Path(sys.argv[1]) if len(sys.argv)>1 else P.parent
pins={
 'mina_v08_fig1/mina_v08_figure1_replay.zip':'a1e391fad9de5e0fb5ac733c6dd10da32addebd69148fab7a4297e265bff655c',
 'mina_v08_figure3_full_replay.zip':'5553f9b36006a42f81fe356dba93a266c6e6935f4fd022738192a55c2d428220',
 'regional_frame.zip':'13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060'}
for n,h in pins.items():
 assert hashlib.sha256((R/n).read_bytes()).hexdigest()==h,n
 with zipfile.ZipFile(R/n) as z:assert z.testzip() is None

def read(n,m):
 with zipfile.ZipFile(R/n) as z:return pd.read_csv(z.open(m),compression='gzip' if m.endswith('.gz') else None)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.titlesize':9,'axes.labelsize':8,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','axes.linewidth':.7,'xtick.labelsize':7,'ytick.labelsize':7})
def save(f,n):
 f.savefig(P/(n+'.svg')); f.savefig(P/(n+'.png'),dpi=450);plt.close(f)
# S1: exact, noninterpolated coastal sample locations.
D=read('mina_v08_fig1/mina_v08_figure1_replay.zip','figure1_tile.csv.gz')
assert len(D)==545130 and D.model.nunique()==27 and D.tile.nunique()==1346
Q=D.query('scale==1 and period in ["ssp245_late","ssp585_late"]')
assert Q.groupby(['tile','period']).model.nunique().eq(27).all()
M=Q.groupby(['tile','period'])[['joint_loss','joint_only','scalar_union']].mean().unstack('period')*100
M.columns=['_'.join(c) for c in M.columns]; M=M.reset_index()
G=read('regional_frame.zip','opportunity_tiles.csv').query('band_km==5').copy();assert len(G)==1722 and G.tile.is_unique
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
a=ax[1,1];a.scatter(B.x/1e6,B.y/1e6,s=3,c='#A6BFC8',lw=0);K=B[B.recorded_modern==1];a.scatter(K.x/1e6,K.y/1e6,s=9,facecolors='none',edgecolors='#B24E37',lw=.65);a.set_title('d  Fixed support and breeding records',loc='left');a.legend(handles=[Line2D([],[],ls='',marker='o',color='#A6BFC8',label='1,346 eligible tiles',ms=4),Line2D([],[],ls='',marker='o',color='#B24E37',mfc='none',label='108 modern penguin tiles',ms=4),Line2D([],[],ls='',marker='o',color='.79',label='376 excluded opportunity tiles',ms=4)],frameon=False,fontsize=6.5,loc='lower center',bbox_to_anchor=(.5,-.08))
f.suptitle('Surface climate loss across the fixed Antarctic coastal frame',fontsize=12);save(f,'FigureS1')
# S2: unconditional 3-axis losses at tracked and matched positions, not paired TS denominator.
T=read('mina_v08_figure3_full_replay.zip','figure3_model_replay.csv');assert len(T)==594 and T.groupby(['panel','cohort']).model.nunique().eq(27).all()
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
# S3: explicitly archival rounded receipts, distinct observed and projected queries.
obs=pd.read_csv(P/'S3_acoustic_receipt.csv');cl=pd.read_csv(P/'S3_swarm_climate_receipt.csv');np.testing.assert_allclose(obs.scalar_union_pct+obs.joint_only_pct,obs.joint_loss_pct,atol=.0001)
f,ax=plt.subplots(1,2,figsize=(7.4,4.5),layout='constrained');a,b=ax
x=np.arange(len(obs));a.bar(x,obs.scalar_union_pct,color='#425563',width=.62);a.bar(x,obs.joint_only_pct,bottom=obs.scalar_union_pct,color='#D28C35',width=.62)
for i,v in enumerate(obs.joint_loss_pct):a.text(i,v+2,f'{v:.2f}%',ha='center',fontsize=7)
a.set(xticks=x,xticklabels=['Shallow\n5–10 m','Same\ndepth','All nodes\n5–50 m'],ylabel='Joint T/S loss (%)',ylim=(0,87));a.set_title('a  Observed held-profile comparison',loc='left');a.legend(handles=[Patch(fc='#425563',label='Scalar-union loss'),Patch(fc='#D28C35',label='Joint-only loss')],frameon=False,fontsize=7,loc='upper right');a.text(.5,-.22,'3,448 swarms; 1,024 profiles; 15 dates\nAbsolute diagnostic tolerances',transform=a.transAxes,ha='center',fontsize=7)
for n,ls in [(8,'--'),(13,'-')]:
 v=cl[cl.models==n].sort_values('radius_km');assert len(v)==5
 for k,co,m in [('fixed_pct','#425563','o'),('cap50_pct','#A66D38','s'),('cap100_pct','#166F87','^')]:b.plot(range(5),v[k],marker=m,ms=4,ls=ls,color=co,lw=1.2)
b.set(xticks=range(5),xticklabels=['Same\ncell','100','300','500','1000'],xlabel='Search radius (km)',ylabel='Joint T/S loss (%)',ylim=(-2,95));b.set_title('b  Historical model climate at swarm depth',loc='left');b.legend(handles=[Line2D([],[],color=co,marker=m,label=l) for co,m,l in [('#425563','o','Fixed depth'),('#A66D38','s','≤50 m'),('#166F87','^','≤100 m')]]+[Line2D([],[],color='.4',ls='--',label='8 models'),Line2D([],[],color='.4',ls='-',label='13 models')],frameon=False,fontsize=6.4,loc='upper right');b.text(.5,-.22,'High emissions; annual SD1; 3 raw cells in both rosters\n8: 3,041 detections; 13: 2,864 detections',transform=b.transAxes,ha='center',fontsize=7)
f.suptitle('Depth representation at observed krill swarms',fontsize=11);save(f,'FigureS3')
# S4: original Palmer envelope and actual-location sensitivity, separate reference sets.
C=pd.read_csv(P/'S4_palmer_envelope_receipt.csv');L=pd.read_csv(P/'S4_location_receipt.csv');f,ax=plt.subplots(1,2,figsize=(7.4,4.3),layout='constrained');a,b=ax
for sp,co in [('ADPE','#425563'),('GEPE','#166F87')]:
 for sc,ls in [('ssp245','--'),('ssp585','-')]:
  v=C[(C.species==sp)&(C.scenario==sc)].sort_values('radius_km');a.plot(v.radius_km,v.loss_pct,ls=ls,marker='o',ms=3.5,color=co)
a.set(xticks=[100,300,500,1000],xlabel='Radius from breeding anchor (km)',ylabel='T/S loss (%)',ylim=(-2,85));a.set_title('a  Identical regional reference',loc='left');a.legend(handles=[Line2D([],[],color='#425563',label='Adélie-type cap'),Line2D([],[],color='#166F87',label='Gentoo-type cap'),Line2D([],[],color='.4',ls='--',label='SSP2-4.5'),Line2D([],[],color='.4',ls='-',label='SSP5-8.5')],frameon=False,fontsize=6.7)
for i,(sp,co) in enumerate([('ADPE','#425563'),('GEPE','#166F87')]):
 v=L[(L.species==sp)&(L.radius_km==100)].iloc[0];b.bar(np.arange(3)+(i-.5)*.34,[v.fixed_pct,v.own_pct,v.cap100_pct],width=.32,color=co)
b.set(xticks=np.arange(3),xticklabels=['Fixed\ndepth','Own\ncap','Shared\n100 m'],ylabel='T/S loss (%)',ylim=(0,90));b.set_title('b  Observed-location/depth references',loc='left');b.text(.5,-.22,'SSP5-8.5, 100 km from mapped marine cell\nOnly 4 raw horizontal cells; not identical references',transform=b.transAxes,ha='center',fontsize=7);a.text(.5,-.22,'13 models; 38 breeding-area tiles; annual SD1\n29 Adélie and 16 gentoo tags',transform=a.transAxes,ha='center',fontsize=7)
f.suptitle('Palmer empirical depth envelopes: separate physical diagnostics',fontsize=11);save(f,'FigureS4')
qa=dict(source_zip_sha256=pins,s1_eligible_tiles=len(B),s1_modern_penguin_tiles=int(B.recorded_modern.sum()),s1_east_tiles=len(B.query('30<=lon<=150')),s2_model_cohort_rows=len(T),s2_ensemble_rows=len(U),s3_s4_status='rendered from archived rounded receipts, no new raw-source replay')
(P/'qa.json').write_text(json.dumps(qa,indent=2)+'\n');print(qa)
