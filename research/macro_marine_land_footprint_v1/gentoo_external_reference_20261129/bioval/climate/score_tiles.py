"""Leave-block-out climate similarity in 1,401 fixed Antarctic coastal tiles.

Only a four-column training file ending in 2014 supplies biological labels to
the primary predictor. Physical climatologies (1995–2014, Aug–Nov) and scales
are held fixed. The modern controls are separate predictors for 2024+ targets.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import zipfile
from pathlib import Path

import numpy as np
from pyproj import Transformer
from scipy.spatial.distance import cdist

VAR = ('siconc','sos','tos')
PINS = {'frame':'13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060',
        'future':'bac958ee1c96168e730a1f5c23c13614da6d3da322d04ee29ee504d857466e94',
        'hydro':'b52f0f5f534690fc26b3dd95b8a9db14d840c462362040c3939ba6d06f8d013f'}


def csvfile(path):
    with path.open(newline='',encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def archive(path, name, member):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==PINS[name]
    with zipfile.ZipFile(path) as z:
        return list(csv.DictReader(io.StringIO(z.read(member).decode('utf-8-sig'))))


def write(path, rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)


def climate(r):
    return tuple(float(r[v]) for v in VAR)


def native_cell(r):
    return int(r['wet_y']),int(r['wet_x'])


def run(args):
    out=args.output
    out.mkdir(exist_ok=True,parents=True)
    fg=archive(args.frame,'frame','opportunity_tiles.csv')
    terrain={int(r['tile']):r for r in fg if r['band_km']=='5'}
    fg=archive(args.future,'future','primary_tile_scenarios.csv')
    # Twelve replicated historical vectors per tile (four scenarios × three
    # GCMs). Read only the pre-period columns and verify equality of replicas.
    obs={}
    copies={}
    for r in fg:
        k=int(r['tile'])
        datum=tuple(float(r[v+'_observed']) for v in VAR)
        if k in obs:
            assert obs[k]==datum
        obs[k]=datum
        copies[k]=copies.get(k,0)+1
    assert len(obs)==1401 and set(copies.values())=={12}
    hydro={int(r['tile']):native_cell(r) for r in archive(args.hydro,'hydro','hydro_tiles.csv')
           if r['wet_y']!='' and r['wet_x']!=''}
    keys=sorted(obs)
    blocks={k:terrain[k]['block'] for k in keys}
    weights=np.array([float(terrain[k]['rock_pixels']) for k in keys])
    all_x=np.array([obs[k] for k in keys])
    mean=np.average(all_x,axis=0,weights=weights)
    scale=np.sqrt(np.average((all_x-mean)**2,axis=0,weights=weights))
    assert np.min(scale)>0 and np.isfinite(all_x).all() and set(keys)<=set(hydro)
    train=csvfile(args.training)
    assert set(train[0])=={'site_id','tile','block','season'}
    assert len({(r['site_id'],r['season']) for r in train})==len(train)
    assert all(1995<=int(r['season'])<=2014 and blocks[int(r['tile'])]==r['block'] for r in train)

    def antarctic(ids,source):
        return [dict(site_id='tile_'+str(k),block=blocks[k],wet=hydro[k],x=obs[k],source=source)
                for k in sorted(ids)]
    old_ant=antarctic({int(r['tile']) for r in train},'pre2015_MAPPPD')
    mod_ant=antarctic({k for k in keys if terrain[k]['recorded_GEPE']=='1'},'modern_MAPPPD')
    trans=Transformer.from_crs(4326,3031,always_xy=True)
    def external(r,source):
        x,y=trans.transform(float(r['lon']),float(r['lat']))
        return dict(site_id=r['site_id'],block=f'{math.floor(x/250000)}:{math.floor(y/250000)}',
                    wet=native_cell(r),x=climate(r),source=source)
    earlyrows=csvfile(args.ssi)
    assert len(earlyrows)==6 and all(int(r['year'])==2011 and int(r['joint_valid_months'])==80 for r in earlyrows)
    ssi=[external(r,'2011_South_Sandwich') for r in earlyrows]
    dated=csvfile(args.external_pre2015)
    assert all(int(r['year'])<=2014 and int(r['joint_valid_months'])==80 for r in dated)
    assert len({r['site_id'] for r in dated})==len(dated)
    extended=[external(r,'dated_external_pre2015') for r in dated]
    assert {r['site_id'] for r in ssi}<={r['site_id'] for r in extended}
    roster={r['site_id']:r for r in csvfile(args.modern_roster)}
    fullclim=csvfile(args.modern_climate)
    modern=[external(r,'2017_2023_external') for r in fullclim
            if r['site_id'] in roster and roster[r['site_id']]['geometry']=='colony'
            and roster[r['site_id']]['modern']=='1' and r['complete']=='1' and int(r['joint_valid_months'])==80]
    refs={'pre2015_expanded':old_ant+extended,'pre2015_ssi':old_ant+ssi,'pre2015_antarctic':old_ant,
          'modern_antarctic':mod_ant,'modern_expanded':mod_ant+modern}
    assert all(e['source'] in ('pre2015_MAPPPD','2011_South_Sandwich','dated_external_pre2015') for k in ['pre2015_expanded','pre2015_antarctic'] for e in refs[k])

    rows=[];folds=[];members=[]
    for regime,ref in refs.items():
        for b in sorted(set(blocks.values())):
            held=[k for k in keys if blocks[k]==b]
            cells={hydro[k] for k in held}
            vectors={obs[k] for k in held}
            # One training set per entire held block. Exclude not only names and
            # same-block references, but wet-cell/climate replicas crossing edges.
            kept=[r for r in ref if r['block']!=b and r['wet'] not in cells and r['x'] not in vectors]
            unique=np.unique([r['x'] for r in kept],axis=0)
            assert len(unique)>0
            assert not (cells & {r['wet'] for r in kept}) and not (vectors & {r['x'] for r in kept})
            assert all(r['block']!=b for r in kept)
            if regime.startswith('pre2015'):
                assert not ({'2017_2023_external','modern_MAPPPD'} & {r['source'] for r in kept})
            z=np.array([obs[k] for k in held])/scale
            ref_z=unique/scale
            d3=cdist(z,ref_z).min(axis=1)
            d1=cdist(z[:,:1],ref_z[:,:1]).min(axis=1)
            nblocks=len({r['block'] for r in kept})
            fold=dict(reference=regime,block=b,evaluated_tiles=len(held),training_reference_rows=len(kept),
                      training_unique_vectors=len(unique),training_blocks=nblocks,
                      training_antarctic_tiles=sum(r['site_id'].startswith('tile_') for r in kept),
                      minimum_evaluation_season=2015 if regime.startswith('pre2015') else 2024)
            folds.append(dict(**fold,removed_by_block=sum(r['block']==b for r in ref),
                              removed_shared_cells_after_block=sum(r['block']!=b and r['wet'] in cells for r in ref),
                              removed_equal_vector_after_both=sum(r['block']!=b and r['wet'] not in cells and r['x'] in vectors for r in ref)))
            members.extend(dict(reference=regime,held_block=b,training_id=r['site_id'],
                                training_block=r['block'],training_wet_y=r['wet'][0],training_wet_x=r['wet'][1],
                                source=r['source']) for r in kept)
            for k,dd1,dd3 in zip(held,d1,d3):
                assert dd3>=dd1-1e-12
                rows.append(dict(**fold,tile=k,score_sic=-dd1,score_joint=-dd3,sic=obs[k][0],
                                 sss=obs[k][1],sst=obs[k][2],wet_y=hydro[k][0],wet_x=hydro[k][1]))
    assert len(rows)==1401*len(refs) and len({(r['tile'],r['reference']) for r in rows})==len(rows)
    write(out/'tile_scores.csv',rows);write(out/'folds.csv',folds);write(out/'fold_members.csv',members)
    qa={'frame_tiles':len(keys),'blocks':len(set(blocks.values())),
        'baseline':'1995–2014, Aug–Nov; SIC within 100 km, nearest GLORYS surface wet cell for SSS and SST.',
        'pre2015_training_seasons':[min(int(r['season']) for r in train),max(int(r['season']) for r in train)],
        'pre2015_sites':len({r['site_id'] for r in train}),'pre2015_site_seasons':len(train),
        'pre2015_antarctic_tiles':len(old_ant),'2011_external_localities':len(ssi),
        '2011_external_wet_cells':len({r['wet'] for r in ssi}),'modern_external_records':len(modern),
        'pre2015_external_rows':len(dated),'pre2015_external_unique_vectors':len({r['x'] for r in extended}),
        'pre2015_external_years':[min(int(r['year']) for r in dated),max(int(r['year']) for r in dated)],
        'pre2015_external_regions':sorted({r['region'] for r in dated}),
        'weight':'Availability rock-hit pixels for physical climatology SD, equal weight per distinct vector for nearest distance.',
        'scales_sic_pct_sss_sst_c':list(scale),'zero_cross_block_native_or_vector_overlaps_verified':True,
        'warnings':'Climatologies are static. Nearby tiles may share OSI satellite pixels within 100 km. Modern scores may only be joined to 2024+ outcomes and do not constitute a prospective forecast.',
        'artifact_sha256':PINS,'training_file_sha256':hashlib.sha256(args.training.read_bytes()).hexdigest(),
        'score_sha256':hashlib.sha256((out/'tile_scores.csv').read_bytes()).hexdigest(),
        'reference_input_sha256':{str(p.name):hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.ssi,args.external_pre2015,args.modern_climate,args.modern_roster)},
        'support':{}}
    for k in refs:
        rr=[r for r in folds if r['reference']==k]
        qa['support'][k]={n:[min(r[n] for r in rr),max(r[n] for r in rr)] for n in ['training_reference_rows','training_unique_vectors','training_antarctic_tiles','training_blocks']}
    (out/'qa.json').write_text(json.dumps(qa,indent=2)+'\n')
    print(json.dumps(qa['support']))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('frame','future','hydro','training','ssi','external-pre2015','modern-roster','modern-climate','output'):
        p.add_argument('--'+n,type=Path,required=True)
    run(p.parse_args())
