"""Render Fig. 5 from score.py results and pinned BAS derived envelopes."""
import sys, pathlib, zipfile, hashlib, json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
P=pathlib.Path(__file__).parent
I=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else P.parent
p=pd.read_csv(P/'physical.csv').query("method=='annual_sd' and scale==1 and radius==100")
s=pd.read_csv(P/'species.csv').query("method=='annual_sd' and scale==1 and radius==100")
assert len(p)==52 and len(s)==468 and s.unsupported.eq(0).all()
assert p.groupby(['site','scenario']).model.nunique().eq(13).all()
assert s.groupby(['site','scenario','cohort','species']).model.nunique().eq(13).all()
assert np.allclose(p.fixed_loss,p.cap100_loss+p.deeper_only+p.shallower_only+p.both)
site=['BISC','GOPT']; sc=['ssp245','ssp585']; sp=['ADPE','CHPE','GEPE']
lab=['Biscoe','Signy']; bird=['Adélie','Chinstrap','Gentoo']; cl=['#B45940','#7867A5','#147F8B']
# Report across-deployment percentiles, not uncertainty or individual locations.
D=[]; pins=json.loads((P/'qa.json').read_text())['archive_sha256']
for k in sp:
 fn='signy-'+k.lower()+'.zip'; z=I/fn; assert hashlib.sha256(z.read_bytes()).hexdigest()==pins[fn]
 with zipfile.ZipFile(z) as f: d=pd.read_csv(f.open('envelopes.csv'))
 d=d.query("site=='SI' and kind=='time_samples' and window_min==61 and quantile==.95 and boundary_m==0")
 q=np.quantile(d.cap,[.05,.25,.5,.75,.95]);D.append(dict(species=k,n=len(d),p05=q[0],p25=q[1],median=q[2],p75=q[3],p95=q[4],above100=int((d.cap>100).sum())))
D=pd.DataFrame(D);assert D.n.tolist()==[47,118,11]
D.to_csv(P/'figure5_depth_summary.csv',index=False)
# Freeze all plotted model-level inputs, only derived results.
p.to_csv(P/'figure5_physical.csv',index=False);s.to_csv(P/'figure5_species.csv',index=False)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.labelsize':8,'axes.titlesize':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','xtick.labelsize':7,'ytick.labelsize':7,'axes.linewidth':.7})
f,axs=plt.subplots(3,2,figsize=(7.25,8.3),layout='constrained')
a,b,c,d,e,g=axs.flat
hi=p.query("scenario=='ssp585'")
# (a) all-query masses stack to 100.
colors=['#DFE5E8','#28839A','#D1A864','#9175AD','#3A4653']
for i,k in enumerate(site):
 r=hi[hi.site.eq(k)].mean(numeric_only=True); vals=[1-r.fixed_loss,r.deeper_only,r.shallower_only,r.both,r.cap100_loss]; assert abs(sum(vals)-1)<1e-9
 bottom=0
 for v,col in zip(vals,colors):
  a.bar(i,100*v,bottom=bottom,width=.56,color=col,edgecolor='white',linewidth=.5)
  if v>.035:a.text(i,bottom+50*v,f'{100*v:.1f}',ha='center',va='center',fontsize=7,color='white' if col in [colors[1],colors[-1]] else '#20272D')
  bottom+=100*v
a.set(xticks=[0,1],xticklabels=lab,ylim=(0,100),ylabel='Historical references (%)',title='a  Fixed-depth loss and recovery')
a.legend([Patch(fc=colors[i]) for i in [0,1,4]],['Fixed-depth match','Deeper-only recovery','No match to 100 m'],frameon=False,fontsize=6.7,loc='upper center',bbox_to_anchor=(.5,-.14),ncol=1)
# (b) same horizontal cells and one neighboring level per direction.
for i,k in enumerate(site):
 for j,h in enumerate(sc):
  rr=p[p.site.eq(k)&p.scenario.eq(h)].sort_values('model'); v=100*rr.adj_delta.to_numpy(); x=i*1.35+(-.20 if j==0 else .20); jitter=np.linspace(-.085,.085,len(v)); co=['#8094A5','#146E83'][j]
  b.scatter(x+jitter,v,s=13,facecolors='none',edgecolors=co,linewidth=.7,zorder=2);b.scatter(x,v.mean(),marker='D',s=34,c=co,edgecolor='white',linewidth=.5,zorder=3)
