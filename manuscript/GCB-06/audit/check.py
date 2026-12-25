"""Verify the GCB-06 candidate from aggregate data, run from audit/."""
import pandas as pd
import numpy as np

daily=pd.read_csv('daily.csv')
assert daily.Date_M.nunique()==len(daily)==12 and daily.n40_50.min()>0
assert (daily.n40_50.sum(),daily.n.sum())==(650,4007)
np.testing.assert_allclose((daily.n40_50/daily.n).mean(),.1664575024)
a=pd.read_csv('direction.csv').set_index('model')
assert len(a)==13 and (a.deeper_only>a.shallower_only).all()
np.testing.assert_allclose(a.recovered,a.deeper_only+a.shallower_only+a.both,atol=1e-10)
b=a.sum()-a
print('38 tiles, deeper-only fraction after omitting each model', (b.deeper_only/b.recovered).agg(['min','max']))
d=pd.read_csv('depths.csv').query("scenario=='ssp585'").copy()
assert d.model.nunique()==12 and set(d.model)<=set(a.index)
def fractions(offset):
    return d.pivot_table(index='model',columns=((d.target-offset)//10)*10+offset,
                         values='mass',aggfunc='sum',fill_value=0).reindex(a.index,fill_value=0)
x=fractions(0)
pooled=x.sum()/x.sum().sum()
omit=x.sum()-x
omit=omit.div(omit.sum(axis=1),axis=0)
equal=x.div(x.sum(axis=1).replace(0,np.nan),axis=0).mean()
np.testing.assert_allclose([pooled[40],omit[40].min(),omit[40].max(),equal[40]],
                           [.36711662,.228194,.449120,.253075],atol=1e-6)
assert omit.idxmax(axis=1).eq(40).sum()==12
assert omit.loc['CIESM'].idxmax()==50 and equal.idxmax()==30
print('24 tiles, pooled share and omission range',pooled[40],omit[40].min(),omit[40].max())
print('Contribution of CIESM within the band',x.loc['CIESM',40]/x[40].sum())
print('Only active models, within-model normalisation',equal)
for shift in range(10):
    y=fractions(shift).sum()
    print('Most frequent interval, lower bound (m) and share',y.idxmax(),y.max()/y.sum())
