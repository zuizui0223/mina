import pandas as pd,numpy as np,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
d=pd.read_csv('tile.csv.gz')
keys='radius scenario method scale cap mode'.split()
vals=['fixed','loss','split','absent']
assert len(d)==13*38*4*2*4*2*2
assert np.allclose(d.fixed-d.loss,d.split+d.absent,atol=1e-12,rtol=0)
m=d.groupby(['model']+keys)[vals].mean().reset_index()
def calc(x):
 x['recovery']=x.split+x.absent
 x['share']=x.split/x.recovery.where(x.recovery>1e-12)
 return x
p=pd.read_csv('prior.csv')
a=m.query("mode=='full' and cap==100").merge(p,validate='1:1')
err=np.max(abs(a[vals].values-a[['fixed_loss','cap100_loss','split_deep_only','absent_deep_only']].values))
print(len(a),err)
assert len(a)==208 and err<1e-12
calc(m).to_csv('models.csv',index=False)
x=pd.concat([calc(v.groupby(keys)[vals].mean().reset_index()).assign(omit=n) for n,v in [('none',m)]+[(n,m[m.model!=n]) for n in m.model.unique()]])
x.to_csv('ensemble.csv',index=False)
t=x.query("method=='annual_sd' and scale==1 and scenario=='ssp585'")
print(t.query("omit=='none'").round(4).to_string(index=False))
print(t.query("cap==100").groupby(['mode','radius']).share.agg(['min','max']))
print(x.query("scenario=='ssp585' and cap==100 and omit=='none'").pivot(index=['method','scale','mode'],columns='radius',values='share'))
print(x.query("scenario=='ssp245' and cap==100 and omit=='none' and scale==1 and method=='annual_sd'")[['radius','mode','share','recovery']])
print(d.groupby('radius')[['n','k']].median())
