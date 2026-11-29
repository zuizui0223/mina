"""Download versioned ocean-colour data and create fixed-frame coastal tile-month aggregates."""
import os,sys,hashlib,zipfile,io,json,csv,math,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import requests
from netCDF4 import Dataset,num2date
from scipy.spatial import cKDTree
from pyproj import Geod
from urllib.parse import quote
FRAME=Path(sys.argv[1]); OUT=Path(sys.argv[2]); OUT.mkdir(parents=True,exist_ok=True)
RAW=OUT/'native_subsample';RAW.mkdir(exist_ok=True)
Y=list(range(2004,2011))+list(range(2013,2019))
PIN='13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060'
assert hashlib.sha256(FRAME.read_bytes()).hexdigest()==PIN
with zipfile.ZipFile(FRAME) as z:
    assert z.testzip() is None
    f=pd.read_csv(z.open('opportunity_tiles.csv')).query('band_km==5').sort_values('tile')
assert len(f)==1722 and f.block.nunique()==60
SOURCES=['https://oceanwatch.pifsc.noaa.gov/erddap/griddap/esa-cci-chla-monthly-v6-0.nc','https://comet.nefsc.noaa.gov/erddap/griddap/occci_V6_monthly_4km.nc']
def parse(b,y):
    with Dataset('memory',memory=b) as d:
        v=d.variables
        lon=np.asarray(v['longitude'][:],float);lat=np.asarray(v['latitude'][:],float)
        t=v['time']; ts=num2date(t[:],t.units,calendar=getattr(t,'calendar','standard'))
        assert [(x.year,x.month) for x in ts]==[(y,12),(y+1,1),(y+1,2)],str(ts)
        ch=v['chlor_a']
        unit=str(ch.units).lower()
        assert ('mg' in unit or 'milligram' in unit) and ('m-3' in unit or 'm^-3' in unit or 'm**-3' in unit),unit
        a=np.ma.filled(ch[:],np.nan).astype(np.float32)
        assert ch.dimensions==('time','latitude','longitude'),ch.dimensions
        assert a.shape==(3,len(lat),len(lon))
        assert np.allclose(np.diff(lat),-.125,atol=1e-4) and np.allclose(np.diff(lon),.125,atol=1e-4)
        assert lat.max()>=-58.1 and lat.min()<=-79.9 and lon.min()<-179.8 and lon.max()>179.8
        assert (a[np.isfinite(a)]>=0).all()
        attrs={k:str(getattr(d,k))[:1000] for k in ('title','id','institution','source','history','license') if hasattr(d,k)}
        # Provider dataset IDs explicitly specify v6.0; retain actual metadata.
        return lon,lat,a,attrs,unit
def get(y):
    sl=f'[(%04d-12-15T12:00:00Z):1:(%04d-02-15T12:00:00Z)][(-58.020833):3:(-79.979167)][(-179.979167):3:(179.979167)]'%(y,y+1)
    errors=[]
    for url in SOURCES:
        try:
            full=url+'?chlor_a'+sl
            res=requests.get(full,timeout=(25,150),headers={'User-Agent':'Antarctic-coastal-research/1.0'})
            res.raise_for_status()
            b=res.content;lon,lat,a,attrs,units=parse(b,y)
            path=RAW/f'{y}.nc';path.write_bytes(b)
            r={'year':y,'url':res.url,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'metadata':attrs,'units':units,'finite_positive':int(np.sum(np.isfinite(a)&(a>0))),'shape':list(a.shape),'errors':errors}
            print('SOURCE',y,len(b),r['finite_positive'],flush=True)
            return y,lon,lat,a,r
        except Exception as e:
            errors.append({'url':url,'error':str(e)[:600]})
    print('SOURCE_FAIL',y,errors,flush=True)
    return y,None,None,None,{'year':y,'errors':errors}
# First verify a single season; no large acquisition if both routes fail.
one=get(Y[0]); receipts=[one[4]]
if one[1] is None:
    (OUT/'source_receipts.json').write_text(json.dumps(receipts,indent=2))
    sys.exit('source pilot unavailable')
with ThreadPoolExecutor(max_workers=4) as ex: other=list(ex.map(get,Y[1:]))
allr=[one]+other;receipts=[x[4] for x in allr]
(OUT/'source_receipts.json').write_text(json.dumps(receipts,indent=2))
assert all(x[1] is not None for x in allr),'missing seasons; do not change calendar'
lon,lat=one[1:3]
assert all(np.array_equal(lon,r[1]) and np.array_equal(lat,r[2]) for r in allr)
a=np.concatenate([r[3] for r in allr],axis=0)
assert a.shape[0]==39
def xyz(lo,la):
    x,y=np.deg2rad(lo),np.deg2rad(la)
    return np.stack([np.cos(y)*np.cos(x),np.cos(y)*np.sin(x),np.sin(y)],axis=-1)
rows=[];membership=[];geod=Geod(ellps='WGS84')
for stride in (1,2):
    xx,yy=np.meshgrid(lon[::stride],lat[::stride])
    x=xx.ravel();y=yy.ravel()
    v=a[:,::stride,::stride].reshape(39,-1)
    good=np.isfinite(v)&(v>0)
    masks={'ever':good.any(axis=0),'consistent80':good.sum(axis=0)>=math.ceil(.8*39)}
    wt=np.cos(np.deg2rad(y))
    # Conservative spherical 102-km candidates then exact WGS84 <=100 km.
    neigh=cKDTree(xyz(x,y)).query_ball_point(xyz(f.lon.to_numpy(),f.lat.to_numpy()),2*np.sin(102/6371/2))
    for r,ids in zip(f.itertuples(),neigh):
        idx=np.array(ids,dtype=int)
        _,_,dist=geod.inv(np.full(len(idx),r.lon),np.full(len(idx),r.lat),x[idx],y[idx])
        idx=idx[dist<=100000]
        for name,mask in masks.items():
            j=idx[mask[idx]];w=wt[j];den=w.sum()
            membership.append({'tile':r.tile,'block':r.block,'stride':3*stride,'mask':name,'all_cells':len(idx),'mask_cells':len(j),'mask_weight':den})
            for k in range(39):
                sel=good[k,j];ww=w[sel];n=int(sel.sum());cov=ww.sum()/den if den>0 else np.nan
                chl=float(ww@v[k,j[sel]]/ww.sum()) if n else np.nan
                rows.append({'tile':r.tile,'block':r.block,'winter_year':Y[k//3],'month':[12,1,2][k%3],'stride':3*stride,'mask':name,'all_cells':len(idx),'mask_cells':len(j),'valid_cells':n,'coverage':cov,'chlor_a':chl})
pd.DataFrame(rows).to_csv(OUT/'tile_month.csv',index=False)
pd.DataFrame(membership).to_csv(OUT/'support.csv',index=False)
(OUT/'qa.json').write_text(json.dumps({'frame_sha256':PIN,'tiles':len(f),'winters':Y,'shape':list(a.shape),'lat_range':[float(lat.min()),float(lat.max())],'lon_range':[float(lon.min()),float(lon.max())],'rows':len(rows),'note':'Stride sample not native area average; ever/consistent mask is observation-defined, not independent ocean mask.'},indent=2))
