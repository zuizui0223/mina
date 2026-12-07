"""Observe the ASI grid cell and catalogue optical footprints at two measured locations."""
import argparse
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
import requests
from pyproj import Transformer
from shapely.geometry import Point,shape


def catalogue(season,positions,cache):
    lon,lat=np.asarray(positions).T
    bbox=','.join(map(str,[round(lon.min()-.001,5),round(lat.min()-.001,5),
                           round(lon.max()+.001,5),round(lat.max()+.001,5)]))
    cache.mkdir(parents=True,exist_ok=True)
    scenes=[]
    for product in ['landsat-c2-l2']+(['sentinel-2-l2a'] if season>=2015 else []):
        file=cache/f'patch-{season}-{bbox}-{product}.json'
        if not file.exists():
            t=f'{season}-12-01T00:00:00Z/{season+1}-01-31T23:59:59Z'
            url='https://planetarycomputer.microsoft.com/api/stac/v1/search'
            response=requests.get(url,params={'collections':product,'datetime':t,'bbox':bbox,'limit':500},timeout=60)
            response.raise_for_status()
            result=response.json()
            if any(link['rel']=='next' for link in result['links']):
                raise ValueError('Paginate optical search')
            file.write_text(json.dumps(result),encoding='utf-8')
        for v in json.loads(file.read_text(encoding='utf-8'))['features']:
            scenes.append((pd.to_datetime(v['properties']['datetime'],utc=True),v['id'],shape(v['geometry'])))
    return scenes


def classify_points(out,charts,cache):
    patches=pd.read_csv(out/'effort_patches.csv')
    # Include all primary and alternate interpolator-eligible trips, deduplicating identical locations downstream.
    q=patches[patches.eligible_125min & patches.radius_km.eq(3)]
    stamp=lambda t: pd.Timestamp(t,tz='UTC')
    @lru_cache(maxsize=512)
    def sic(day,lon,lat):
        f=charts/f'{day:%Y%m%d}.tif'
        if not f.exists():
            return (np.nan,'no daily chart')
        with rasterio.open(f) as ds:
            transform=Transformer.from_crs(4326,ds.crs,always_xy=True)
            xy=transform.transform(lon,lat)
            val=float(next(ds.sample([xy]))[0])
            return (val,'valid') if 0<=val<=100 else (np.nan,'masked cell')
    rows=[]
    for season,group in q.groupby('season'):
        coords=np.concatenate([group[['center_lon','center_lat']].values,
                               group[['confirmed_patch_dive_lon','confirmed_patch_dive_lat']].values])
        scenes=catalogue(season,coords,cache)
        for b in group.itertuples():
            for label,lon,lat in [('patch center',b.center_lon,b.center_lat),
                                ('first located patch dive',b.confirmed_patch_dive_lon,b.confirmed_patch_dive_lat)]:
                point=Point(lon,lat)
                for clock in [0,3]:
                    when=stamp(b.confirmed_patch_dive_time)+pd.Timedelta(hours=clock)
                    values=[sic(when.normalize()-pd.Timedelta(days=j),lon,lat) for j in range(3)]
                    v=[a[0] for a in values]
                    prior=[ident for t,ident,poly in scenes if when-pd.Timedelta(hours=24)<=t<=when and poly.covers(point)]
                    rows.append(dict(site=b.site,season=season,stage=b.stage,bird=b.bird,trip=b.trip,
                                     departure_date=b.date,gps_gap_min=b.gps_gap_min,eligible_15min=b.eligible_15min,
                                     point=label,lon=lon,lat=lat,clock_add_h=clock,first_located_patch_dive_utc=when,
                                     sic_d0=v[0],sic_d1=v[1],sic_d2=v[2],status_d0=values[0][1],
                                     status_d1=values[1][1],status_d2=values[2][1],
                                     persistent_prior_low_ice=(v[1]<15 and v[2]<15) if np.isfinite(v[1:]).all() else None,
                                     optical_scenes_in_24h=len(prior),prior_scene_ids='|'.join(prior)))
    pd.DataFrame(rows).to_csv(out/'patch_habitat.csv',index=False,float_format='%.6f')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['out','charts','catalogue_cache']:
        p.add_argument(name,type=Path)
    a=p.parse_args()
    classify_points(a.out,a.charts,a.catalogue_cache)
