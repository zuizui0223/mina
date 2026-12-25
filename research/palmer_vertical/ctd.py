"""Paired vertical signs for detected swarms. Approximate pressure axis."""
from scipy.io import netcdf_file
from pyproj import Geod
import numpy as np
import pandas as pd

with netcdf_file('acrobat.nc',mmap=False) as f:
    a={k:v.data.copy() for k,v in f.variables.items()}
tm=(a['mtime']-719529)*86400
lat,lon=a['Latitude'],a['Longitude']
T,S=a['Temperature'],a['Salinity']
geo=Geod(ellps='WGS84')
d=pd.read_csv('krill.csv').drop_duplicates()
d=d[(d.Date_M<20200301)&(d.Depth_mean>=40)&(d.Depth_mean<50)]
print('40 to <50 m',len(d), d.mld.count(),(d.Depth_mean>d.mld).sum())
print(d.groupby('Date_M').apply(lambda g:(g.Depth_mean.dropna()[g.mld.notna()]>g.mld.dropna()).mean(),include_groups=False).mean())
rows=[]
for r in d.itertuples():
    sec=pd.Timestamp(r.iso8601,tz='UTC').timestamp()
    dt=abs(tm-sec)
    j=np.flatnonzero((dt<=300)&(np.floor(tm/86400)==sec//86400)&np.isfinite(lat+lon))
    ds=geo.inv(lon[j],lat[j],np.full(len(j),r.Lon_M),np.full(len(j),r.Lat_M))[2]
    for bound in [500,250]:
        pos=np.where((ds<=bound)&(dt[j]<=bound*.6))[0]
        if not len(pos):continue
        h=pos[np.argmin(np.hypot(ds[pos],dt[j[pos]]/.6))]
        i=j[h]
        # UNESCO pressure-depth relationship with a nominal dbar grid.
        x=np.sin(np.radians(lat[i]))**2
        for shift in [-1,0,1]:
            p=np.arange(T.shape[1])+shift
            z=((((-1.82e-15*p+2.279e-10)*p-2.2512e-5)*p+9.72659)*p)/(9.780318*(1+(5.2788e-3+2.36e-5*x)*x)+1.092e-6*p)
            k,l=[np.argmin(abs(z-v)) for v in (30,r.Depth_mean)]
            t,s=T[i,[k,l]],S[i,[k,l]]
            if not ((t>=-2.5)&(t<=10)&(s>25)&(s<38)).all():continue
            rows.append([bound,shift,r.Date_M,i,t[1]-t[0],s[1]-s[0],ds[h],dt[i],k,l])
v=pd.DataFrame(rows,columns='bound shift date profile dT dS metres seconds idx30 idxz'.split())
v['both']=(v.dT<0)&(v.dS>0)
v['strong']=(v.dT<-.05)&(v.dS>.01)
v['cool']=v.dT<0
v['salt']=v.dS>0
days=v.groupby(['bound','shift','date','profile']).mean().groupby(['bound','shift','date']).mean()
days.to_csv('results/paired_days.csv')
print(days.loc[500,0].round(3).to_string())
for k,g in v.groupby(['bound','shift']):
    print(k,len(g),g.profile.nunique(),g.date.nunique(),g.both.mean(),days.loc[k].mean().round(4).to_dict())
# Background contrast holds day and nominal level fixed. No assumption of absence.
base=v.query('bound==500 and shift==0')
print('paired',len(base),base.both.sum())
background=[]
for (date,k,l),part in base.groupby(['date','idx30','idxz']):
    day=pd.Timestamp(str(date),tz='UTC').timestamp()//86400
    ok=(np.floor(tm/86400)==day)&(lat>=-64.9104786)&(lat<=-64.79720121)&(lon>=-64.27354803)&(lon<=-63.77062609)
    for j in (k,l):
        ok &= (T[:,j]>=-2.5)&(T[:,j]<=10)&(S[:,j]>25)&(S[:,j]<38)
    both=(T[:,l]<T[:,k])&(S[:,l]>S[:,k])
    background.append(part.assign(background=both[ok].mean(),available=int(ok.sum())))
bg=pd.concat(background)
assert bg.available.min()>0
res=bg.groupby(['date','profile'])[['both','background']].mean().groupby('date').mean()
res['delta']=res.both-res.background
print(res.round(3),res.mean(),(res.delta>0).sum())
res.to_csv('results/background.csv')
assert len(base)==569 and base.profile.nunique()==239 and base.both.sum()==487
np.testing.assert_allclose(res.mean()[:2],[.902483,.901375],atol=.000001)
print('leave one day out', ((res.sum()-res)/11).agg(['min','max']))
