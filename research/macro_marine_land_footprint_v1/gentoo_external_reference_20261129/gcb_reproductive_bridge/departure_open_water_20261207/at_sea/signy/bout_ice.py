"""Sample MODIS ice/water at first located repeated-dive bouts and search Landsat coverage."""
import argparse
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from scipy.ndimage import label


def run(out,previous,cache):
    sys.path.insert(0,str((previous/'imagery').resolve()))
    from modis import window, RGB_OCEAN, RGB_SEA_ICE
    records=pd.read_csv(out/'signy_trips.csv')
    scenes=pd.read_csv(previous/'imagery'/'modis_days.csv')
    for field in ('earliest','latest'):
        scenes[field]=pd.to_datetime(scenes[field],utc=True,format='mixed')
    landsat=pd.read_csv(previous/'imagery'/'landsat_scenes.csv')
    landsat['t']=pd.to_datetime(landsat.time_utc,utc=True)
    @lru_cache(maxsize=20)
    def rgb(path):
        with Image.open(path) as img:
            return np.array(img.convert('RGB'))
    rows=[]
    for b in records.dropna(subset=['bout_lon','bout_lat']).itertuples():
        center=(b.bout_lon,b.bout_lat)
        rr,cc,sl,d,ocean=window(center)
        for add in (0,3):
            when=pd.to_datetime(b.bout_start,utc=True)+pd.Timedelta(hours=add)
            lo=when-pd.Timedelta(hours=24)
            good=scenes[(scenes.season==b.season)&(scenes.earliest>=lo)&(scenes.latest<=when)]
            base=dict(site=b.site,bird=b.bird,trip=b.trip,date=b.date,clock_add_h=add,bout_utc=when,
                      landsat_covering_colony_24h=int(landsat.t.between(lo,when).sum()),
                      modis_candidates=len(good))
            if good.empty:
                rows.append(base)
            for v in good.itertuples():
                # The full cached tile is valid only if it contains this bird's coordinate.
                urlrow,urlcol=map(int,v.url[:-4].split('/')[-2:])
                if (urlrow,urlcol)!=(rr,cc):
                    raise ValueError('New tile required')
                arr=rgb(cache/f'{v.platform}-{v.date}.png')[sl]
                water=np.all(arr==RGB_OCEAN,axis=2)&ocean
                ice=np.all(arr==RGB_SEA_ICE,axis=2)&ocean
                valid=water|ice
                labs,_=label(water,np.ones((3,3)))
                sizes=np.bincount(labs.ravel())
                openpix=(labs>0)&(sizes[labs]>=2)
                nearest=d[openpix].min() if openpix.any() else np.nan
                near=ocean&(d<=max(1500,nearest)) if np.isfinite(nearest) else ocean
                clear=valid.sum()/ocean.sum() if ocean.any() else np.nan
                inner=(valid&near).sum()/near.sum() if near.any() else np.nan
                ok=(clear>=.8 and inner>=.9)
                point='coastal mask' if not ocean[8,8] else (
                    'open' if water[8,8] else 'ice' if ice[8,8] else 'unobserved')
                rows.append(dict(**base,platform=v.platform,image_date=v.date,
                                 earliest_swath_utc=v.earliest,latest_swath_utc=v.latest,
                                 bout_pixel=point,clear_fraction_5km=clear,inner_clear_fraction=inner,
                                 candidate_distance_m=nearest,confirmed_open_distance_m=nearest if ok else np.nan))
    pd.DataFrame(rows).to_csv(out/'bout_optical_coverage.csv',index=False,float_format='%.6f')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('out','previous','cache'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    run(a.out,a.previous,a.cache)
