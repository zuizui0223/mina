"""Replay every V32 gentoo analogue estimate, then append observed climate vectors.

Input sites CSV must contain site_id, region, siconc (percentage points), sos
(practical salinity), tos (degrees C). The caller supplies only eligible sites.
All Antarctic tile labels, tolerances, weather vectors and denominators stay fixed.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
from scipy.spatial import cKDTree


PINS = {
    'analogue': '2b3066535396dd9c5b8d813a7a7870873ee0a885cab1ae5ffdbed02617105dd7',
    'frame': '13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060',
    'future': 'bac958ee1c96168e730a1f5c23c13614da6d3da322d04ee29ee504d857466e94',
}
VARIABLES = ('siconc', 'sos', 'tos')


def load_archives(directory):
    archives = {}
    for name, digest in PINS.items():
        data = (directory / (name + '.zip')).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest, name
        archives[name] = zipfile.ZipFile(io.BytesIO(data))
    return archives


def read_rows(archive, name):
    return list(csv.DictReader(io.StringIO(archive.read(name).decode('utf-8-sig'))))


def project(vectors, metric, scales):
    z = (vectors - scales['mean']) / scales['sd']
    if metric == 'sic_only':
        return z[:, :1]
    if metric == 'whitened':
        values, vectors = np.linalg.eigh(scales['correlation'])
        return z @ ((vectors / np.sqrt(values)) @ vectors.T)
    assert metric == 'euclidean3'
    return z


def fraction(mask, weight, frame):
    return weight[mask & frame].sum() / weight[frame].sum()


def run(args):
    archives = load_archives(args.artifacts)
    published = json.loads(archives['analogue'].read('result.json'))
    scales = {k: np.asarray(v) for k, v in published['standardization'].items()}
    future_rows = read_rows(archives['future'], 'primary_tile_scenarios.csv')
    keys = sorted({int(r['tile']) for r in future_rows})
    index = {(int(r['tile']), r['model'], r['experiment'], r['period']): r for r in future_rows}
    models = sorted({r['model'] for r in future_rows})
    scenarios = sorted({(r['experiment'], r['period']) for r in future_rows})
    assert len(future_rows) == len(index) == len(keys) * len(models) * len(scenarios)
    fr = {int(r['tile']):r for r in read_rows(archives['frame'], 'opportunity_tiles.csv') if r['band_km'] == '5'}
    reference = np.array([int(fr[k]['recorded_GEPE']) == 1 for k in keys])
    assert (len(keys), reference.sum()) == (1401, 37)
    baseline_rows = [index[k,models[0],*scenarios[0]] for k in keys]
    def matrix(rows, field):
        return np.array([[float(r[var + '_' + field]) for var in VARIABLES] for r in rows])
    base = matrix(baseline_rows, 'observed')
    weight = np.array([float(r['rock_area_m2']) for r in baseline_rows])
    assert abs(weight.sum()/1e6 - published['area_km2']) < 1e-8
    climate = {}
    frames = {s: {'full':np.ones(len(keys), dtype=bool)} for s in scenarios}
    for s in scenarios:
        keep = np.ones(len(keys), dtype=bool)
        for model in models:
            rr = [index[k,model,*s] for k in keys]
            climate[model,*s] = matrix(rr, 'conditional')
            keep &= np.array([r['SIC_clipped']=='0' for r in rr])
            assert np.array_equal(base, matrix(rr,'observed'))
            assert np.array_equal(weight, [float(r['rock_area_m2']) for r in rr])
        frames[s]['common_unclipped'] = keep
    rows = []
    if args.sites:
        with args.sites.open(encoding='utf-8-sig') as f:
            rows = list(csv.DictReader(f))
        assert rows and len({r['site_id'] for r in rows}) == len(rows)
    regions = sorted({r['region'] for r in rows})
    groups = {'antarctic':[]}
    if rows:
        groups['expanded'] = rows
    for omit in regions:
        groups['omit ' + omit] = [r for r in rows if r['region'] != omit]
    output = []
    reproduction_error = []
    audited = {}
    metrics = ['sic_only'] if args.sic_only else ['euclidean3', 'sic_only', 'whitened']
    for panel in published['analogue_scenarios']:
        if panel['species'] != 'GEPE' or panel['metric'] not in metrics:
            continue
        metric = panel['metric']
        threshold = panel['threshold']
        x0 = project(base, metric, scales)
        xf = {k: project(v, metric, scales) for k,v in climate.items()}
        for label, members in groups.items():
            refs = x0[reference]
            if members:
                if metric == 'sic_only':
                    sic = np.array([float(r['siconc']) for r in members])
                    assert np.isfinite(sic).all() and np.all((sic>=0) & (sic<=100))
                    z_added = ((sic-scales['mean'][0])/scales['sd'][0]).reshape(-1,1)
                else:
                    added = np.array([[float(r[v]) for v in VARIABLES] for r in members])
                    assert np.isfinite(added).all() and np.all((added[:,0]>=0) & (added[:,0]<=100))
                    z_added = project(added,metric,scales)
                refs = np.concatenate((refs,z_added))
            tree = cKDTree(refs)
            base_analog = tree.query(x0)[0] <= threshold + 1e-12
            for orig in panel['scenarios']:
                s = (orig['experiment'],orig['period'])
                for model in models:
                    future_analog = tree.query(xf[model,*s])[0] <= threshold + 1e-12
                    for mask_name, mask in frames[s].items():
                        b = fraction(base_analog,weight,mask)
                        f = fraction(future_analog,weight,mask)
                        ix = (metric,panel['quantile'],*s,model,mask_name)
                        if label == 'antarctic':
                            p = orig[mask_name]
                            reproduction_error.extend((abs(b-p['baseline']['rock_area_fraction']),
                                                       abs(f-p['models'][model]['future']['rock_area_fraction'])))
                            audited[ix] = b, f
                        b0, f0 = audited[ix]
                        assert b>=b0-1e-12 and f>=f0-1e-12
                        output.append(dict(reference=label,external_sites=len(members),metric=metric,
                                           quantile=panel['quantile'],threshold=threshold,experiment=s[0],
                                           period=s[1],model=model,mask=mask_name,tiles=int(mask.sum()),
                                           area_km2=weight[mask].sum()/1e6,baseline_pct=b*100,
                                           future_pct=f*100,change_pp=(f-b)*100,
                                           baseline_added_pp=(b-b0)*100,future_added_pp=(f-f0)*100,
                                           direction=np.sign(f-b)))
    assert max(reproduction_error)<1e-10
    args.output.mkdir(parents=True,exist_ok=True)
    with (args.output / 'reference_replay.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=output[0]);w.writeheader();w.writerows(output)
    report = dict(source_sha256=PINS, metrics=metrics,
                  source_fraction_checks=len(reproduction_error),max_abs_reproduction_error=max(reproduction_error),
                  tiles=len(keys),antarctic_refs=int(reference.sum()),area_km2=weight.sum()/1e6,
                  extra_sites=len(rows),extra_regions=regions,
                  sites_csv_sha256=hashlib.sha256(args.sites.read_bytes()).hexdigest() if args.sites else None,
                  rows=len(output))
    (args.output / 'qa.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifacts',required=True,type=Path)
    parser.add_argument('--sites',type=Path)
    parser.add_argument('--sic-only',action='store_true',help='Score only the observed sea-ice variable.')
    parser.add_argument('--output',required=True,type=Path)
    run(parser.parse_args())
