"""Mosaic overlapping Sentinel-2 tiles and bound distance where only part of the ocean is visible."""
import json
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.warp import reproject
from scipy.ndimage import label
from landsat import CACHE,HERE,GEOD,mask_land,get,STAC,sha
from crozier_images import CENT,PARAMS,SUFFIX,s2token

def geo():
    x,y=Transformer.from_crs(4326,32759,always_xy=True).transform(*CENT)
    local=rasterio.Affine(20,0,x-257*20-10,0,-20,y+257*20+10)
    rr,cc=np.indices((515,515))
    XX,YY=local*(cc+.5,rr+.5)
    lon,lat=Transformer.from_crs(32759,4326,always_xy=True).transform(XX,YY)
    d=GEOD.inv(np.full_like(lon,CENT[0]),np.full_like(lat,CENT[1]),lon,lat)[2]
    ocean=(d<=5000)&~mask_land(32759,local,d.shape,CENT,90)
    return local,d,ocean

def tile(it,dst):
    ident=it['id']
    crs=it['properties']['proj:epsg']
    scl,red,nir=[np.load(CACHE/f'{ident}-{k}-515.npy') for k in ['SCL','B04','B08']]
    tr=rasterio.Affine(*it['assets']['SCL']['proj:transform'][:6])
    x,y=Transformer.from_crs(4326,crs,always_xy=True).transform(*CENT)
    col,row=(~tr)*(x,y)
    tr=tr*rasterio.Affine.translation(int(col)-257,int(row)-257)
    clear=np.isin(scl,[4,5,6,11])&(red>0)&(nir>0)
    water=clear&(scl==6)&(red<1200)&(nir<800)
    ice=clear&(scl==11)&(red>1200)&(nir>800)
    code=np.where(ice,3,np.where(water,2,clear.astype('uint8'))).astype('uint8')
    dstarray=np.zeros_like(code)
    reproject(code,dstarray,src_transform=tr,src_crs=crs,dst_transform=dst,dst_crs=32759,resampling=Resampling.nearest)
    metadata=CACHE/f'{ident}-granule.xml'
    if not metadata.exists():
        metadata.write_bytes(get(it['assets']['granule-metadata']['href']+'?'+s2token()).content)
    root=ET.fromstring(metadata.read_bytes())
    time=next(t.text for t in root.iter() if t.tag.split('}')[-1]=='SENSING_TIME')
    return dstarray,pd.Timestamp(time)

if __name__=='__main__':
    items=get(STAC,{**PARAMS,'collections':'sentinel-2-l2a'}).json()['features']
    groups={}
    for it in items:
        groups.setdefault(it['properties']['datetime'],[]).append(it)
    transform,d,ocean=geo()
    stats=[]
    s2token()
    for stamp,items in groups.items():
        with ThreadPoolExecutor(max_workers=3) as ex:
            obs=list(ex.map(lambda it:tile(it,transform),items))
        stack=np.stack([a for a,t in obs])
        # Unobserved tile edges are missing, not a disagreement.
        agreement=(stack.max(axis=0)==np.min(np.where(stack>0,stack,255),axis=0))
        merged=np.where(agreement,stack.max(axis=0),0)
        np.savez_compressed(CACHE/f'crozier-mosaic-{stamp[:10]}.npz',classes=merged,ocean=ocean,dist=d)
        clear=ocean&(merged>0)
        water=ocean&(merged==2)
        objects,n=label(water,structure=np.ones((3,3),int))
        large=np.bincount(objects.ravel())>=21
        large[0]=False
        patch=large[objects]
        edge_labels=np.unique(objects[patch & (d>=4800)])
        connected=patch & np.isin(objects,edge_labels)
        # Observable-sea possible water may be unknown, conflicting or a non-ice class.
        possible=ocean&(merged!=3)
        lower=d[possible].min() if possible.any() else np.nan
        upper=d[patch].min() if patch.any() else np.nan
        near=ocean & (d<=max(300,upper)) if np.isfinite(upper) else ocean
        inner=(clear&near).sum()/near.sum() if near.any() else 0
        frac=clear.sum()/ocean.sum()
        usable=frac>=.8 and inner>=.9
        status='insufficient visibility' if not usable else ('observed' if np.isfinite(upper) else 'beyond 5 km')
        times=[t for a,t in obs]
        stats.append(dict(datatake=stamp,tiles=len(obs),tile_start=min(times),tile_end=max(times),
                          eligible=int(ocean.sum()),clear_fraction=frac,near_clear_fraction=inner,
                          status=status,lower_m=lower,upper_m=upper,edge_upper_m=d[connected].min() if connected.any() else np.nan,
                          distance_m=upper if status=='observed' else np.nan,open_cells=int(patch.sum()),
                          sea_ice_cells=int((ocean&(merged==3)).sum()),edge_cells=int(connected.sum())))
    pd.DataFrame(stats).sort_values('datatake').to_csv(HERE/f'crozier_s2_passes{SUFFIX}.csv',index=False,float_format='%.4f')