b.axhline(0,color='.55',lw=.7);b.set(xticks=[0,1.35],xticklabels=lab,ylabel='Lower-only − upper-only (pp)',title='b  Equal adjacent-layer opportunity')
b.legend([Line2D([],[],marker='o',mfc='none',mec=co,ls='') for co in ['#8094A5','#146E83']],['SSP2-4.5','SSP5-8.5'],loc='upper center',bbox_to_anchor=(.5,-.14),ncol=2,frameon=False,fontsize=7)
# (c) actual observed depth envelopes, before clipping.
for i,r in D.iterrows():
 c.plot([i,i],[r.p05,r.p95],color=cl[i],lw=1.2);c.plot([i,i],[r.p25,r.p75],color=cl[i],lw=6,solid_capstyle='butt');c.scatter(i,r['median'],marker='D',s=28,color='white',edgecolor=cl[i],zorder=3);c.text(i,5,f'n = {r.n}',ha='center',fontsize=7)
c.axhline(100,ls='--',color='.4',lw=.75);c.text(.54,103,'100 m cap',ha='center',fontsize=6.8);c.set(xlim=(-.5,2.5),xticks=range(3),xticklabels=bird,ylim=(0,max(115,D.p95.max()*1.08)),ylabel='Deployment depth q95 (m)',title='c  Signy observed depth envelopes')
# model dots + species mean; same model/reference within a group.
def groupplot(ax,groups,labels,scenario,cohort='all',increment=False):
 for i,(k,h) in enumerate(groups):
  for j,t in enumerate(sp):
   rr=s[s.site.eq(k)&s.cohort.eq(h)&s.species.eq(t)]
   if increment:
    z=rr.pivot(index='model',columns='scenario',values='loss');v=100*(z.ssp585-z.ssp245).to_numpy()
   else:v=100*rr[rr.scenario.eq(scenario)].sort_values('model').loss.to_numpy()
   assert len(v)==13 and np.isfinite(v).all();x=i*1.2+(j-1)*.25
   ax.scatter(x+np.linspace(-.055,.055,13),v,s=12,facecolors='none',edgecolors=cl[j],linewidth=.65,alpha=.85)
   ax.scatter(x,v.mean(),s=31,marker='D',c=cl[j],edgecolor='white',linewidth=.45,zorder=4)
 ax.set_xticks(np.arange(len(groups))*1.2,labels);ax.set_xlim(-.55,(len(groups)-1)*1.2+.55)
 if not increment:ax.set_ylim(-3,103)
 else:ax.axhline(0,color='.55',lw=.7)
 ax.grid(axis='y',lw=.35,color='.9');ax.set_axisbelow(True)
groupplot(d,[(k,'all') for k in site],lab,'ssp585');d.set(ylabel='Analogue loss (%)',title='d  Same envelopes, local climates')
d.legend([Line2D([],[],marker='D',color=t,ls='') for t in cl],bird,frameon=False,fontsize=6.6,loc='upper right')
groupplot(e,[('GOPT','2013_guard'),('GOPT','2013_incubation')],['Guard','Incubation'],'ssp585');e.set(ylabel='Analogue loss (%)',title='e  Signy: stage-matched contrasts')
groupplot(g,[(k,'all') for k in site],lab,None,increment=True);g.set(ylabel='SSP5-8.5 − SSP2-4.5 (pp)',title='f  Emissions scenario increment')
for ax in axs.flat:ax.tick_params(length=2.5,pad=2)
f.savefig(P/'Figure5_v08.svg');f.savefig(P/'Figure5_v08.png',dpi=450)
plt.close(f)
print(D.to_string(index=False))
