"""Recompute all Crozier optical distances from the mapped weighbridge subcolony."""
from functools import lru_cache
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from scipy.ndimage import label
from landsat import CACHE,HERE,GEOD,get,STAC,mask_land
from crozier_images import CENT
from crozier_landsat_bounds import native
from crozier_s2_passes import geo,tile
from crozier_patch_bounds import patch_info

WB=(169.21657640671214,-77.44993902332868)

@lru_cache()
def window(crs,tr,size):
    # Extend the original image footprint; never assume an unobserved outer strip is clear.
    tr=tr*rasterio.Affine.translation(-32,-32)
    shape=(size+64,size+64)
    rr,cc=np.indices(shape);xx,yy=tr*(cc+.5,rr+.5)
    lon,lat=Transformer.from_crs(crs,4326,always_xy=True).transform(xx,yy)
    d=GEOD.inv(np.full_like(lon,WB[0]),np.full_like(lat,WB[1]),lon,lat)[2]
    assert min(d[0].min(),d[-1].min(),d[:,0].min(),d[:,-1].min())>5000
    ocean=(d<=5000)&~mask_land(crs,tr,shape,WB,90)
    return d,ocean

def measures(clear,water,ice,tr,crs,k):
    d,ocean=window(crs,tr,clear.shape[0])
    source=np.pad(np.ones(clear.shape,dtype=bool),32)
    clear=np.pad(clear,32)&ocean;water=np.pad(water,32)&ocean;ice=np.pad(ice,32)&ocean
    possible=ocean&~ice
    low,nlow=patch_info(possible,d,k);hi,nhi=patch_info(water,d,k)
    low_classifier,nclass=patch_info(ocean&(~clear|water),d,k)
    raw=d[possible].min() if possible.any() else 5000
    upper=hi if nhi else np.nan
    connected,_=label(water,structure=np.ones((3,3),int));sizes=np.bincount(connected.ravel())
    patch=(connected>0)&(sizes[connected]>=k)
    edge=patch&np.isin(connected,np.unique(connected[patch&(d>=4800)]))
    near=ocean&(d<=max(300,upper)) if np.isfinite(upper) else ocean
    frac=clear.sum()/ocean.sum()
    inner=(clear&near).sum()/near.sum() if near.any() else 0
    status='insufficient visibility' if frac<.8 or inner<.9 else ('observed' if np.isfinite(upper) else 'beyond 5 km')
    return dict(status=status,clear_fraction=frac,near_clear_fraction=inner,sea_cells=int(ocean.sum()),
                nearest_observable_cell_m=d[ocean].min(),outside_source_fraction=(ocean&~source).sum()/ocean.sum(),
                raw_lower_m=raw,lower_m=low,rule_lower_m=low_classifier,upper_m=upper,
                edge_upper_m=d[edge].min() if edge.any() else np.nan,open_cells=int(patch.sum()),
                possible_patch_cells=nlow,observed_patch_cells=nhi)

def measure_year(year):
    params={'bbox':'169.19,-77.453,169.21,-77.447','datetime':f'{year}-12-19T00:00:00Z/{year+1}-01-15T23:59:59Z',
            'limit':200}
    by_collection=lambda c: get(STAC,{**params,'collections':c}).json()['features']
    suffix='' if year==2018 else '_'+str(year)
    meta=pd.read_csv(HERE/f'crozier_local_scenes{suffix}.csv').set_index('scene')
    registration=pd.read_csv(HERE/f'crozier_landsat_bounds{suffix}.csv').set_index('scene')
    static=pd.read_csv(HERE/'crozier_static_registration.csv').set_index('scene')
    rows=[]
    for it in by_collection('landsat-c2-l2'):
        ident=it['id'];q,tr,crs=native(it,'qa_pixel',345);s,_,_=native(it,'qa_radsat',345)
        r,_,_=native(it,'red',345);n,_,_=native(it,'nir08',345)
        clear=((q&31)==0)&(s==0)&(r>0)&(n>0)
        r=r*.0000275-.2;n=n*.0000275-.2
        water=clear&((q&128)!=0)&((q&32)==0)&(r<.12)&(n<.08)
        ice=clear&((q&32)!=0)&(r>.12)&(n>.08)
        row=measures(clear,water,ice,tr,crs,9)
        stamp=pd.Timestamp(it['properties']['datetime'])
        row.update(sensor='Landsat',season=year,scene=ident,start_utc=stamp,end_utc=stamp,
                   metadata_ok=bool(meta.loc[ident].geometry_ok),relative_geometry_ok=bool(registration.loc[ident].registration_ok),
                   static_geometry_ok=bool(static.loc[ident].static_registration_ok) if ident in static.index else False)
        rows.append(row)
    groups={}
    for it in by_collection('sentinel-2-l2a'):
        groups.setdefault(it['properties']['datetime'],[]).append(it)
    grid,_,_=geo()
    for stamp,items in groups.items():
        obs=[tile(it,grid) for it in items]
        arr=np.stack([a for a,t in obs]);agreement=(arr.max(axis=0)==np.min(np.where(arr>0,arr,255),axis=0))
        code=np.where(agreement,arr.max(axis=0),0)
        row=measures(code>0,code==2,code==3,grid,32759,21)
        times=[t for a,t in obs]
        row.update(sensor='Sentinel-2',season=year,scene=stamp,start_utc=min(times),end_utc=max(times),
                   metadata_ok=True,relative_geometry_ok=True,static_geometry_ok=False)
        rows.append(row)
    return rows

if __name__=='__main__':
    rows=[]
    for year in [2016,2017,2018]:
        rows+=measure_year(year)
        pd.DataFrame(rows).sort_values('start_utc').to_csv(HERE/'crozier_wb_exposures.csv',index=False,float_format='%.5f')
