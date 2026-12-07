"""Extract coastal ice from georeferenced images and match within-season departure days."""
import argparse
import itertools
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
import rasterio
from scipy.stats import t
from pyproj import Transformer
from rasterio.windows import Window
from derive_trips import GEOD, SITES

def sample_ice(site, dates, cache):
    dates = sorted({pd.Timestamp(d) - pd.Timedelta(days=lag) for d in dates for lag in (0, 1, 2)})
    coords = SITES[site]
    grid = {}
    geometry = None
    for day in dates:
        file = cache / f'{day:%Y%m%d}.tif'
        if not file.exists():
            continue
        with rasterio.open(file) as ds:
            signature = (ds.transform, ds.crs, ds.width, ds.height)
            if geometry is None:
                geometry = signature
                xy = Transformer.from_crs(4326, ds.crs, always_xy=True).transform(*coords)
                row, col = ds.index(*xy)
                window = Window(col-24, row-24, 49, 49)
                rr, cc = np.indices((49,49))
                xs, ys = ds.transform * (cc + col-24 + .5, rr + row-24 + .5)
                lon, lat = Transformer.from_crs(ds.crs, 4326, always_xy=True).transform(xs, ys)
                km = GEOD.inv(np.full_like(lon, coords[0]), np.full_like(lat, coords[1]), lon, lat)[2]/1000
                assert km[0,:].min() > 100 and km[-1,:].min() > 100
                assert km[:,0].min() > 100 and km[:,-1].min() > 100
            if geometry != signature:
                raise ValueError('Inconsistent raster grid')
            grid[day] = ds.read(1, window=window).astype(float)
    if not grid:
        return {}
    ocean = np.any(np.stack([arr <= 100 for arr in grid.values()]), axis=0)
    ring = (km >= 25) & (km <= 100) & ocean
    local = (km <= 100) & ocean
    exposures = {}
    for day, arr in grid.items():
        valid = arr <= 100
        cover = (valid & ring).sum()/ring.sum()
        stats = dict(cover=cover, sic=arr[valid & ring].mean(), nearest_valid=km[valid & local].min(),
                     ring_cells=int(ring.sum()), status='single chart', one_km=np.nan, km=np.nan)
        opening = (arr < 15) & local
        if cover >= .8 and opening.any():
            stats['one_km'] = km[opening].min()
        prev = grid.get(day-pd.Timedelta(days=1))
        if prev is not None and cover >= .8 and ((prev <= 100) & ring).sum()/ring.sum() >= .8:
            persistent = opening & (prev < 15)
            stats['status'] = 'observed' if persistent.any() else 'beyond 100 km or unresolved'
            if persistent.any():
                stats['km'] = km[persistent].min()
        exposures[day] = stats
    return exposures

def match(days, variant):
    ice, sic = ('previous_km','previous_sic') if variant == 'previous_date' else (
        'one_km' if variant == 'same_day' else 'km','sic')
    pairs = []
    for (site, season, stage), all_days in days.groupby(['site','season','stage']):
        sub = all_days.dropna(subset=[ice,sic]).set_index('date').sort_index()
        G = nx.Graph()
        for a,b in itertools.combinations(sub.index,2):
            gap = (b-a).days
            delta = abs(sub.loc[a,sic] - sub.loc[b,sic])
            if gap <= 7 and delta <= 5 and abs(sub.loc[a,ice]-sub.loc[b,ice]) >= 6.25:
                # One millipercentage-point criterion first, then calendar gap.
                G.add_edge(a,b,weight=-round(delta*1000)*1000-gap)
        matches = nx.max_weight_matching(G,maxcardinality=True,weight='weight')
        for a,b in sorted((min(e),max(e)) for e in matches):
            near,far = (a,b) if sub.loc[a,ice] < sub.loc[b,ice] else (b,a)
            n,f = sub.loc[near],sub.loc[far]
            pairs.append(dict(variant=variant,site=site,season=season,stage=stage,
                              near_date=near,far_date=far,near_km=n[ice],far_km=f[ice],
                              near_sic=n[sic],far_sic=f[sic],near_hours=np.exp(n.log_h),
                              far_hours=np.exp(f.log_h),near_trips=n.trips,far_trips=f.trips,
                              difference=f.log_h-n.log_h))
    return pd.DataFrame(pairs)

def run(trips, cache, output):
    trips['date'] = pd.to_datetime(trips.date)
    trips['log_h'] = np.log(trips.hours)
    keys = ['site','season','stage','date']
    birds = trips.groupby(keys+['bird']).agg(log_h=('log_h','mean'),trips=('hours','size')).reset_index()
    days = birds.groupby(keys).agg(log_h=('log_h','mean'),birds=('bird','size'),trips=('trips','sum')).reset_index()
    tables = []
    for site, sub in days.groupby('site'):
        e = sample_ice(site,sub.date.unique(),cache)
        env = pd.DataFrame.from_dict(e,orient='index')
        env.index.name = 'date'
        dated = sub.join(env,on='date')
        previous = env[['km','sic']].rename(columns=lambda name: 'previous_'+name)
        previous.index += pd.Timedelta(days=1)
        tables.append(dated.join(previous,on='date'))
    days = pd.concat(tables,ignore_index=True)
    days['status'] = days.status.fillna('no chart')
    days.to_csv(output/'departure_days.csv',index=False,float_format='%.8f')
    pairs = pd.concat([match(days, v) for v in ('primary','previous_date','same_day')],ignore_index=True)
    if pairs.empty:
        raise ValueError('No matched comparisons; inspect departure_days.csv')
    pairs.to_csv(output/'matched_pairs.csv',index=False,float_format='%.8f')
    sea = pairs.groupby(['variant','site','season']).agg(pairs=('difference','size'),
                trips_near=('near_trips','sum'),trips_far=('far_trips','sum'),log_ratio=('difference','mean')).reset_index()
    sea['far_near_ratio'] = np.exp(sea.log_ratio)
    sea.to_csv(output/'season_effects.csv',index=False,float_format='%.8f')
    result = []
    for (v,site), sub in sea.groupby(['variant','site']):
        effects = sub.log_ratio.to_numpy()
        m = effects.mean()
        flip = np.array([np.mean(effects*s) for s in itertools.product([-1,1],repeat=len(effects))])
        loo = [np.exp(np.delete(effects,i).mean()) for i in range(len(effects))] if len(effects)>1 else [np.nan]
        margin = t.ppf(.975, len(effects)-1) * effects.std(ddof=1)/np.sqrt(len(effects)) if len(effects)>1 else np.nan
        result.append(dict(variant=v,site=site,seasons=len(effects),pairs=sub.pairs.sum(),far_near_ratio=np.exp(m),
                           approx_ci_low=np.exp(m-margin),approx_ci_high=np.exp(m+margin),
                           two_sided_signflip_p=np.mean(abs(flip)>=abs(m)-1e-12),
                           positive_seasons=sum(effects>0),loo_min=min(loo),loo_max=max(loo)))
    pd.DataFrame(result).to_csv(output/'contrast_summary.csv',index=False,float_format='%.8f')
    print(pd.DataFrame(result).to_string(index=False))

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for arg in ('private_trips','ice_dir','output'):
        parser.add_argument(arg,type=Path)
    a = parser.parse_args()
    run(pd.read_csv(a.private_trips),a.ice_dir,a.output)
