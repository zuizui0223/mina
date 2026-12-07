"""Supplementary 300-m independent classification using Sentinel-3 marine swath flags."""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import time
import h5py
import fsspec
import numpy as np
import pandas as pd
import rasterio
from scipy.spatial import cKDTree
from scipy.ndimage import label
from pyproj import Transformer
from landsat import HERE,CACHE,STAC,GEOD,get,mask_land
from crozier_images import CENT,PARAMS

FWD=Transformer.from_crs(4326,3031,always_xy=True)
X,Y=FWD.transform(*CENT)

@lru_cache()
def token():
    return get('https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel3euwest/sentinel-3',
               {'cachebust':time.time()}).json()['token']

@lru_cache()
def geo():
    tr=rasterio.Affine(300,0,X-20*300-150,0,-300,Y+20*300+150)
    rr,cc=np.indices((41,41))
    xx,yy=tr*(cc+.5,rr+.5)
    lon,lat=Transformer.from_crs(3031,4326,always_xy=True).transform(xx,yy)
    d=GEOD.inv(np.full_like(lon,CENT[0]),np.full_like(lat,CENT[1]),lon,lat)[2]
    ocean=(d<=5000)&~mask_land(3031,tr,d.shape,CENT,300)
    return xx,yy,d,ocean

def read_asset(item,key):
    f=CACHE/(item['id']+'-'+key+'.nc')
    if not f.exists():
        b=get(item['assets'][key]['href']+'?'+token()).content
        if b[:4]!=b'\x89HDF':
            raise ValueError('Invalid NetCDF4 input')
        f.write_bytes(b)
    return f

def scale(a):
    return float(np.asarray(a.attrs['scale_factor']).flatten()[0])

def local_coordinates(file):
    with h5py.File(file) as h:
        lat=h['latitude'][:]*scale(h['latitude'])
        lon=h['longitude'][:]*scale(h['longitude'])
        ac=int(h.attrs['ac_subsampling_factor'][0]); al=int(h.attrs['al_subsampling_factor'][0])
    if al!=1 or ac!=64:
        raise ValueError('Unrecognized tie-point layout')
    xx,yy=FWD.transform(lon[::10],lat[::10])
    coarse_i,coarse_j=np.unravel_index(np.argmin((xx-X)**2+(yy-Y)**2),xx.shape)
    lo_i=max(0,coarse_i*10-100);hi_i=min(lat.shape[0],coarse_i*10+101)
    lo_j=max(0,coarse_j-4);hi_j=min(lon.shape[1],coarse_j+5)
    x,y=FWD.transform(lon[lo_i:hi_i,lo_j:hi_j],lat[lo_i:hi_i,lo_j:hi_j])
    tie_cols=np.arange(lo_j,hi_j)*ac
    cols=np.arange(tie_cols.min(),tie_cols.max()+1)
    raw_x=np.array([np.interp(cols,tie_cols,r) for r in x])
    raw_y=np.array([np.interp(cols,tie_cols,r) for r in y])
    return raw_x,raw_y,np.s_[lo_i:hi_i,cols[0]:cols[-1]+1]

def process(item):
    flags=read_asset(item,'wqsf')
    ties=read_asset(item,'tie-geo-coordinates')
    x,y,sl=local_coordinates(ties)
    native_path=CACHE/(item['id']+'-local-geolocation.npz')
    if not native_path.exists():
        raise FileNotFoundError('Run crozier_olci_native.py first to retrieve full-resolution geolocation')
    with np.load(native_path) as data:
        x,y=FWD.transform(data['lon']*1e-6,data['lat']*1e-6)
    gx,gy,d,ocean=geo()
    kd=cKDTree(np.column_stack([x.ravel(),y.ravel()]))
    delta,ind=kd.query(np.column_stack([gx.ravel(),gy.ravel()]))
    with h5py.File(flags) as h:
        data=h['WQSF']
        flags=dict(zip(data.attrs['flag_meanings'].decode().split(),data.attrs['flag_masks']))
        arr=data[sl].ravel()[ind].reshape(d.shape)
    def bit(name):
        return (arr&flags[name])!=0
    bad=np.logical_or.reduce([bit(k) for k in ['INVALID','LAND','CLOUD','CLOUD_AMBIGUOUS','CLOUD_MARGIN',
                                       'INLAND_WATER','TIDAL','COSMETIC','SUSPECT','SATURATED','HIGHGLINT']])
    seen=ocean & (delta.reshape(d.shape)<=300) & ~bad
    ice=seen&bit('SNOW_ICE')
    water=seen&bit('WATER')&~bit('SNOW_ICE')
    clear=water|ice
    lab,_=label(water,structure=np.ones((3,3),int))
    large=np.bincount(lab.ravel())>=2;large[0]=False
    patch=large[lab]
    bound=d[patch].min() if patch.any() else np.nan
    pos=ocean&~ice
    lo=d[pos].min() if pos.any() else np.nan
    edge=patch&np.isin(lab,np.unique(lab[patch & (d>=4580)]))
    near=ocean & (d<=max(600,bound)) if np.isfinite(bound) else ocean
    frac=clear.sum()/ocean.sum()
    inner=(clear&near).sum()/near.sum() if near.any() else 0
    ok=frac>=.8 and inner>=.9
    props=item['properties']
    return dict(scene=item['id'],start_utc=props['start_datetime'],end_utc=props['end_datetime'],
                clear_fraction=frac,near_clear_fraction=inner,status=('observed' if np.isfinite(bound)
                else 'beyond 5 km') if ok else 'insufficient visibility',open_cells=patch.sum(),ice_cells=ice.sum(),
                sea_cells=ocean.sum(),lower_m=lo,upper_m=bound,edge_upper_m=d[edge].min() if edge.any() else np.nan)

if __name__=='__main__':
    response=get(STAC,{**PARAMS,'collections':'sentinel-3-olci-wfr-l2-netcdf','limit':500}).json()
    assert not any(l['rel']=='next' for l in response['links'])
    token();geo()
    with ThreadPoolExecutor(max_workers=12) as pool:
        rows=list(pool.map(process,response['features']))
    pd.DataFrame(rows).sort_values('start_utc').to_csv(HERE/'crozier_olci_passes.csv',index=False,float_format='%.4f')
