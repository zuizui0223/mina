from pathlib import Path
import json,pandas as pd,numpy as np,sys
R=Path(__file__).resolve().parent;B=Path(sys.argv[1])
cfg=json.loads((B/'input/constants.json').read_text());ms=list(cfg['LOCAL'])
a=pd.read_csv(B/'out/scores_model.csv').query('group!="anchor" and radius==100').copy();a.site=a.site.astype(int)
b=pd.read_csv(R/'scores.csv')
t=pd.read_csv(B/'out/roster.csv')
x=pd.concat([a,b]).rename(columns={'site':'tile'}).merge(t,on='tile')
x['50m_extra_pp']=x.to50_pct-x.to100_pct
ks=['tile','model','block','lon','lat','recorded_ADPE','group']
cols=['to100_pct','ADPE_pct','ADPE_extra_pp','CHPE_extra_pp','GEPE_extra_pp','50m_extra_pp']
w=x.set_index(ks+['scenario'])[cols].unstack()
w.columns=['_'.join(v) for v in w.columns];w=w.reset_index()
for c in cols:w[c+'_delta']=w[c+'_ssp585']-w[c+'_ssp245']
f=w[w.model.isin(ms)].copy()
assert len(f)==107*3 and f.groupby('tile').size().eq(3).all()
f.to_csv(R/'paired.csv',index=False)
z=f.groupby(['tile','block','lat','lon','recorded_ADPE'])[w.columns[len(ks):]].mean().reset_index()
z.to_csv(R/'tiles.csv',index=False)
L=[]
for name,d in [('original13',w[w.group!='expanded']),('original3',f[f.group!='expanded']),('west',f[f.lon<0]),('east',f[f.lon>0]),('all',f),('west_ADPE',f[(f.lon<0)&(f.recorded_ADPE==1)]),('all_ADPE',f[f.recorded_ADPE==1])]:
 for model,g in [('mean',d)]+list(d.groupby('model')):
  h=g.groupby(['block','tile'])[w.columns[len(ks):]].mean()
  for v in cols:
   y=h[v+'_delta']
   L.append(dict(area=name,model=model,metric=v,n=len(y),blocks=y.index.get_level_values(0).nunique(),moderate=h[v+'_ssp245'].mean(),high=h[v+'_ssp585'].mean(),delta=y.mean(),equal_block=y.groupby(level=0).mean().mean(),pos=sum(y>1e-9),tie=sum(abs(y)<=1e-9),neg=sum(y< -1e-9),low=y.min(),top=y.max()))
l=pd.DataFrame(L);l.to_csv(R/'summary.csv',index=False)
print(l.query('metric=="ADPE_extra_pp" and (model=="mean" or area in ["east","west","all"])').round(2).to_string(index=False))
print(l.query('area=="east" and model=="mean"').round(2).to_string(index=False))
print(z.query("lon>0").groupby('block')[['ADPE_extra_pp_delta','to100_pct_ssp585','ADPE_pct_ssp585']].mean())
