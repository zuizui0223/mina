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

# Exercise CF metadata and calendar checks without retrieving any ocean observations.
import xarray as xr
import os,tempfile
from run_b import load
cwd=os.getcwd()
with tempfile.TemporaryDirectory() as tmp:
    try:
        os.chdir(tmp)
        ds=xr.Dataset({'mlotst':(('time','latitude','longitude'),np.ones((152,5,5)))},
            coords={'time':pd.date_range('2011-11-01','2012-03-31'),
                    'longitude':np.arange(5)/12-46,'latitude':np.arange(5)/12-61})
        ds.mlotst.attrs.update(units='m',standard_name='ocean_mixed_layer_thickness_defined_by_sigma_theta')
        ds.to_netcdf('signy2011.nc')
        assert load(2011,[])[3].shape==(152,5,5)
        ds.isel(time=slice(1,None)).to_netcdf('signy2011.nc')
        try:
            load(2011,[])
        except AssertionError:
            pass
        else:
            raise AssertionError('missing date accepted')
    finally:
        os.chdir(cwd)
print('Synthetic leap-day NetCDF and missing date checks passed')
