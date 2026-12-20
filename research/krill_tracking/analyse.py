import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.io import netcdf_file
from pyproj import Geod
from scipy.stats import spearmanr

OUT=Path('results')
OUT.mkdir(exist_ok=True)
def fit(df,x):
    cols=[x,'lat','lon','hour','depth']
    blocks=[]
    keys=[]
    for day,g in df.dropna(subset=cols).groupby('date'):
        if len(g)<3: continue
        a=g[cols].to_numpy(float)
        a=a-a.mean(axis=0)
        blocks.append(a.T@a/len(a))
        keys.append(day)
    def slope(m):
        A=m[:4,:4]; b=m[:4,4]
        if np.linalg.matrix_rank(A)<4:return np.nan
        return float(np.linalg.solve(A,b)[0]*10)
    if len(blocks)<6:return {'status':'insufficient_dates','dates':len(blocks)}
    b=np.stack(blocks)
    estimate=slope(b.mean(axis=0))
    rng=np.random.default_rng(20261220)
    v=np.array([slope(b[ix].mean(axis=0)) for ix in rng.integers(len(b),size=(9999,len(b)))])
    v=v[np.isfinite(v)]
    loo=[slope(np.delete(b,i,axis=0).mean(axis=0)) for i in range(len(b))]
    out={'slope_m_per_10m':estimate,'n_dates':len(b),'valid_bootstrap':len(v),
         'ci95':np.quantile(v,[.025,.975]).tolist() if len(v) else None,
         'leave_one_date':dict(zip(map(str,keys),loo)),
         'n_profiles':int(df[df.date.isin(keys)].dropna(subset=cols).shape[0])}
    p=df.groupby('date')[[x,'depth']].median().dropna()
    out['daily_median_spearman']=float(spearmanr(p[x],p.depth).statistic) if len(p)>2 else None
    return out

def run():
    geo=Geod(ellps='WGS84')
    with netcdf_file('acrobat.nc',mmap=False) as f:
        a={k:np.asarray(v.data,dtype=float).copy() for k,v in f.variables.items() if k in ('mtime','Latitude','Longitude','Temperature','Salinity')}
    tm=(a['mtime']-719529)*86400
    lat,lon=a['Latitude'],a['Longitude']
    T,S=a['Temperature'],a['Salinity']
    d=pd.read_csv('krill.csv').drop_duplicates()
    d=d[d.Date_M<20200301].copy()
    assert len(d)==4007 and d.Date_M.nunique()==12
    dates=pd.to_datetime(d.Date_M.astype(str),format='%Y%m%d',utc=True).astype('int64')//10**9//86400
    days=np.floor(tm/86400)
    pool=np.isin(days,dates)&(lat>=-64.9104786)&(lat<=-64.79720121)&(lon>=-64.27354803)&(lon<=-63.77062609)
    grid=np.arange(10,50)
    def make_grid(shift):
        p=np.arange(T.shape[1])+shift
        X=np.sin(np.radians(lat))**2
        z=((((-1.82e-15*p+2.279e-10)*p-2.2512e-5)*p+9.72659)*p)[None,:]/(9.780318*(1+(5.2788e-3+2.36e-5*X)*X)[:,None]+1.092e-6*p)
        tt=np.full((len(tm),len(grid)),np.nan);ss=tt.copy()
        for i in np.flatnonzero(pool):
            ok=np.isfinite(z[i]) & (T[i]>=-2.5)&(T[i]<=10)&(S[i]>25)&(S[i]<38)
            if ok.sum()<2:continue
            # Never interpolate across missing interior bins.
            for j,dep in enumerate(grid):
                k=np.searchsorted(z[i],dep)
                if k<=0 or k>=z.shape[1] or not (ok[k-1] and ok[k]):continue
                tt[i,j]=np.interp(dep,z[i,k-1:k+1],T[i,k-1:k+1])
                ss[i,j]=np.interp(dep,z[i,k-1:k+1],S[i,k-1:k+1])
        valid=np.isfinite(tt).all(axis=1)&np.isfinite(ss).all(axis=1)
        if not valid.any():raise ValueError('No complete profiles')
        ref=np.median([np.median(np.column_stack([tt[valid&(days==day),20],ss[valid&(days==day),20]]),axis=0) for day in np.unique(days[valid])],axis=0)
        scale=np.array([np.std(tt[valid]),np.std(ss[valid])])
        assert (scale>0).all()
        dist=((tt-ref[0])/scale[0])**2+((ss-ref[1])/scale[1])**2
        analogue=np.full(len(tm),np.nan)
        for i in np.flatnonzero(valid):
            analogue[i]=grid[np.isclose(dist[i],dist[i].min(),rtol=0,atol=1e-12)].mean()
        return analogue,ref.tolist(),scale.tolist(),int(valid.sum())
    def match(bound):
        rows=[]
        for r in d.itertuples():
            t=pd.Timestamp(r.iso8601,tz='UTC').timestamp()
            dt=abs(tm-t)
            j=np.flatnonzero((dt<=bound*.6)&(days==t//86400)&np.isfinite(lat+lon))
            if not len(j):continue
            ds=geo.inv(lon[j],lat[j],np.full(len(j),r.Lon_M),np.full(len(j),r.Lat_M))[2]
            pos=np.where(ds<=bound)[0]
            if not len(pos):continue
            i=j[pos[np.argmin(np.hypot(ds[pos],dt[j[pos]]/.6))]]
            rows.append((r.Date_M,i,r.Depth_mean,r.mld))
        return pd.DataFrame(rows,columns=['date','profile','depth','mld'])
    matches={b:match(b) for b in (500,250)}
    grids={s:make_grid(s) for s in (0,-1,1)}
    results={}
    for label,shift,bound,restrict in [('primary',0,500,True),('shift_minus1',-1,500,True),('shift_plus1',1,500,True),('250m',0,250,True),('all_depths',0,500,False)]:
        an,ref,scale,nvalid=grids[shift]
        m=matches[bound].copy()
        if restrict:m=m[m.depth.ge(10)&m.depth.lt(50)]
        m=m[np.isfinite(an[m.profile.to_numpy(int)])]
        m=m.assign(analogue=an[m.profile])
        n=len(m)
        p=m.groupby(['date','profile']).median(numeric_only=True).reset_index()
        i=p.profile.to_numpy(int)
        p['lat']=lat[i];p['lon']=lon[i];p['hour']=(tm[i]%86400)/3600
        p['mld']=p.mld.where(p.mld.gt(0))
        p.to_csv(OUT/(label+'_profiles.csv'),index=False)
        res={'matched_centres':n,'matched_profiles':len(p),'dates':int(p.date.nunique()),
             'available_complete_profiles':nvalid,'reference_TS':ref,'scale_TS':scale,
             'analogue_range':[float(p.analogue.min()),float(p.analogue.max())],
             'analogue':fit(p,'analogue'),'mixed_layer':fit(p,'mld')}
        results[label]=res
    # JSON null for rank-deficiency, no invalid numerical tokens.
    def clean(x):
        if isinstance(x,dict):return {k:clean(v) for k,v in x.items()}
        if isinstance(x,list):return [clean(v) for v in x]
        if isinstance(x,float) and not np.isfinite(x):return None
        return x
    out=json.dumps(clean(results),indent=2,allow_nan=False)
    (OUT/'summary.json').write_text(out)
    print(out)
if __name__=='__main__':run()
