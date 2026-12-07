"""2022/23 Crozier Sentinel-2 local openings around recorded colony departure anchors."""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from scipy.ndimage import label

HERE=Path(__file__).resolve().parent
for folder in HERE.parents:
    for path in [folder/'adelie_entry_20261207'/'imagery',folder/'first_entry'/'imagery']:
        if (path/'landsat.py').exists():
            sys.path.insert(0,str(path))
from landsat import CACHE, GEOD, STAC, get, mask_land
from crozier_images import s2token

CENTER=(169.2,-77.45)
TO_UTM=Transformer.from_crs(4326,32759,always_xy=True)
CX,CY=TO_UTM.transform(*CENTER)
# Fixed pre-departure exposure grid including all Crozier subcolonies.
SIDE=801
GRID=rasterio.Affine(20,0,CX-SIDE*10,0,-20,CY+SIDE*10)
RR,CC=np.indices((SIDE,SIDE))
X,Y=GRID*(CC+.5,RR+.5)
LONG,LAT=Transformer.from_crs(32759,4326,always_xy=True).transform(X,Y)
BOX='168.85,-77.523,169.55,-77.377'
BEGIN='2022-12-09T00:00:00Z'
END='2023-01-22T23:59:59Z'

def meta(it,asset):
    file=CACHE/(it['id']+'-'+asset+'-atsea.xml')
    if not file.exists():
        file.write_bytes(get(it['assets'][asset]['href']+'?'+s2token()).content)
    return ET.fromstring(file.read_bytes())

def elems(root,tag):
    return [a for a in root.iter() if a.tag.split('}')[-1]==tag]

def tile(it,grid=GRID,side=SIDE,dest_crs=32759,cache_key='801-atsea'):
    ident=it['id']
    file=CACHE/(ident+'-'+cache_key+'.npz')
    if file.exists():
        with np.load(file) as z:
            return ident,str(z['stamp']),z['arr'],float(z['off_red']),float(z['off_nir']),float(z['gain'])
    m=meta(it,'product-metadata')
    off={e.attrib['band_id']:float(e.text) for e in elems(m,'BOA_ADD_OFFSET')}
    gain=float(elems(m,'BOA_QUANTIFICATION_VALUE')[0].text)
    if float(it['properties']['s2:processing_baseline'])<4 and not off:
        off_red,off_nir=0,0
    else:
        off_red,off_nir=off['3'],off['7']
    stamp=elems(meta(it,'granule-metadata'),'SENSING_TIME')[0].text
    arrays=[]
    for key in ['SCL','B04','B08']:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='45',GDAL_HTTP_MAX_RETRY='3'):
            with rasterio.open(it['assets'][key]['href']+'?'+s2token()) as ds:
                with WarpedVRT(ds,crs=f'EPSG:{dest_crs}',transform=grid,width=side,height=side,
                               resampling=Resampling.nearest if key=='SCL' else Resampling.average,
                               src_nodata=0,nodata=0) as vrt:
                    arrays.append(vrt.read(1))
    scl,red,nir=arrays
    clear=np.isin(scl,[4,5,6,11])&(red>0)&(nir>0)
    r=(red.astype(float)+off_red)/gain
    n=(nir.astype(float)+off_nir)/gain
    water=clear&(scl==6)&(r<.12)&(n<.08)
    ice=clear&(scl==11)&(r>.12)&(n>.08)
    arr=np.where(ice,3,np.where(water,2,clear.astype('uint8'))).astype('uint8')
    np.savez_compressed(file,arr=arr,stamp=stamp,off_red=off_red,off_nir=off_nir,gain=gain)
    return ident,stamp,arr,off_red,off_nir,gain

def patch(w):
    obj,_=label(w,structure=np.ones((3,3)))
    big=np.bincount(obj.ravel())>=21
    big[0]=False
    return big[obj]

