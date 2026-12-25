import pandas as pd,numpy as np
x=pd.read_csv('trips/radii.csv.gz')
cols=['mass','full','fixed','restricted']
for label,b in [('all',x),('supported',x[x.supported])]:
 p=b.groupby(['tile','block','model','status','dep'])[cols].mean().groupby(['tile','block','model','status']).mean()
 if label=='all':
  g=pd.read_csv('trips/base.csv').set_index(['tile','block','model','status'])
  np.testing.assert_allclose(p[cols[:3]],g[['weight','full','trip_depth']],atol=1e-8)
 else:
  assert (b.restricted<=b.fixed+1e-9).all()
  print(b.trip.nunique(),b.dep.nunique(),len(b)/len(x),len(p))
  print(b.groupby('tile').trip.nunique().describe())
  for k in ['model','tile','block']:
   t=p.groupby([k,'status']).mean()
   d=(t.restricted/t.mass).unstack()
   print(k,len(d),(d.onlyH>d.shared).sum())
  z=p.groupby('status').mean()
  print(z.div(z.mass,axis=0)*100)
  z.to_csv('trips/restricted_summary.csv')
