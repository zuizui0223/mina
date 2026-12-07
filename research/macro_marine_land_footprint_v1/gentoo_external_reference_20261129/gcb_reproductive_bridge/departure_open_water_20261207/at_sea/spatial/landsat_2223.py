"""Check same-departure Landsat candidates and measure only geometry-qualified shots."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from pyproj import Transformer
from scipy.ndimage import label
from imagery_2223 import HERE,CACHE,GEOD,STAC,get,mask_land,BOX,BEGIN,END,CENTER,CX,CY
from landsat import token
SIZE=535
GRID=rasterio.Affine(30,0,CX-SIZE*15,0,-30,CY+SIZE*15)
RR,CC=np.indices((SIZE,SIZE))
xx,yy=GRID*(CC+.5,RR+.5)
lon,lat=Transformer.from_crs(32759,4326,always_xy=True).transform(xx,yy)

def metrics(it):
    ident=it['id']
    cache=CACHE/(ident+'-ls-atsea-meta.json')
    if not cache.exists():
        xml=it['assets']['mtl.xml']['href'] if 'mtl.xml' in it['assets'] else it['assets']['mtl.json']['href'].replace('_MTL.json','_MTL.xml')
        root=ET.fromstring(get(xml+'?'+token()).content)
        level=root.find('.//LEVEL1_PROCESSING_RECORD')
        cache.write_text(json.dumps({e.tag:e.text for e in level}))
    m=json.loads(cache.read_text())
    rmse=float(m.get('GEOMETRIC_RMSE_MODEL',np.nan))
    geometry=(m.get('COLLECTION_CATEGORY',it['properties']['landsat:collection_category'])=='T1' or rmse<=90)
    p=CACHE/(ident+'-535-atsea.npz')
    if not p.exists():
        arr=[]
        for k in ['qa_pixel','qa_radsat','red','nir08']:
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='65',GDAL_HTTP_MAX_RETRY='3'):
                with rasterio.open(it['assets'][k]['href']+'?'+token()) as ds:
                    with WarpedVRT(ds,crs='EPSG:32759',transform=GRID,width=SIZE,height=SIZE,resampling=Resampling.nearest) as vrt:
                        arr.append(vrt.read(1))
        qa,rad,red,nir=arr
        clear=((qa & 31)==0)&(rad==0)&(red>0)&(nir>0)
        r=red*.0000275-.2;n=nir*.0000275-.2
        water=clear&((qa&128)!=0)&((qa&32)==0)&(r<.12)&(n<.08)
        ice=clear&((qa&32)!=0)&(r>.12)&(n>.08)
        code=np.where(ice,3,np.where(water,2,clear.astype('uint8'))).astype('uint8')
        np.savez_compressed(p,code=code,red=np.where(clear,r,np.nan).astype('float32'))
    return ident,it['properties']['datetime'],m['PROCESSING_LEVEL'],rmse,geometry

def supported(a):
    obj,_=label(a,np.ones((3,3),int))
    big=np.bincount(obj.ravel())>=9;big[0]=False
    return big[obj]

def main():
    cache=CACHE/'crozier-2223-atsea-ls-full-catalog.json'
    if not cache.exists():
        data=get(STAC,{'bbox':BOX,'datetime':BEGIN+'/'+END,'collections':'landsat-c2-l2','limit':1000}).json()
        assert not any(l['rel']=='next' for l in data['links'])
        cache.write_text(json.dumps(data))
    allitems=json.loads(cache.read_text())['features']
    trip=pd.read_csv(HERE/'trips.csv',parse_dates=['last_core','first_offshore'])
    def prior(d):
        return trip[(trip.last_core>=d) & (trip.first_offshore<=d+pd.Timedelta(hours=24))]
    relevant=[it for it in allitems if len(prior(pd.Timestamp(it['properties']['datetime'])))]
    token()
    with ThreadPoolExecutor(8) as pool:
        info=list(pool.map(metrics,relevant))
    mask=mask_land(32759,GRID,(SIZE,SIZE),CENTER,90)
    bounds=[]
    for ident,t,level,rmse,geo in info:
        with np.load(CACHE/(ident+'-535-atsea.npz')) as z: code=z['code']
        for tr in prior(pd.Timestamp(t)).itertuples():
            d=GEOD.inv(np.full_like(lon,tr.origin_lon),np.full_like(lat,tr.origin_lat),lon,lat)[2]
            ocean=(d<=5000)&~mask
            clear=ocean&(code>0)
            opened=supported(ocean&(code==2));potential=supported(ocean&(code!=3))
            upper=d[opened].min() if opened.any() else np.nan
            lower=d[potential].min() if potential.any() else 5000
            subset=ocean&(d<=max(300,upper)) if np.isfinite(upper) else ocean
            inf=clear[subset].mean() if subset.any() else 0
            frac=clear[ocean].mean()
            bounds.append(dict(anchor=tr.trip,scene=ident,time_utc=t,level1=level,rmse_m=rmse,
                    geometry_ok=geo,clear_fraction=frac,inner_fraction=inf,lower_m=lower,upper_m=upper,
                    qa_ok=bool(geo and frac>=.8 and inf>=.9),water_pixels=opened.sum()))
    out=pd.DataFrame(bounds)
    out.to_csv(HERE/'landsat_prior.csv',index=False,float_format='%.5f')
    screened=set(it['id'] for it in relevant)
    pd.DataFrame([dict(scene=it['id'],utc=it['properties']['datetime'],tier=it['properties']['landsat:collection_category'],
       screened_prior=it['id'] in screened) for it in allitems]).sort_values('utc').to_csv(HERE/'landsat_manifest.csv',index=False)
    print(len(allitems),len(relevant),out.groupby('geometry_ok').scene.nunique(),sum(out.qa_ok))
if __name__=='__main__':
    main()
