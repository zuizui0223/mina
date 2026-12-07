"""Read 30 m Landsat optical observations and USGS quality flags around Gourlay."""
import argparse
import hashlib
import json
import tempfile
import time
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fiona
import numpy as np
import pandas as pd
import rasterio
import requests
from pyproj import Transformer, Geod
from rasterio.features import geometry_mask
from rasterio.windows import Window
from scipy.ndimage import label
from shapely.geometry import shape, mapping
from shapely.ops import transform

HERE = Path(__file__).resolve().parent
CACHE = Path(tempfile.gettempdir())/'mina-entry-scenes'
STAC = 'https://planetarycomputer.microsoft.com/api/stac/v1/search'
SIGN = 'https://planetarycomputer.microsoft.com/api/sas/v1/sign'
COAST = ('https://ramadda.data.bas.ac.uk/repository/entry/get/add_coastline_high_res_polygon_v7_9.gpkg'
         '?entryid=synth%3A9b4fab56-4999-4fe1-b17f-1466e41151c4%3AL2FkZF9jb2FzdGxpbmVfaGlnaF9yZXNfcG9seWdvbl92N185Lmdwa2c%3D')
MAIN = (-45.5875,-60.73055)
A43 = (-45.5855,-60.72755)
GEOD = Geod(ellps='WGS84')
YEARS=(2007,2011,2013,2015)

def get(url, params=None):
    for attempt in range(4):
        try:
            r=requests.get(url,params=params,timeout=80)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt==3:
                raise
            time.sleep(2**attempt)

@lru_cache(maxsize=1)
def token():
    url='https://planetarycomputer.microsoft.com/api/sas/v1/token/landsateuwest/landsat-c2'
    return get(url,{'cachebust':str(time.time())}).json()['token']

def catalog(y,c):
    centre=A43 if y==2007 else MAIN
    params={'collections':c,'bbox':','.join(str(v) for v in [centre[0]-.003,centre[1]-.002,centre[0]+.003,centre[1]+.002]),
            'datetime':f'{y}-12-01T00:00:00Z/{y+1}-01-31T23:59:59Z','limit':200}
    j=get(STAC,params).json()
    if any(l['rel']=='next' for l in j['links']):
        raise ValueError('Catalogue pagination required')
    return j['features']

def setup_coast():
    p=CACHE/'coast.gpkg'
    if not p.exists():
        p.write_bytes(get(COAST).content)
    return p

