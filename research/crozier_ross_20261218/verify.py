import pandas as pd
import numpy as np
x=pd.read_csv('scores.csv')
assert not x.duplicated(['area','tile','model','group','scenario']).any()
s=x[x.area=='Ross100']
g=s.pivot(index=['tile','block','model'],columns=['group','scenario'],values='gain')
d=g.xs('ssp585',axis=1,level=1)-g.xs('ssp245',axis=1,level=1)
assert d.shape==(48,9) and d.notna().all().all()
c=d.crozier_all95
v=c-d.Signy_dive95
assert (d>1e-9).all().all()
assert (v>1e-9).all()
out=pd.DataFrame({'Crozier':c,'Signy':d.Signy_dive95,'difference_pp':v})
out.to_csv('paired_delta.csv')
model=out.groupby('model').mean()
out.groupby('block').mean().to_csv('blocks.csv')
loo=(model.sum()-model)/2
loo.index.name='omitted_model'
loo.to_csv('omissions.csv')
print(loo)
print(out.groupby('block').mean())
print('tiles per block',out.reset_index().groupby('block').tile.nunique())
np.testing.assert_allclose([c.mean(),v.mean(),d.Signy_time95.mean()],[10.582288,3.87827,8.9700595],atol=.0001)
assert not (x.area=='Cape100').any()
assert (pd.read_csv('coverage.csv').query('area=="Cape100"').frame==1).all()
print('PASS')