def summarise(merged,d,ocean):
    clear=ocean&(merged>0)
    opened=patch(ocean&(merged==2))
    potential=patch(ocean&(merged!=3))
    lower=d[potential].min() if potential.any() else 5000
    upper=d[opened].min() if opened.any() else np.nan
    inner=ocean & (d<=max(300,upper)) if np.isfinite(upper) else ocean
    innerfrac=clear[inner].mean() if inner.any() else 0
    frac=clear[ocean].mean()
    eligible=(frac>=.8)&(innerfrac>=.9)
    return dict(clear_fraction=frac,inner_fraction=innerfrac,lower_m=lower,
                upper_m=upper,open_pixels=int(opened.sum()),marine_pixels=int(ocean.sum()),
                water_area_fraction=opened[ocean].mean(),qa_ok=eligible)

def main():
    cp=CACHE/'crozier-2223-atsea-s2-full-catalog.json'
    if not cp.exists():
        doc=get(STAC,{'bbox':BOX,'datetime':BEGIN+'/'+END,'collections':'sentinel-2-l2a','limit':1000}).json()
        assert not any(l['rel']=='next' for l in doc['links'])
        cp.write_text(json.dumps(doc))
    items=json.loads(cp.read_text())['features']
    s2token()
    with ThreadPoolExecutor(max_workers=12) as pool:
        product=dict((r[0],r) for r in pool.map(tile,items))
    land=mask_land(32759,GRID,(SIDE,SIDE),CENTER,90)
    # The archive contains two processing baselines for some identical tile acquisitions.
    # Keep one processing version per orbit/tile; assemble adjacent tiles from that orbit.
    groups={}
    chosen={}
    for it in sorted(items,key=lambda i:i['properties']['s2:generation_time']):
        props=it['properties']
        group=props['s2:datatake_id'].rsplit('_N',1)[0]
        chosen[group,props['s2:mgrs_tile']]=it['id']
    for (group,_),ident in chosen.items():
        groups.setdefault(group,[]).append(product[ident])
    anchors=[('Crozier_reference',*CENTER,None)]
    if (HERE/'trips.csv').exists():
        trips=pd.read_csv(HERE/'trips.csv')
        anchors += [(row.trip,row.origin_lon,row.origin_lat,pd.Timestamp(row.last_core)) for row in trips.itertuples()]
    obs=[]
    for name,lon,lat,depart in anchors:
        x,y=TO_UTM.transform(lon,lat)
        assert abs(x-CX)<3000 and abs(y-CY)<3000,'Grid must enclose entire marine disk'
        # Geodesic radial distances on ellipsoid.
        d=GEOD.inv(np.full_like(LONG,lon),np.full_like(LAT,lat),LONG,LAT)[2]
        ocean=(d<=5000)&~land
        for group,tiles in groups.items():
            if depart is not None and abs((pd.Timestamp(tiles[0][1])-depart).total_seconds())>86400:
                continue
            ss=np.stack([r[2] for r in tiles]); high=ss.max(axis=0)
            same=high==np.min(np.where(ss>0,ss,255),axis=0)
            merged=np.where(same,high,0)
            if name=='Crozier_reference':
                np.savez_compressed(CACHE/(group+'-crozier-atsea.npz'),classes=merged)
            stamps=[r[1] for r in tiles]
            obs.append(dict(anchor=name,origin_lon=lon,origin_lat=lat,group=group,
                    t0=min(stamps),t1=max(stamps),scene_count=len(tiles),**summarise(merged,d,ocean)))
    pd.DataFrame(obs).sort_values(['anchor','t0']).to_csv(HERE/'s2_openings.csv',index=False,float_format='%.5f')
    rows=[dict(scene=it['id'],group=it['properties']['s2:datatake_id'].rsplit('_N',1)[0],
          retained_current=it['id'] in chosen.values(),catalog_time=it['properties']['datetime'],
          sensing=product[it['id']][1],offset_red=product[it['id']][3],offset_nir=product[it['id']][4],
          scale=product[it['id']][5]) for it in items]
    pd.DataFrame(rows).sort_values('sensing').to_csv(HERE/'s2_manifest.csv',index=False)
if __name__=='__main__':
    main()
