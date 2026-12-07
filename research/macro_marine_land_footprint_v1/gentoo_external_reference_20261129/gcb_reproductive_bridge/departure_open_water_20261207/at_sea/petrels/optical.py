"""Pre-departure Sentinel-2 openings at the published Île des Pétrels island reference."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'spatial'))
from imagery_2223 import get, STAC, tile, summarise, mask_land, GEOD

HERE=Path(__file__).resolve().parent
CENTER=(140+1/60,-(66+40/60))
CRS=32754
SIDE=515

def main():
    trips=pd.read_csv(HERE/'trips.csv').query('chicks_known and season>=2015')
    x,y=Transformer.from_crs(4326,CRS,always_xy=True).transform(*CENTER)
    grid=rasterio.Affine(20,0,x-SIDE*10,0,-20,y+SIDE*10)
    rr,cc=np.indices((SIDE,SIDE))
    xx,yy=grid*(cc+.5,rr+.5)
    lon,lat=Transformer.from_crs(CRS,4326,always_xy=True).transform(xx,yy)
    d=GEOD.inv(np.full_like(lon,CENTER[0]),np.full_like(lat,CENTER[1]),lon,lat)[2]
    ocean=(d<=5000)&~mask_land(CRS,grid,d.shape,CENTER,90)
    bbox=f'{lon.min()},{lat.min()},{lon.max()},{lat.max()}'
    rows=[]; manifest=[]
    for season,g in trips.groupby('season'):
        ts=pd.to_datetime(g.depart,utc=True)
        begin=(ts.min()-pd.Timedelta(days=2)).strftime('%Y-%m-%dT00:00:00Z')
        end=ts.max().strftime('%Y-%m-%dT23:59:59Z')
        response=get(STAC,{'collections':'sentinel-2-l2a','bbox':bbox,'datetime':begin+'/'+end,'limit':1000}).json()
        assert not any(l['rel']=='next' for l in response['links'])
        items={}
        for it in response['features']:
            stamp=pd.Timestamp(it['properties']['datetime'])
            if ts.between(stamp-pd.Timedelta(minutes=10),stamp+pd.Timedelta(hours=24,minutes=10)).any():
                items[it['id']]=it
        if not items: continue
        print(season,len(items),'assets',flush=True)
        def read(it):
            return tile(it,grid,SIDE,CRS,'petrels-ref-515')
        with ThreadPoolExecutor(max_workers=10) as pool:
            files={r[0]:r for r in pool.map(read,items.values())}
        groups={}
        for ident,it in items.items():
            key=it['properties']['s2:datatake_id']
            groups.setdefault(key,[]).append(files[ident])
            r=files[ident]
            manifest.append(dict(season=season,scene=ident,group=key,sensing=r[1],red_offset=r[3],nir_offset=r[4],gain=r[5]))
        for key,part in groups.items():
            a=np.stack([r[2] for r in part])
            high=a.max(axis=0);agree=high==np.min(np.where(a>0,a,255),axis=0)
            merged=np.where(agree,high,0)
            stamps=[r[1] for r in part]
            rows.append(dict(season=season,group=key,start=min(stamps),end=max(stamps),**summarise(merged,d,ocean)))
        pd.DataFrame(rows).to_csv(HERE/'s2_days.csv',index=False,float_format='%.5f')
        pd.DataFrame(manifest).to_csv(HERE/'s2_sources.csv',index=False)
if __name__=='__main__':
    main()
