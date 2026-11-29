"""Exact 3-variable Shapley accounting with a fixed Antarctic or expanded reference.

For a subset of climate layers, turn on only those model anomalies and score
all variables against the same 3D reference. Exact Shapley values distribute
the net area change over all six anomaly orders. These hybrid fields quantify
sensitivity of the classifier rather than realized climate trajectories.
"""
import argparse
import csv
import hashlib
import itertools
import json
import zipfile
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from replay_reference import VARIABLES, load_archives, project, read_rows

PUBLISHED_SHA = '8ff99c0054fe84496b8b7366d1eea2164a6858fe6269a8d4bb90b2ca4d4e3df2'


def save(path, rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)


def assemble(roster, environmental):
    with roster.open() as f:
        sites=list(csv.DictReader(f))
    with environmental.open() as f:
        climate={r['site_id']:r for r in csv.DictReader(f)}
    selected=[]
    for s in sites:
        if s['modern']!='1' or s['geometry']!='colony':
            continue
        r=climate[s['site_id']]
        if r['complete']=='1' and r['joint_valid_months']=='80':
            selected.append(dict(site_id=s['site_id'],region=s['region'],**{v:r[v] for v in VARIABLES}))
    return selected


def run(args):
    args.output.mkdir(exist_ok=True,parents=True)
    base_archive = load_archives(args.inputs)
    old=json.loads(base_archive['analogue'].read('result.json'))
    scales={k:np.array(v) for k,v in old['standardization'].items()}
    filename=args.inputs/'factorial.zip'
    assert hashlib.sha256(filename.read_bytes()).hexdigest()==PUBLISHED_SHA
    with zipfile.ZipFile(filename) as frozen:
        records=[r for r in read_rows(frozen,'contributions.csv') if r['weight']=='rock_area' and r['species']=='GEPE']
        original={(r['metric'],float(r['quantile']),r['experiment'],r['period'],r['model'],r['support']):r for r in records}
        raw=[r for r in read_rows(frozen,'factorial.csv') if r['weight']=='rock_area' and r['species']=='GEPE']
        original_fraction={(r['metric'],float(r['quantile']),r['experiment'],r['period'],r['model'],r['support'],int(r['subset_mask'])):float(r['analogue_fraction']) for r in raw}

    future_rows=read_rows(base_archive['future'],'primary_tile_scenarios.csv')
    index={(int(r['tile']),r['experiment'],r['period'],r['model']):r for r in future_rows}
    keys=sorted({k[0] for k in index})
    scenarios=sorted({k[1:3] for k in index})
    models=sorted({k[-1] for k in index})
    sample=[index[k,*scenarios[0],models[0]] for k in keys]
    def matrix(rows,suffix):
        return np.array([[float(r[v+'_'+suffix]) for v in VARIABLES] for r in rows])
    baseline=matrix(sample,'observed')
    areas=np.array([float(r['rock_area_m2']) for r in sample])
    frame=read_rows(base_archive['frame'],'opportunity_tiles.csv')
    gentoo={int(r['tile']) for r in frame if r['band_km']=='5' and r['recorded_GEPE']=='1'}
    Antarctic = baseline[np.array([k in gentoo for k in keys])]
    assert len(Antarctic)==37 and len(keys)==1401
    sites=assemble(args.roster,args.environment)
    assert len(set(r['site_id'] for r in sites))==len(sites)
    save(args.output/'modern_climate.csv',sites)
    extra=np.unique(np.array([[float(r[v]) for v in VARIABLES] for r in sites]),axis=0)
    refsets={'antarctic':Antarctic,'expanded':np.unique(np.concatenate((Antarctic,extra)),axis=0)}
    masks={}
    fields={}
    for experiment,period in scenarios:
        unclipped=np.ones(len(keys),bool)
        for model in models:
            rows=[index[k,experiment,period,model] for k in keys]
            delta=matrix(rows,'native_delta')
            full=baseline+delta
            checked=(full[:,0]<0) | (full[:,0]>100)
            assert np.array_equal(checked,np.array([r['SIC_clipped']=='1' for r in rows]))
            unclipped &= ~checked
            fields[experiment,period,model]=[]
            for b in range(8):
                on=np.array([bool(b & 1<<i) for i in range(3)])
                v=baseline+delta*on
                v[:,0]=np.clip(v[:,0],0,100)
                fields[experiment,period,model].append(v)
        masks[experiment,period]={'full':np.ones(len(keys),bool),'common_unclipped':unclipped}

    summary=[]
    factors=[]
    error=[]
    permutations=list(itertools.permutations(range(3)))
    for q in old['analogue_scenarios']:
        if q['species']!='GEPE' or q['metric'] not in ('euclidean3','whitened'):
            continue
        metric,quantile,threshold=(q[v] for v in ('metric','quantile','threshold'))
        for scope,refs in refsets.items():
            tree=cKDTree(project(refs,metric,scales))
            for (experiment,period,model),cubes in fields.items():
                flag=np.array([tree.query(project(c,metric,scales))[0] <= threshold+1e-12 for c in cubes])
                for domain,mask in masks[experiment,period].items():
                    values=100*np.average(flag[:,mask],weights=areas[mask],axis=1)
                    phi=np.zeros(3)
                    for order in permutations:
                        b=0
                        for i in order:
                            nxt=b|1<<i
                            phi[i]+=(values[nxt]-values[b])/len(permutations)
                            b=nxt
                    change=values[7]-values[0]
                    assert abs(phi.sum()-change)<1e-10
                    ix=(metric,quantile,experiment,period,model,domain)
                    if scope=='antarctic':
                        ref=original[ix]
                        error.extend(abs(phi[j]/100-float(ref['phi_'+n])) for j,n in enumerate(['SIC','SSS','SST']))
                        error.extend(abs(v/100-original_fraction[ix+(b,)]) for b,v in enumerate(values))
                    labels=dict(scope=scope,metric=metric,quantile=quantile,experiment=experiment,
                                period=period,model=model,domain=domain)
                    summary.append(dict(**labels,threshold=threshold,baseline_pct=values[0],future_pct=values[7],
                                        change_pp=change,SIC_pp=phi[0],SSS_pp=phi[1],SST_pp=phi[2],
                                        SST_percent_of_net=100*phi[2]/change if abs(change)>1e-12 else None))
                    factors.extend(dict(**labels,subset_mask=b,analogue_pct=v) for b,v in enumerate(values))
    assert len(error)==len(original)*11 and max(error)<1e-11
    save(args.output/'factorial.csv',factors);save(args.output/'attribution.csv',summary)
    qa={'modern_complete_sites':len(sites),'regions':sorted({r['region'] for r in sites}),
        'unique_added_climate_vectors':len(extra),'V33_sha256':PUBLISHED_SHA,
        'reference_coverage_sha256':hashlib.sha256(args.environment.read_bytes()).hexdigest(),
        'reference_roster_sha256':hashlib.sha256(args.roster.read_bytes()).hexdigest(),
        'v33_fraction_and_shapley_checks':len(error),'max_abs_v33_difference_fraction_units':max(error)}
    (args.output/'qa.json').write_text(json.dumps(qa,indent=2)+'\n')
    print(json.dumps(qa))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('roster','environment','inputs','output'):
        p.add_argument('--'+n,type=Path,required=True)
    run(p.parse_args())
