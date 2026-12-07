"""Retrieve actual full-resolution OLCI geolocation chunks for local scene windows."""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import h5py
import fsspec
from crozier_images import PARAMS
from crozier_olci import CACHE,STAC,get,token,read_asset,local_coordinates

def fetch(item):
    target=CACHE/(item['id']+'-local-geolocation.npz')
    if target.exists():
        return
    _,_,sl=local_coordinates(read_asset(item,'tie-geo-coordinates'))
    _,_,start=item['id'].partition('OL_2_WFR_')
    href=item['assets']['geo-coordinates']['href']+'?'+token()
    with fsspec.open(href,'rb',block_size=262144,cache_type='readahead') as f,h5py.File(f,'r') as h:
        lat=h['latitude'][sl];lon=h['longitude'][sl]
        if h['latitude'].attrs['scale_factor'][0]!=1e-6 or h['longitude'].attrs['scale_factor'][0]!=1e-6:
            raise ValueError('Unexpected geolocation scale')
    np.savez_compressed(target,lat=lat,lon=lon)

if __name__=='__main__':
    response=get(STAC,{**PARAMS,'collections':'sentinel-3-olci-wfr-l2-netcdf','limit':500}).json()
    assert not any(l['rel']=='next' for l in response['links'])
    with ProcessPoolExecutor(max_workers=8) as pool:
        list(pool.map(fetch,response['features']))
