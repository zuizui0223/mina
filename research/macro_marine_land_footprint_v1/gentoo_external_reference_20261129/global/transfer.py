"""Audit the fixed tolerance on unseen archipelagos and recalculate it in the original Antarctic folds."""
from pathlib import Path
import json, zipfile
import pandas as pd
import numpy as np
from scipy.spatial.distance import cdist
from scipy.spatial import cKDTree
from pyproj import Geod
from itertools import product

variables=['siconc','sos','tos']
frame=pd.read_csv(zipfile.ZipFile('inputs/frame.zip').open('opportunity_tiles.csv')).query('band_km==5').set_index('tile')
scenario=pd.read_csv(zipfile.ZipFile('inputs/future.zip').open('primary_tile_scenarios.csv'))
base=scenario.drop_duplicates('tile').set_index('tile').sort_index()
labels=frame.loc[base.index,'recorded_GEPE'].astype(bool)
original=base.loc[labels, [v+'_observed' for v in variables]].to_numpy()
x0=base[[v+'_observed' for v in variables]].to_numpy()
area=base.rock_area_m2.to_numpy()
archive=zipfile.ZipFile('inputs/analogue.zip')
meta=json.load(archive.open('result.json'))
scale=np.array(meta['standardization']['sd'])
folds=pd.read_csv(archive.open('transfer_scores.csv')).query("species=='GEPE' and mode=='native_exclusion'")
ext=pd.read_csv('global/sets/modern.csv')
out=[]
tol_out=[]
ranges=[]
geod=Geod(ellps='WGS84')
external_geo=pd.read_csv('global/roster.csv').set_index('site_id').loc[ext.site_id]
for a in external_geo.itertuples():
    targets=frame.loc[base.index]
    _,_,d=geod.inv(np.full(len(targets),a.lon),np.full(len(targets),a.lat),targets.lon.to_numpy(),targets.lat.to_numpy())
    ranges.append(d.min()/1000)
min_distance=min(ranges)
if min_distance<=200:
    raise ValueError('Check CGM native-cell exclusions for external training sites')
for metric in ('sic_only','euclidean3'):
    cols=1 if metric=='sic_only' else 3
    def points(x): return (np.asarray(x)/scale)[:,:cols]
    a=points(original); e=points(ext[variables])
    r=next(v for v in meta['analogue_scenarios'] if v['species']=='GEPE' and v['quantile']==.9 and v['metric']==metric)
    tol=r['threshold']
    for region in ext.region.unique():
        test=ext.region.eq(region)
        train=np.vstack((a,e[~test]))
        unique=np.unique(e[test],axis=0)
        dist=cdist(unique,train).min(axis=1)
        out.append(dict(metric=metric,region=region,threshold=tol,unique_reference_vectors=len(dist),within_threshold=int((dist<=tol+1e-12).sum()),median_distance=np.median(dist),min_distance=dist.min(),max_distance=dist.max()))
    fs=folds[folds.metric==metric].copy()
    held=points(base.loc[fs.tile,[v+'_observed' for v in variables]])
    updated=np.minimum(fs.distance.to_numpy(),cdist(held,e).min(axis=1))
    weights=np.array([1/(fs.block.nunique()*(fs.block==b).sum()) for b in fs.block])
    order=np.argsort(updated)
    new=float(updated[order][np.searchsorted(np.cumsum(weights[order]),.90)])
    tree=cKDTree(np.vstack((a,e)))
    b=(tree.query(points(x0))[0]<=new+1e-12)
    for model,rr in scenario.query("experiment=='ssp585' and period=='2081-2100'").groupby('model'):
        rr=rr.set_index('tile').reindex(base.index)
        y=points(rr[[v+'_conditional' for v in variables]])
        f=tree.query(y)[0]<=new+1e-12
        tol_out.append(dict(metric=metric,model=model,original_q90=tol,updated_q90=new,origin_records=len(fs),origin_blocks=fs.block.nunique(),min_external_to_antarctic_km=min_distance,baseline_pct=100*area[b].sum()/area.sum(),future_pct=100*area[f].sum()/area.sum()))
pd.DataFrame(out).to_csv('global/held_region.csv',index=False)
pd.DataFrame(tol_out).to_csv('global/recalibration.csv',index=False)
