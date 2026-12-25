import pandas as pd,numpy as np
from scipy.stats import hypergeom
u=dict(np.load('effort/series.npz'))
a=pd.read_csv('trips/segments.csv').query('eligible')
x=pd.read_csv('effort/weights.csv.gz',float_precision='round_trip')
main=a.query('home==1 & gap<=60')
assert len(main)==33 and main.dep.nunique()==18
assert (main.groupby('dep').peaks.sum()<=pd.Series({k:len(u[k]) for k in sorted(main.dep.unique())})).all()
r=[]
def summarize(label,d):
 for sp,b in d.groupby('species'):
  z=x[x.dep.isin(b.dep)].merge(b[['dep','ten','peaks']].reset_index(names='trip'),on='dep')
  v=z[['dep','required','trip','ten','peaks']].drop_duplicates().copy()
  def score(row):
   seq=u[row.dep];K=np.count_nonzero(seq>=row.required)
   return [float(K>=10),float(row.ten>=row.required),hypergeom.sf(9,len(seq),K,row.peaks)]
  cols=['full','trip_depth','draw']
  v[cols]=[score(i) for i in v.itertuples()]
  z=z.merge(v[['trip','required',*cols]],on=['trip','required'],validate='m:1')
  z[cols]=z[cols].mul(z.weight,axis=0)
  q=z.groupby(['tile','block','model','status','dep','trip'])[['weight',*cols]].sum()
  assert (q.trip_depth<=q.full+1e-9).all()
  g=q.groupby(['tile','block','model','status','dep']).mean()
  p=g.groupby(['tile','block','model','status']).mean()
  if label=='main':
   p.to_csv('trips/base.csv')
   for unit in ['model','tile','block']:
    m=p.groupby([unit,'status']).mean()
    t=(100*m.trip_depth/m.weight).unstack()
    print(unit,len(t),(t.onlyH>t.shared).sum())
  for s,vv in p.groupby('status'):
   w=vv.mean()
   r.append([label,sp,s,b.dep.nunique(),len(b),len(vv),b.hours.median(),b.peaks.median(),w.weight,*list(100*w[cols]/w.weight)])
for km,gap in [(1,60),(.5,60),(2,60),(1,30),(1,120)]:
 summarize('main' if km==1 and gap==60 else str(km)+'km_'+str(gap),a[(a.home==km)&(a.gap<=gap)])
summarize('clean',main[main.flagged==0])
for y in main.year.unique():summarize('omit'+str(y),main[main.year!=y])
for dep in main.dep.unique():summarize(dep,main[main.dep!=dep])
o=pd.DataFrame(r,columns='subset species status deployments trips pairs hours peaks mass full trip draw'.split())
o.to_csv('trips/summary.csv',index=False)
print(o[~o.subset.str.startswith('SI')].round(2).to_string(index=False))
print(o[o.subset.str.startswith('SI')].groupby('status').trip.agg(['min','max']))
