"""Patch-aware lower bounds for the Jan 2/9 Crozier contrast. Keep the original lower bound."""
import numpy as np
import pandas as pd
from scipy.ndimage import label
from pyproj import Transformer
from crozier_images import CENT
from crozier_landsat_bounds import native
from landsat import CACHE,HERE,GEOD,get,STAC,mask_land

def patch_info(mask,d,k):
    components,_=label(mask,structure=np.ones((3,3),int))
    sizes=np.bincount(components.ravel())
    eligible=(components!=0)&(sizes[components]>=k)
    if not eligible.any():
        return 5000,0
    j=np.unravel_index(np.argmin(np.where(eligible,d,np.inf)),d.shape)
    return float(d[j]),int(sizes[components[j]])

def metrics(sensor,date,clear,water,ice,ocean,d,k):
    physical=ocean&~ice
    classifier=ocean&(water|~clear)
    raw=float(d[physical].min())
    low,n=patch_info(physical,d,k)
    alg,na=patch_info(classifier,d,k)
    upper,nu=patch_info(water&ocean,d,k)
    return dict(sensor=sensor,date=date,minimum_cells=k,raw_lower_m=raw,possible_patch_lower_m=low,
                possible_patch_area_cells=n,rule_conditional_lower_m=alg,rule_possible_area_cells=na,
                observed_upper_m=upper if nu else np.nan,observed_patch_area_cells=nu)

if __name__=='__main__':
    from crozier_s2_passes import geo,tile
    from crozier_images import s2token
    records=[]
    params={'bbox':'169.19,-77.453,169.21,-77.447','datetime':'2017-01-02T00:00:00Z/2017-01-09T23:59:59Z','limit':100}
    items=get(STAC,{**params,'collections':'landsat-c2-l2'}).json()['features']
    for it in items:
        day=it['properties']['datetime'][:10]
        if day not in ['2017-01-02','2017-01-09']:
            continue
        qa,tr,sc=native(it,'qa_pixel',345);rad,_,_=native(it,'qa_radsat',345)
        red,_,_=native(it,'red',345);nir,_,_=native(it,'nir08',345)
        rr,cc=np.indices(qa.shape);xx,yy=tr*(cc+.5,rr+.5)
        lon,lat=Transformer.from_crs(sc,4326,always_xy=True).transform(xx,yy)
        d=GEOD.inv(np.full_like(lon,CENT[0]),np.full_like(lat,CENT[1]),lon,lat)[2]
        ocean=(d<=5000)&~mask_land(sc,tr,d.shape,CENT,90)
        clear=((qa&31)==0)&(rad==0)&(red>0)&(nir>0)
        red=red*.0000275-.2;nir=nir*.0000275-.2
        water=clear&((qa&128)!=0)&((qa&32)==0)&(red<.12)&(nir<.08)
        ice=clear&((qa&32)!=0)&(red>.12)&(nir>.08)
        records.append(metrics('Landsat',day,clear,water,ice,ocean,d,9))
    si=get(STAC,{**params,'collections':'sentinel-2-l2a'}).json()['features']
    tr,d,ocean=geo();s2token()
    arr=np.stack([tile(it,tr)[0] for it in si if it['properties']['datetime'].startswith('2017-01-02')])
    known=(arr.max(axis=0)==np.min(np.where(arr>0,arr,255),axis=0))
    codes=np.where(known,arr.max(axis=0),0)
    records.append(metrics('Sentinel-2','2017-01-02',codes>0,codes==2,codes==3,ocean,d,21))
    pd.DataFrame(records).to_csv(HERE/'crozier_january_patch_bounds.csv',index=False,float_format='%.4f')
