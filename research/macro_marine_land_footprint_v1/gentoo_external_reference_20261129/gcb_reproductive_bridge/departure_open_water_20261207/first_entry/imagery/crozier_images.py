"""High-resolution optical open-water measurements for Crozier, December 2018 to January 2019."""
import time
import os
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.windows import Window
from scipy.ndimage import label
from landsat import CACHE, HERE, GEOD, STAC, get, mask_land, measure_scene, token, sha

CENT=(169.2,-77.45)
SEASON=int(os.environ.get('CROZIER_SEASON','2018'))
SUFFIX='' if SEASON==2018 else '_'+str(SEASON)
PARAMS={'bbox':'169.19,-77.453,169.21,-77.447',
        'datetime':f'{SEASON}-12-19T00:00:00Z/{SEASON+1}-01-15T23:59:59Z','limit':200}
@lru_cache(maxsize=1)
def s2token():
    return get('https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel2l2a01/sentinel2-l2',
               {'cachebust':str(time.time())}).json()['token']

def s2(item):
    props=item['properties']
    crs=props['proj:epsg']
    ident=item['id']
    if float(props['s2:processing_baseline'])>=4:
        raise ValueError('Inspect BOA offset for processing baseline >=4')
    assets=item['assets']
    centre=Transformer.from_crs(4326,crs,always_xy=True).transform(*CENT)
    tr=rasterio.Affine(*assets['SCL']['proj:transform'][:6])
    i,j=(~tr)*centre
    win=Window(int(i)-257,int(j)-257,515,515)
    local=rasterio.windows.transform(win,tr)
    arrays={}
    for key in ['SCL','B04','B08']:
        a=assets[key]
        file=CACHE/f'{ident}-{key}-515.npy'
        if not file.exists():
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='45',GDAL_HTTP_MAX_RETRY='3'):
                with rasterio.open(a['href']+'?'+s2token()) as ds:
                    w=ds.window(*rasterio.windows.bounds(win,tr))
                    mode=Resampling.nearest if key=='SCL' else Resampling.average
                    arr=ds.read(1,window=w,out_shape=(515,515),resampling=mode,boundless=True,fill_value=0)
            np.save(file,arr)
        arrays[key]=np.load(file)
    scl,red,nir=[arrays[k] for k in ['SCL','B04','B08']]
    rr,cc=np.indices(scl.shape)
    xs,ys=local*(cc+.5,rr+.5)
    lon,lat=Transformer.from_crs(crs,4326,always_xy=True).transform(xs,ys)
    d=GEOD.inv(np.full_like(lon,CENT[0]),np.full_like(lat,CENT[1]),lon,lat)[2]
    land=mask_land(crs,local,d.shape,CENT,90)
    ocean=(d<=5000)&~land
    valid=np.isin(scl,[4,5,6,11])&(red>0)&(nir>0)&ocean
    water=valid & (scl==6) & (red<1200) & (nir<800)
    objects,n=label(water,structure=np.ones((3,3),int))
    keep=np.bincount(objects.ravel())>=21
    keep[0]=False
    opening=keep[objects]
    dist=d[opening].min() if opening.any() else np.nan
    frac=valid.sum()/ocean.sum()
    near=ocean&(d<=max(300,dist)) if np.isfinite(dist) else ocean
    inner=(valid&near).sum()/near.sum() if near.any() else 0
    status='insufficient visibility' if frac<.8 or inner<.9 else ('observed' if np.isfinite(dist) else 'beyond 5 km')
    return dict(sensor='Sentinel-2',scene=ident,time_utc=props['datetime'],cloud_scene_pct=props['eo:cloud_cover'],
                tier=props['s2:processing_baseline'],level1='L2A',rmse_m=np.nan,checksum_local_qa=sha(scl.tobytes()),
                eligible_sea_pixels=ocean.sum(),clear_sea_pixels=valid.sum(),clear_fraction=frac,
                coherent_water_pixels=opening.sum(),candidate_nearest_m=dist,near_clear_fraction=inner,
                geometry_ok=True,status=status,distance_m=dist if status=='observed' else np.nan)

def process(item):
    if item['collection']=='sentinel-2-l2a':
        row=s2(item)
    else:
        row=measure_scene(item,CENT)
        row['sensor']='Landsat'
    print(row['scene'],row['status'],row['distance_m'],flush=True)
    return row

if __name__=='__main__':
    items=[]
    for collection in ['landsat-c2-l2','sentinel-2-l2a']:
        result=get(STAC,{**PARAMS,'collections':collection}).json()
        assert not any(l['rel']=='next' for l in result['links'])
        items.extend(result['features'])
    token();s2token()
    with ThreadPoolExecutor(max_workers=12) as pool:
        rows=list(pool.map(process,items))
    df=pd.DataFrame(rows).sort_values('time_utc')
    df.to_csv(HERE/f'crozier_local_scenes{SUFFIX}.csv',index=False,float_format='%.5f')
