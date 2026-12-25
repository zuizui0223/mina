import pandas as pd,numpy as np
x=pd.read_csv('equal/scores.csv.gz')
x['species']=x.dep.str[:3]
keys=['species','tile','block','model','scenario']
base=pd.read_csv('joint/extra.csv').query("subset=='room'").set_index(keys).sort_index()
un=x.query('pct==25').groupby(keys)[['fullD','fullR']].mean().sort_index()
assert un.index.equals(base.index)
err=np.max(abs(un.values-base[['plus_depth','plus_range']].values))
print('B4 replay max error',err);assert err<1e-8
assert not x.duplicated(keys+['pct','dep']).any()
assert x.groupby(['tile','model','pct','dep']).k.nunique().max()==1
x['available']=x.k.gt(0)
measures=['fullD','fullR','equalD','equalR','oneD','oneR','available','nd','nr','k']
summary=[];omit=[]
def calc(z,sp,pct,typ):
 g=z.groupby(['model','tile','block','scenario'])[measures].mean()
 a=g.groupby('scenario').mean()
 v=g.equalD-g.equalR
 t=v.unstack()
 t['delta']=t.ssp585-t.ssp245
 m=t.groupby('model').mean();y=t.groupby('tile').mean();u=t.groupby('block').mean()
 if typ=='main' and pct==25:
  m.to_csv('equal/'+sp+'_models.csv');y.to_csv('equal/'+sp+'_tiles.csv')
  g.to_csv('equal/'+sp+'_pairs.csv')
  for dep in sorted(z.dep.unique()):
   r=z[z.dep!=dep].groupby(['model','tile','scenario'])[['equalD','equalR']].mean().groupby('scenario').mean()
   omit.append([sp,dep,(r.equalD-r.equalR).diff().iloc[-1]])
 for scenario,r in a.iterrows():
  summary.append([sp,pct,typ,scenario,z.dep.nunique(),len(t),*r.tolist(),r.equalD-r.equalR,t.delta.mean(),(m.delta>0).sum(),(y.delta>0).sum(),u.delta.mean(),(u.delta>0).sum(),((m.delta.sum()-m.delta)/(len(m)-1)).min(),((m.delta.sum()-m.delta)/(len(m)-1)).max()])
for (sp,pct),z in x.groupby(['species','pct']):
 calc(z,sp,pct,'main')
 if pct==25:
  calc(z[z.available],sp,pct,'both')
  calc(z[z.flag==0],sp,pct,'clean')
a=pd.DataFrame(summary,columns=['species','pct','type','scenario','N','pairs',*measures,'gap','delta','mpos','tpos','block_delta','bpos','loo_min','loo_max'])
a.to_csv('equal/summary.csv',index=False)
o=pd.DataFrame(omit,columns=['species','excluded','delta']);o.to_csv('equal/omissions.csv',index=False)
print(o.groupby('species').delta.agg(['min','max']))
print(a.query('pct==25').round(3).to_string(index=False))
print(a.query("type=='main' and scenario=='ssp585'")[['species','pct','delta','mpos','tpos']])
