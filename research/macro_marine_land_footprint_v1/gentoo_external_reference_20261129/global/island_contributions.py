"""Allocate added analogue area equally across added islands that match each newly covered tile."""
import json,zipfile
from pathlib import Path
import pandas as pd
import numpy as np
from scipy.spatial.distance import cdist

a=zipfile.ZipFile('inputs/analogue.zip')
meta=json.load(a.open('result.json'))
cols=['siconc','sos','tos']
scale=np.array(meta['standardization']['sd'])
tiles=pd.read_csv(zipfile.ZipFile('inputs/future.zip').open('primary_tile_scenarios.csv')).query("period=='2081-2100' and experiment=='ssp585'")
frame=pd.read_csv(zipfile.ZipFile('inputs/frame.zip').open('opportunity_tiles.csv')).query('band_km==5')
tile=tiles[tiles.model=='ACCESS-CM2'].sort_values('tile')
baseline=tile[[c+'_observed' for c in cols]].to_numpy()
orig=baseline[tile.tile.isin(frame.loc[frame.recorded_GEPE==1,'tile'])]
std_sites=pd.read_csv('global/sets/modern.csv')[cols].to_numpy()
historical=pd.read_csv('global/ssi2011_audit.csv').merge(pd.read_csv('sources/ssi_2011_breeding_sites.csv')[['site','island']],on='site',validate='one_to_one')
area=tile.rock_area_m2.to_numpy()
rows=[]
for metric,dim in [('sic_only',1),('euclidean3',3)]:
    q=next(r['threshold'] for r in meta['analogue_scenarios'] if r['species']=='GEPE' and r['metric']==metric and r['quantile']==.9)
    for scenario,values in {'baseline':baseline,**{k:g.sort_values('tile')[[c+'_conditional' for c in cols]].to_numpy() for k,g in tiles.groupby('model')}}.items():
        def hit(ref):
            return cdist((values/scale)[:,:dim],(ref/scale)[:,:dim]).min(axis=1)<=q+1e-12
        old=hit(np.vstack([orig,std_sites]))
        islands=sorted(set(historical.island))
        hits=np.array([hit(historical.loc[historical.island==i,cols].to_numpy()) for i in islands]) & ~old
        credit=(hits/np.maximum(hits.sum(axis=0),1))*area[None,:]
        if not np.isclose(credit.sum(),area[hits.any(axis=0)].sum()): raise ValueError('coverage allocation error')
        for i,c in zip(islands,credit):
            rows.append(dict(metric=metric,field=scenario,island=i,added_share_pp=100*c.sum()/area.sum()))
pd.DataFrame(rows).to_csv('global/island_contributions.csv',index=False)
