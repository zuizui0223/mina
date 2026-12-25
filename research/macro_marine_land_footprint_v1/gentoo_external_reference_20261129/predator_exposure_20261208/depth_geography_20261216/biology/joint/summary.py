import pandas as pd,numpy as np
x=pd.read_csv('joint/results.csv')
s=pd.read_csv('joint/support.csv')
v=['loss','depth','range','either','need_both','residual','fixed100','shuffled']
x['depth_only']=x.depth-x.either;x['range_only']=x.range-x.either
v+=['depth_only','range_only']
assert x.groupby(['subset','species','tile']).size().eq(26).all()
a=x.groupby(['subset','species','scenario'])[v].mean()
a.to_csv('joint/means.csv')
print(a.loc['main'].round(3).to_string())
out=[]
for (k,sp),z in x.groupby(['subset','species']):
 sub=s.query('subset==@k and species==@sp')
 d=z.pivot(index=['tile','block','model'],columns='scenario',values='depth')
 diff=d.ssp585-d.ssp245
 bym=diff.groupby('model').mean();byt=diff.groupby('tile').mean();byb=diff.groupby('block').mean()
 loo=(bym.sum()-bym)/12
 out.append([k,sp,sub.dep.nunique(),z.tile.nunique(),z.n.min(),z.n.median(),z.n.max(),diff.mean(),(bym>0).sum(),(byt>0).sum(),byb.mean(),loo.min(),loo.max()])
r=pd.DataFrame(out,columns='subset species deployments tiles min_n median_n max_n delta positive_models positive_tiles equal_block loo_min loo_max'.split())
r.to_csv('joint/checks.csv',index=False)
print(r.round(3).to_string(index=False))
x.query("subset=='main'").groupby(['species','tile','block','scenario'])[v].mean().to_csv('joint/by_tile.csv')
