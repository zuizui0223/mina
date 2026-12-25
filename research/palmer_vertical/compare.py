"""Observed swarm centres and model recovery mass have different denominators."""
from pathlib import Path
import numpy as np
import pandas as pd

p=Path('results')
p.mkdir(exist_ok=True)
d=pd.read_csv('krill.csv').drop_duplicates()
d=d[d.Date_M<20200301].copy()
d['z']=d.Depth_mean
d['target']=d.z.ge(40)&d.z.lt(50)
d['below']=(d.z>d.mld).where(d.mld.notna()).astype(float)
d['band']=10*(d.z//10).astype(int)
g=pd.read_csv('levels.csv')
daily=d.groupby('Date_M').agg(n=('z','size'),max_z=('z','max'),n40_50=('target','sum'),share40_50=('target','mean'))
daily['below40_50']=d[d.target].groupby('Date_M').below.mean()
daily.to_csv(p/'daily.csv')
print(daily.round(4))
assert len(d)==4007 and len(daily)==12 and daily.n40_50.min()>0
assert daily.n40_50.sum()==650 and (daily.max_z<50).sum()==9
profile=[]
for band in range(0,101,10):
    mask=d.band==band if band<100 else d.band>=100
    sub=d[mask]
    row=[band,len(sub),sub.Date_M.nunique(),mask.groupby(d.Date_M).mean().mean(),sub.below.mean()]
    for scenario,v in g.groupby('scenario'):
        row.append(v.loc[v.target.ge(band)&v.target.lt(band+10),'mass'].sum()/v.mass.sum())
    profile.append(row)
f=pd.DataFrame(profile,columns='band_start swarms dates day_equal_share below_raw ssp245 ssp585'.split())
f.to_csv(p/'profile.csv',index=False)
print(f.round(4).to_string(index=False))
np.testing.assert_allclose(f[['day_equal_share','ssp245','ssp585']].sum(),1)
np.testing.assert_allclose(f.loc[4,'ssp585'],.367117,atol=.000001)
