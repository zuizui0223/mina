import pandas as pd,numpy as np
a=pd.read_csv('joint/extra.csv')
b=pd.read_csv('joint/results.csv').query("subset=='main'")
c=a.query("subset=='replicate'")
for col in ['loss','depth','range','either','need_both','residual','fixed100','shuffled']:
 np.testing.assert_allclose(b[col],c[col])
s=pd.read_csv('joint/extra_support.csv')
out=[]
for (k,sp,e),z in a.groupby(['subset','species','scenario']):
 zz=s.query('subset==@k and species==@sp')
 assert len(z)==13*z.tile.nunique()
 out.append([k,sp,e,z.tile.nunique(),zz.dep.nunique(),z.n.min(),z.n.max(),*z[['depth','range','plus_depth','plus_range','extra_native']].mean()])
d=pd.DataFrame(out,columns='subset species scenario tiles N low high depth radius d25 r25 native'.split())
d.to_csv('joint/extra_summary.csv',index=False)
print(d.query("species=='SIA'").round(3).to_string(index=False))
print(a.query("species=='SIA' and subset=='room'").groupby(['model','scenario'])[['plus_depth','plus_range']].mean().groupby('scenario').apply(lambda z:(z.plus_depth>z.plus_range).sum()))
room=a.query("subset=='room' and species=='SIA'").copy()
room['gap']=room.plus_depth-room.plus_range
for unit in ['model','tile','block']:
 z=room.groupby([unit,'scenario']).gap.mean().unstack()
 z['change']=z.ssp585-z.ssp245
 z['omission']=(z.change.sum()-z.change)/(len(z)-1)
 z.to_csv('joint/change_'+unit+'.csv')
 print(unit,len(z),(z.change>0).sum(),z.change.mean(),z.omission.min(),z.omission.max())
