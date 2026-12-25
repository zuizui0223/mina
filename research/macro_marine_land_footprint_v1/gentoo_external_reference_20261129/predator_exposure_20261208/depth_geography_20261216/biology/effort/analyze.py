import numpy as np,pandas as pd
from scipy.stats import hypergeom
from math import comb
from pathlib import Path
p=pd.read_csv('reach/peaks.csv').set_index('dep')
z=np.load('effort/series.npz')
x=pd.read_csv('effort/weights.csv.gz',float_precision='round_trip')
assert set(z.files)==set(x.dep.unique()) and len(z.files)==49
key=['dep','required']
t=x[key].drop_duplicates().copy()
def tail(n,k,m,a):
 return sum(comb(k,i)*comb(n-k,m-i) for i in range(a,min(k,m)+1))/comb(n,m)
out=[]
for dep,d in t.groupby('dep'):
 u=z[dep];n=len(u);depth=d.required.values
 k=n-np.searchsorted(np.sort(u),depth,side='left')
 v=d.copy();v['full']=k>=10
 for m,h in [(381,10),(300,10),(200,10),(381,5),(381,20)]:
  prob=hypergeom.sf(h-1,n,k,m)
  assert np.isfinite(prob).all()
  if m==381 and h==10:
   j=np.argmin(abs(prob-.5))
   np.testing.assert_allclose(prob[j],tail(n,int(k[j]),m,h),atol=1e-10)
  v[f's{m}_{h}']=prob
 for name,w in [('first',u[:381]),('last',u[-381:])]:
  v[name]=depth<=np.sort(w)[-10]
 out.append(v)
table=pd.concat(out);table.to_csv('effort/probs.csv',index=False)
x=x.merge(table,on=key,validate='m:1')
vals=list(table.columns[2:])
x[vals]=x[vals].mul(x.weight,axis=0)
x['species']=x.dep.str[:3]
keys=['species','tile','model','block','status','dep']
a=x.groupby(keys)[['weight',*vals]].sum().reset_index()
r=pd.read_csv('reach/gains.csv.gz').query("dep!='SIA031'")
test=a.merge(r,on=keys[1:],validate='1:1')
assert len(test)==len(r)==len(a)
np.testing.assert_allclose(test[['weight','full']],test[['mass','d10_300']],atol=1e-9)
assert (a.s381_10<=a.full+1e-9).all()
summary=[]
for sp,b in a.groupby('species'):
 for label in ['all','clean',*sorted(b.dep.unique())]:
  s=b if label=='all' else b[b.dep.isin(p[p.flagged==0].index)] if label=='clean' else b[b.dep!=label]
  g=s.groupby(['status','model','tile','block'])[['weight',*vals]].mean()
  assert len(g)==2340
  d=g.groupby('status').mean()
  for st,row in d.iterrows():
   summary.append([sp,label,st,s.dep.nunique(),row.weight,*list(100*row[vals]/row.weight)])
  if label=='all':
   for unit in ['model','tile','block']:
    m=g.groupby(['status',unit]).mean()
    w=100*m[vals].div(m.weight,axis=0)
    w.to_csv('effort/'+sp+'_'+unit+'.csv')
    print(sp,unit,(w.loc['onlyH']>w.loc['shared']).sum().to_dict())
a=pd.DataFrame(summary,columns=['species','subset','status','n','mass',*vals])
a.to_csv('effort/summary.csv',index=False)
print(a.query("subset in ['all','clean']").round(3).to_string(index=False))
print(a.query("subset not in ['all','clean']").groupby(['species','status']).s381_10.agg(['min','max']))
