"""Fixed-reference extension of V32 using verified external breeding-colony climatologies."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from pyproj import Transformer
from scipy.spatial.distance import cdist

PINS = {
    'future': 'bac958ee1c96168e730a1f5c23c13614da6d3da322d04ee29ee504d857466e94',
    'frame': '13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060',
    'analogue': '2b3066535396dd9c5b8d813a7a7870873ee0a885cab1ae5ffdbed02617105dd7'
}
AXES = ('siconc', 'sos', 'tos')


def archive_file(root, archive, name):
    path = root / (archive + '.zip')
    if hashlib.sha256(path.read_bytes()).hexdigest() != PINS[archive]:
        raise ValueError(f'Artifact digest mismatch in {path}')
    with ZipFile(path) as z:
        return z.read(name).decode('utf-8-sig')


def rows(text):
    return list(csv.DictReader(io.StringIO(text)))


def write_csv(path, data):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=data[0])
        writer.writeheader()
        writer.writerows(data)


def read_inputs(root):
    frame = {r['tile']: r for r in rows(archive_file(root,'frame','opportunity_tiles.csv')) if r['band_km']=='5'}
    scenarios = rows(archive_file(root,'future','primary_tile_scenarios.csv'))
    groups = {}
    for r in scenarios:
        key = (r['model'], r['experiment'], r['period'])
        panel = groups.setdefault(key,{})
        assert r['tile'] not in panel
        panel[r['tile']] = r
    first = next(iter(groups.values()))
    tiles = sorted(first, key=int)
    assert len(groups)==12 and len(tiles)==1401 and all(set(p)==set(tiles) for p in groups.values())
    labels = np.array([bool(int(frame[t]['recorded_GEPE'])) for t in tiles])
    assert labels.sum()==37
    x = np.array([[float(first[t][v+'_observed']) for v in AXES] for t in tiles])
    area = np.array([float(first[t]['rock_area_m2']) for t in tiles])
    assert np.isfinite(x).all() and (area>0).all()
    return frame,groups,tiles,labels,x,area


def geometry(sites, inputs, output):
    frame,_,tiles,labels,_,_ = read_inputs(inputs)
    fwd=Transformer.from_crs(4326,3031,always_xy=True)
    inv=Transformer.from_crs(3031,4326,always_xy=True)
    data=[]
    for r in sites:
        lon,lat=float(r['lon']),float(r['lat'])
        x,y=fwd.transform(lon,lat)
        # The fixed V25b 10-km grid has an origin that is an integer multiple of 10 km.
        # Extend its geometry only. A mapped rock-hit centroid is unavailable off-frame.
        grid_lon,grid_lat=inv.transform(10000*(math.floor(x/10000)+.5),10000*(math.floor(y/10000)+.5))
        data.extend([dict(site_id=r['site_id'],lat=lat,lon=lon),
                     dict(site_id='grid__'+r['site_id'],lat=grid_lat,lon=grid_lon)])
    controls=sorted((t for t,b in zip(tiles,labels) if b),key=lambda t:float(frame[t]['lat']))
    for t in (controls[0],controls[len(controls)//2],controls[-1]):
        data.append(dict(site_id='bridge__'+t,lat=float(frame[t]['lat']),lon=float(frame[t]['lon'])))
    assert len(set(d['site_id'] for d in data))==len(data)
    write_csv(output,data)


def analyze(sites, inputs, climate_file, out):
    frame,groups,tiles,labels,x,area=read_inputs(inputs)
    out.mkdir(parents=True,exist_ok=True)
    climate=rows(climate_file.read_text())
    c={r['site_id']:r for r in climate}
    assert len(c)==len(climate) and set(r['site_id'] for r in sites)<=set(c)
    original=json.loads(archive_file(inputs,'analogue','result.json'))
    scale=np.array(original['standardization']['sd'])
    weights=np.array([float(frame[t]['rock_pixels']) for t in tiles])
    mu=np.average(x, weights=weights, axis=0)
    np.testing.assert_allclose(np.sqrt(np.average((x-mu)**2,weights=weights,axis=0)),scale,rtol=0,atol=1e-12)
    bridge={}
    for site,r in c.items():
        if site.startswith('bridge__'):
            assert int(r['complete'])
            dif=np.abs(x[tiles.index(site.split('__')[1])]-[float(r[v]) for v in AXES])
            if max(dif)>1e-7: raise ValueError(f'Bridge climate mismatch at {site}: {dif}')
            bridge[site]=dif.tolist()
    assert len(bridge)==3
    original_masks={(r['tile'],r['experiment'],r['period']):r for r in rows(archive_file(inputs,'analogue','primary_tile_analogues.csv')) if r['species']=='GEPE'}
    assert len(original_masks)==4*len(tiles)
    panels={('observed','observed','1995-2014'):x}
    for key,group in groups.items():
        assert all(float(group[t]['rock_area_m2'])==a for t,a in zip(tiles,area))
        panels[key]=np.array([[float(group[t][v+'_conditional']) for v in AXES] for t in tiles])
    assert all(np.isfinite(p).all() for p in panels.values())
    oldrt=x[labels]/scale
    olds={key:cdist(val/scale,oldrt).min(axis=1) for key,val in panels.items()}
    area_total=area.sum()
    extra=[]
    monthly=rows((climate_file.parent/'monthly.csv').read_text())
    mask_fractions={}
    for r in monthly:
        if r['outside_climatology_fraction_if_declared']:
            mask_fractions.setdefault(r['site_id'],[]).append(float(r['outside_climatology_fraction_if_declared']))
    siteinfo=[]
    summary=[]
    primary_tiles=[]
    for geom,prefix in [('colony',''),('grid_center','grid__')]:
        available=[r for r in sites if int(c[prefix+r['site_id']]['complete'])]
        for r in sites:
            row=c[prefix+r['site_id']]
            siteinfo.append(dict(site_id=r['site_id'],region=r['region'],modern=int(r['modern_evidence']),geometry=geom,
                                 mean_fraction_osi_max_ice_climo=float(np.mean(mask_fractions[prefix+r['site_id']])) if mask_fractions.get(prefix+r['site_id']) else None,
                                 **{k:row[k] for k in ['complete','joint_valid_months','siconc','sos','tos','native_ice_cells','hydro_distance_km']}))
        selected={
            'modern_all':[r for r in available if r['modern_evidence']=='1'],
            'all_years':available,
        }
        selected['modern_low_ice_mask']=[
            r for r in selected['modern_all'] if len(mask_fractions.get(prefix+r['site_id'],[]))==80
            and np.mean(mask_fractions[prefix+r['site_id']])<.5
        ]
        for region in sorted({r['region'] for r in sites}):
            selected['modern_'+region]=[r for r in selected['modern_all'] if r['region']==region]
            selected['modern_without_'+region]=[r for r in selected['modern_all'] if r['region']!=region]
        for name,subset in selected.items():
            ids=[r['site_id'] for r in subset]
            refs=np.array([[float(c[prefix+s][v]) for v in AXES] for s in ids])
            for key,val in panels.items():
                if len(refs):
                    distances=cdist(val/scale, refs/scale)
                    newdist=distances.min(axis=1)
                    if name=='all_years':
                        for s,d in zip(ids,distances.T):
                            idx=int(d.argmin())
                            extra.append(dict(geometry=geom,site_id=s,model=key[0],experiment=key[1],
                                              period=key[2],closest_target_tile=tiles[idx],min_distance=float(d[idx])))
                else:
                    newdist=np.full(len(val),np.inf)
                for q in [r for r in original['analogue_scenarios'] if r['species']=='GEPE' and r['metric']=='euclidean3']:
                    threshold=q['threshold']; old=olds[key]<=threshold+1e-12
                    if q['quantile']==.9:
                        data_key=key[1:] if key[0]!='observed' else ('ssp245','2041-2060')
                        field=key[0] if key[0]!='observed' else 'baseline_analogue'
                        np.testing.assert_array_equal(old,[int(original_masks[t,*data_key][field]) for t in tiles])
                    ext=newdist<=threshold+1e-12
                    new=old|ext
                    row=dict(geometry=geom,reference_set=name,external_complete=len(ids),quantile=q['quantile'],
                             model=key[0],experiment=key[1],period=key[2],threshold=threshold,external_min_distance=float(newdist.min()) if len(ids) else None,
                             old_tiles=int(old.sum()),expanded_tiles=int(new.sum()),external_match_tiles=int(ext.sum()),
                             added_tiles=int((ext & ~old).sum()),added_km2=float(area[ext & ~old].sum()/1e6),
                             old_pct=float(100*area[old].sum()/area_total),expanded_pct=float(100*area[new].sum()/area_total))
                    summary.append(row)
                    if geom=='colony' and name=='modern_all' and q['quantile']==.9 and len(ids):
                        closest=distances.argmin(axis=1)
                        for i,t in enumerate(tiles):
                            primary_tiles.append(dict(tile=t,original_GEPE_reference=int(labels[i]),rock_pixels=frame[t]['rock_pixels'],
                                block=frame[t]['block'],lat=frame[t]['lat'],
                                lon=frame[t]['lon'],rock_area_m2=area[i],model=key[0],experiment=key[1],
                                period=key[2],siconc=val[i,0],sos=val[i,1],tos=val[i,2],
                                nearest_external_site=ids[closest[i]],external_distance=newdist[i],
                                original_distance=olds[key][i],original_match=int(old[i]),
                                expanded_match=int(new[i]),newly_added=int(ext[i] and not old[i])))
    assert len(primary_tiles)==13*len(tiles)
    write_csv(out/'primary_tiles.csv',primary_tiles)
    write_csv(out/'scenario_area.csv',summary)
    if extra: write_csv(out/'site_minima.csv',extra)
    write_csv(out/'site_support.csv',siteinfo)
    report={'status':'EXECUTED_REFERENCE_GEOGRAPHY_SENSITIVITY','input_archive_sha256':PINS,
            'area_km2':float(area_total/1e6),'tiles':len(tiles),'Antarctic_reference_tiles':int(sum(labels)),
            'sigma':scale.tolist(),'bridge_abs_errors':bridge,'primary':[v for v in summary if v['quantile']==.9 and v['reference_set']=='modern_all' and v['geometry']=='colony']}
    (out/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['geometry','analyze'])
    p.add_argument('sites',type=Path)
    p.add_argument('input_dir',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--climate',type=Path)
    a=p.parse_args()
    sites=rows(a.sites.read_text(encoding='utf-8-sig'))
    if a.action=='geometry':
        geometry(sites,a.input_dir,a.output)
    else:
        if not a.climate: p.error('analyze requires --climate')
        analyze(sites,a.input_dir,a.climate,a.output)


if __name__=='__main__':
    main()
