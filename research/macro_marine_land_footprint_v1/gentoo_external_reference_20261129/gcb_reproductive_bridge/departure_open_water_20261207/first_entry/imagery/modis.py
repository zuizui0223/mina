"""Observe classified 1-km Terra and Aqua ocean/ice via GIBS, bound possible overpass times."""
import io
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import rasterio
from PIL import Image
from scipy.ndimage import label
from pyproj import Transformer
from landsat import HERE, CACHE, YEARS, MAIN, A43, GEOD, mask_land, get, sha

WGS84_TO_MAP=Transformer.from_crs(4326,3031,always_xy=True)
RGB_OCEAN=(35,36,117)
RGB_SEA_ICE=(255,100,100)
CMR='https://cmr.earthdata.nasa.gov/search/granules.json'
# GIBS EPSG:3031 1km matrix 3 is a 1024-m projected display grid, 512 px/tile.
SPACING=1024
TILE_SIZE=512

@lru_cache()
def window(centre):
    x,y=WGS84_TO_MAP.transform(*centre)
    col=int((x+4194304)/(TILE_SIZE*SPACING))
    row=int((4194304-y)/(TILE_SIZE*SPACING))
    left=-4194304+col*TILE_SIZE*SPACING
    top=4194304-row*TILE_SIZE*SPACING
    i=int((x-left)/SPACING)
    j=int((top-y)/SPACING)
    sl=np.s_[j-8:j+9,i-8:i+9]
    tr=rasterio.Affine(SPACING,0,left+(i-8)*SPACING,0,-SPACING,top-(j-8)*SPACING)
    rr,cc=np.indices((17,17))
    xs,ys=tr*(cc+.5,rr+.5)
    lon,lat=Transformer.from_crs(3031,4326,always_xy=True).transform(xs,ys)
    d=GEOD.inv(np.full_like(lon,centre[0]),np.full_like(lat,centre[1]),lon,lat)[2]
    ocean=~mask_land(3031,tr,d.shape,centre,750) & (d<=5000)
    return row,col,sl,d,ocean

def all_swaths(year,platform):
    name='MOD29' if platform=='Terra' else 'MYD29'
    params={'short_name':name,'version':'61','bounding_box':'-45.72,-60.80,-45.45,-60.65',
            'temporal':f'{year}-11-30T00:00:00Z,{year+1}-02-01T23:59:59Z','page_size':2000}
    result=get(CMR,params)
    sw=result.json()['feed']['entry']
    assert int(result.headers['CMR-Hits'])==len(sw)
    return [(platform,entry['time_start'],entry['time_end'],entry['title']) for entry in sw]

def day(item):
    year,platform,date=item
    row,col,sl,d,ocean=window(A43 if year==2007 else MAIN)
    url=(f'https://gibs.earthdata.nasa.gov/wmts/epsg3031/best/MODIS_{platform}_L3_Sea_Ice_Daily/'
         f'default/{date}/1km/3/{row}/{col}.png')
    file=CACHE/f'{platform}-{date}.png'
    if not file.exists():
        file.write_bytes(get(url).content)
    raw=file.read_bytes()
    # Never use alpha as the validity test: the provider paints open ocean transparently.
    im=Image.open(io.BytesIO(raw))
    rgb=np.array(im.convert('RGB'))[sl]
    water=np.all(rgb==RGB_OCEAN,axis=2)&ocean
    ice=np.all(rgb==RGB_SEA_ICE,axis=2)&ocean
    valid=water|ice
    labels,_=label(water,structure=np.ones((3,3),int))
    keep=np.bincount(labels.ravel())>=2
    keep[0]=False
    opening=keep[labels]
    dist=d[opening].min() if opening.any() else np.nan
    near=ocean & (d<=max(1500,dist)) if np.isfinite(dist) else ocean
    frac=valid.sum()/ocean.sum()
    inner=(valid&near).sum()/near.sum() if near.any() else 0
    if frac<.8 or inner<.9:
        status='insufficient visibility'
    else:
        status='observed' if np.isfinite(dist) else 'beyond 5 km'
    return dict(season=year,platform=platform,date=date,url=url,sha256=sha(raw),
                ocean_cells=int(ocean.sum()),clear_cells=int(valid.sum()),ice_cells=int(ice.sum()),
                water_cells=int(water.sum()),clear_fraction=frac,near_clear_fraction=inner,status=status,
                candidate_m=dist,distance_m=dist if status=='observed' else np.nan)

if __name__=='__main__':
    CACHE.mkdir(parents=True,exist_ok=True)
    targets=[(y,platform,dt.strftime('%Y-%m-%d')) for y in YEARS for platform in ['Aqua','Terra']
             for dt in pd.date_range(f'{y}-12-01',f'{y+1}-01-31')]
    window(A43);window(MAIN)
    with ThreadPoolExecutor(max_workers=8) as ex:
        scenes=list(ex.map(day,targets))
        swaths=list(ex.map(lambda b:all_swaths(*b),[(y,s) for y in YEARS for s in ['Aqua','Terra']]))
    sw=pd.DataFrame([r for batch in swaths for r in batch],columns=['platform','start','end','granule'])
    sw.to_csv(HERE/'modis_swaths.csv',index=False)
    rows=pd.DataFrame(scenes)
    sw['date']=sw.start.str[:10]
    bounds=sw.groupby(['platform','date']).agg(earliest=('start','min'),latest=('end','max'),swaths=('start','size'))
    rows.join(bounds,on=['platform','date']).to_csv(HERE/'modis_days.csv',index=False,float_format='%.5f')
