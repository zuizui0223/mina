import numpy as np
import pandas as pd
from model import changes,design,estimate,slope
from run_b import connect

def fixture():
    axis=np.arange(5)/12
    cube=np.ones((4,5,5))*20
    cube[1,2,2]=np.nan
    cube[3,2,2]=30
    days=np.repeat(np.arange(4),5)
    return connect(('a',2011,days*86400000000000,np.full((20,2),2/12),
                    days*2,np.ones(20)),(axis,axis,0,cube))
a=fixture()
p=changes(a)
assert len(p)==1 and p.day.iloc[0]==3 and p.mld.iloc[0]==10 and p.depth.iloc[0]==2
assert changes(a.iloc[:-1]).empty
assert changes(a[a.day!=1]).day.tolist()==[3]
assert changes(a.assign(mld=0)).empty
assert estimate(p)['status']=='insufficient coverage'
rng=np.random.default_rng(111)
n=360
i=np.arange(n)
p=pd.DataFrame(dict(dep=i%60,season=i%4,cell=i%20,day=7*i,
    mld=rng.normal(size=n)*10,radius=rng.normal(size=n),
    sin=rng.normal(size=n),cos=rng.normal(size=n)))
p['depth']=3*p.mld/10-2*p.radius+p.sin+p.cos+p.season
p=p.iloc[1:]
x,y,w=design(p)
assert np.allclose(pd.Series(w,index=p.dep).groupby(level=0).sum(),1)
assert slope(*design(p.assign(radius=0))) is None
assert estimate(p.assign(radius=0))['status']=='rank deficient'
assert estimate(p.assign(day=i[1:]%40))['status']=='insufficient coverage'
result=estimate(p)
assert result['valid']==9999 and np.allclose([result['m_per_10m'],*result['interval'],*result['omit'].values()],3)
print('Synthetic only: matching, masks, calendar, weights, rank, bootstrap and omissions passed')
