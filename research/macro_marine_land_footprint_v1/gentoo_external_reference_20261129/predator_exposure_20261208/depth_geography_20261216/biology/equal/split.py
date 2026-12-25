import pandas as pd,numpy as np
x=pd.read_csv('equal/common.csv.gz')
x['species']=x.dep.str[:3]
x.loc[x.status=='onlyH',['MD','ME','MR','MF']]=0.0
x.loc[x.status=='onlyM',['HD','HE','HR','HF']]=0.0
v='mass MD ME MR MF HD HE HR HF'.split()
g=x.groupby(['species','status','model','tile','block'])[v].mean().reset_index()
g['delta_full']=g.HD-g.HR-g.MD+g.MR
g['delta_equal']=g.HE-g.HF-g.ME+g.MF
u=g.groupby(['species','status'])[v+['delta_full','delta_equal']].mean()
u.to_csv('equal/partition.csv')
print(u.round(4).to_string())
for sp in ['SIA','SIC']:
 z=u.loc[sp]
 shared=z.loc['shared']
 a=pd.read_csv('equal/summary.csv').query("pct==25 and species==@sp and type=='main'").set_index('scenario')
 for tag,e,only in [('H','ssp585','onlyH'),('M','ssp245','onlyM')]:
  vals=(shared+z.loc[only])[[tag+s for s in 'DERF']]
  np.testing.assert_allclose(vals,a.loc[e,['fullD','equalD','fullR','equalR']].values.astype(float),atol=1e-9)
 print(sp,'standardized', (100*shared/shared.mass).round(2).to_dict())
 for key in ['model','block','tile']:
  b=g.query("status=='shared' and species==@sp").groupby(key)[['delta_full','delta_equal']].mean()
  print(key,(b>0).sum().tolist(),b.min().round(2).tolist())
 np.testing.assert_allclose(z.delta_equal.sum(),a.delta.iloc[0])
 np.testing.assert_allclose(z.delta_full.sum(),(a.fullD-a.fullR).diff().iloc[-1])
 print(sp,'High only', (100*z.loc['onlyH']/z.loc['onlyH','mass']).round(3).to_dict())
 for status in ['onlyH','shared']:
  by=g.query("status==@status and species==@sp").groupby('model')[['mass','HD','HE','HR','HF','MD','ME','MR','MF']].mean()
  print(status,'model votes',[(by[c]>by[d]).sum() for c,d in [('HD','HR'),('HE','HF'),('MD','HD'),('ME','HE')]])
  by.to_csv('equal/'+sp+'_'+status+'.csv')
flags=set(pd.read_csv('equal/scores.csv.gz',usecols=['dep','flag']).query('flag==1').dep)
out=[]
for sp,d in x.groupby('species'):
 for omission in ['all','clean',*sorted(d.dep.unique())]:
  subset=d if omission=='all' else d[~d.dep.isin(flags)] if omission=='clean' else d[d.dep!=omission]
  z=subset.groupby(['status','tile','model'])[v].mean().groupby('status').mean()
  assert subset.groupby('status').apply(lambda f:len(f[['tile','model']].drop_duplicates()),include_groups=False).eq(1170).all()
  high=z.loc['onlyH'];common=z.loc['shared']
  out.append([sp,omission,100*high.HD/high.mass,100*high.HR/high.mass,100*common.HD/common.mass,100*common.HR/common.mass,100*common.MD/common.mass,100*common.MR/common.mass])
o=pd.DataFrame(out,columns='species omission newD newR sharedD sharedR sharedDM sharedRM'.split())
o.to_csv('equal/conditional_checks.csv',index=False)
print(o.groupby('species').agg({'newD':['min','max'],'sharedD':['min','max']}))