def mask_land(crs, affine, dims, cent, buffer):
    to_add=Transformer.from_crs(4326,3031,always_xy=True)
    x,y=to_add.transform(*cent)
    trans=Transformer.from_crs(3031,crs,always_xy=True)
    with fiona.open(setup_coast(),layer='add_coastline_high_res_polygon_v7_9') as fc:
        polys=[mapping(transform(trans.transform,shape(row.geometry)).buffer(buffer))
               for row in fc.filter(bbox=(x-10000,y-10000,x+10000,y+10000))]
    return geometry_mask(polys,out_shape=dims,transform=affine,invert=True)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def measure_scene(item, centre=None):
    props=item['properties']
    ident=item['id']
    stamp=pd.Timestamp(props['datetime'])
    cent=centre if centre is not None else (A43 if stamp.year in (2007,2008) else MAIN)
    row={'scene':ident,'time_utc':props['datetime'],'cloud_scene_pct':props['eo:cloud_cover'],
         'tier':props['landsat:collection_category']}
    # Request a small native-grid subset through validated range reads.
    assets=item['assets']
    def signed(key):
        return assets[key]['href']+'?'+token()
    meta=get(signed('mtl.json')).json()['LANDSAT_METADATA_FILE']
    level=meta.get('LEVEL1_PROCESSING_RECORD',{})
    row['level1']=level.get('PROCESSING_LEVEL','')
    row['rmse_m']=float(level.get('GEOMETRIC_RMSE_MODEL',np.nan))
    keys=['qa_pixel','qa_radsat','red','nir08']
    crs=props['proj:epsg']
    proj=Transformer.from_crs(4326,crs,always_xy=True)
    xy=proj.transform(*cent)
    trans=rasterio.Affine(*props['proj:transform'][:6])
    col,rownum=(~trans)*xy
    win=Window(int(col)-172,int(rownum)-172,345,345)
    local=rasterio.windows.transform(win,trans)
    arrays={}
    for key in keys:
        file=CACHE/(ident+'-'+key+'-345.npy')
        if not file.exists():
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='35',GDAL_HTTP_MAX_RETRY='3'):
                with rasterio.open(signed(key)) as ds:
                    if ds.transform != trans or ds.crs.to_epsg()!=crs:
                        raise ValueError('Inconsistent imagery geometry')
                    arr=ds.read(1,window=win,boundless=True,fill_value=0)
            np.save(file,arr)
        arrays[key]=np.load(file)
    qa,rad,red,nir=[arrays[k] for k in keys]
    row['checksum_local_qa']=sha(qa.tobytes())
    rr,cc=np.indices(qa.shape)
    xs,ys=local*(cc+.5,rr+.5)
    lon,lat=Transformer.from_crs(crs,4326,always_xy=True).transform(xs,ys)
    d=GEOD.inv(np.full_like(lon,cent[0]),np.full_like(lat,cent[1]),lon,lat)[2]
    ocean=(d<=5000)&~mask_land(crs,local,d.shape,cent,90)
    clear=((qa & 31)==0)&(rad==0)&(red>0)&(nir>0)&ocean
    optwater=clear & ((qa&128)!=0) & ((qa&32)==0) & ((red*.0000275-.2)<.12) & ((nir*.0000275-.2)<.08)
    objects,nobjects=label(optwater,structure=np.ones((3,3),dtype=int))
    large=np.bincount(objects.ravel())>=9
    large[0]=False
    held=large[objects]
    row['eligible_sea_pixels']=ocean.sum()
    row['clear_sea_pixels']=clear.sum()
    row['clear_fraction']=clear.sum()/ocean.sum()
    row['coherent_water_pixels']=held.sum()
    dist=d[held].min() if held.any() else np.nan
    row['candidate_nearest_m']=dist
    near=ocean & (d<=max(300,dist)) if np.isfinite(dist) else ocean
    inner=(clear&near).sum()/near.sum() if near.any() else 0
    row['near_clear_fraction']=inner
    geometry_ok=(row['tier']=='T1' and not np.isfinite(row['rmse_m'])) or row['rmse_m']<=90
    if row['clear_fraction']<.8 or inner<.9:
        status='insufficient visibility'
    elif not geometry_ok:
        status='unverified geolocation'
    else:
        status='observed' if np.isfinite(dist) else 'beyond 5 km'
    row['geometry_ok']=geometry_ok
    row['status']=status
    row['distance_m']=dist if status=='observed' else np.nan
    return row

if __name__=='__main__':
    CACHE.mkdir(parents=True,exist_ok=True)
    setup_coast()
    counts=[]
    optical=[]
    radar=[]
    for year in YEARS:
        for collection in ['landsat-c2-l2','sentinel-1-grd','sentinel-2-l2a']:
            items=catalog(year,collection)
            counts.append([year,collection,len(items)])
            if collection=='landsat-c2-l2':
                optical.extend(items)
            else:
                radar.extend({'collection':collection,'scene':it['id'],'time_utc':it['properties']['datetime'],
                              'polarizations':','.join(it['properties'].get('sar:polarizations',[]))} for it in items)
    pd.DataFrame(counts,columns=['season','collection','count']).to_csv(HERE/'catalog_counts.csv',index=False)
    pd.DataFrame(radar).to_csv(HERE/'other_sensors.csv',index=False)
    token()
    with ThreadPoolExecutor(max_workers=6) as pool:
        records=list(pool.map(measure_scene,optical))
    pd.DataFrame(records).sort_values('time_utc').to_csv(HERE/'landsat_scenes.csv',index=False,float_format='%.5f')
