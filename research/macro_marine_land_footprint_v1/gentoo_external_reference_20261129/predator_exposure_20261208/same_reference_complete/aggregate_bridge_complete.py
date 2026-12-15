"""Aggregate every fixed bridge setting; conditional quantities are ratios of masses."""
from pathlib import Path
import argparse
import hashlib
import json
import platform
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
TILE_ID = ['model','tile','block','radius','ref','depth_m','scenario','method','scale']
KEY = ['radius','ref','scenario','method','scale']
EPS = 1e-10
RATIOS = [
    ('split_deep_only','split','split_deep_fraction'),
    ('split_recovered','split','split_recovery_fraction'),
    ('absent_recovered','absent','absent_recovery_fraction'),
    ('paired_split','paired','paired_disjoint_fraction'),
    ('paired_split_deep_only','paired','paired_split_deep_fraction'),
    ('paired_split_recovered','paired_split','paired_split_recovery_fraction'),
]
CONTRASTS = ['split','split_deep_only','cap100_loss','paired_disjoint_fraction',
             'paired_split_deep_fraction','paired_split_recovery_fraction']

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def condition(frame):
    out = frame.copy()
    for numerator, denominator, label in RATIOS:
        out[label] = out[numerator].div(out[denominator].where(out[denominator] > 0))
    for col in frame:
        if col.startswith('witness_') and col.endswith('_mass') and col != 'witness_mass':
            out[col.removesuffix('_mass')+'_conditional'] = out[col].div(out.witness_mass.where(out.witness_mass > 0))
    return out

def weighting_panels(frame, metrics):
    yield 'model_equal', frame
    yield 'institution_equal', frame.groupby('institution', as_index=False)[metrics].mean()
    yield 'omit_MRI', frame.loc[frame.model != 'MRI-ESM2-0']

def partitions(frame):
    np.testing.assert_allclose(frame.fixed_match + frame.fixed_loss, 1, atol=1e-12, rtol=0)
    np.testing.assert_allclose(frame.absent + frame.split, frame.fixed_loss, atol=1e-12, rtol=0)
    np.testing.assert_allclose(frame.absent_unrecovered + frame.split_unrecovered,
                               frame.cap100_loss, atol=1e-12, rtol=0)
    for prefix in ['absent','split']:
        parts = [prefix+'_'+x for x in ['unrecovered','deep_only','up_only','both']]
        np.testing.assert_allclose(frame[parts].sum(axis=1), frame[prefix], atol=1e-12, rtol=0)
        np.testing.assert_allclose(frame[prefix+'_recovered'],
                                   frame[prefix]-frame[prefix+'_unrecovered'], atol=1e-12, rtol=0)
    np.testing.assert_allclose(frame.witness_mass, frame.split_deep_only, atol=1e-12, rtol=0)
    for prefix in ['witness_ref_T','witness_g_T']:
        cols = [c for c in frame if c.startswith(prefix) and '_S' in c and c.endswith('_mass')]
        assert len(cols) == 9, cols
        np.testing.assert_allclose(frame[cols].sum(axis=1), frame.witness_mass, atol=1e-12, rtol=0)
    assert (abs(frame.witness_ref_Tzero_Szero_mass) < 1e-12).all()
    np.testing.assert_allclose(frame.witness_T_only_mass + frame.witness_S_only_mass +
                               frame.witness_both_mismatch_mass, frame.witness_mass, atol=1e-12, rtol=0)
    for axis in ['T','S']:
        np.testing.assert_allclose(frame['witness_ref_residual_'+axis+'_mass']+
                                   frame['witness_g_'+axis+'_mass'],
                                   frame['witness_deep_residual_'+axis+'_mass'], atol=1e-11, rtol=0)
    for col in ['paired_split','paired_split_deep_only','paired_split_recovered']:
        assert (frame[col] <= frame.paired+1e-12).all(), col
    no_selection = frame.witness_mass == 0
    witness_columns = [c for c in frame if c.startswith('witness_') and c.endswith('_mass')]
    assert (abs(frame.loc[no_selection,witness_columns]) < 1e-12).all().all()

def compare_old(new, old_path, keys, metrics):
    old = pd.read_csv(old_path).set_index(keys).sort_index()
    selected = new.loc[(new.method == 'annual_sd') & (new.scale == 1)].set_index(keys).sort_index()
    assert selected.index.equals(old.index), str(old_path)
    columns = [c for c in metrics if c in old]
    error = abs(selected[columns].to_numpy()-old[columns].to_numpy())
    np.testing.assert_allclose(selected[columns], old[columns], atol=1e-10, rtol=0, equal_nan=True)
    return {'rows':len(old),'columns':len(columns),'comparisons':int(error.size),
            'max_absolute_error':float(np.nanmax(error)), 'reference_sha256':sha(old_path)}

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, default=HERE)
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--roster', type=Path, default=HERE/'TableS6_CMIP6_model_roster.csv')
    args = p.parse_args(); out = args.output
    paths = sorted((out/'checkpoints').glob('*_tile.csv'))
    assert len(paths) == 13, len(paths)
    d = pd.concat([pd.read_csv(x) for x in paths], ignore_index=True)
    assert len(d) == 15808, len(d)
    assert not d.duplicated(TILE_ID).any()
    assert d.groupby(['model']+KEY).tile.nunique().eq(38).all()
    assert d[['method','scale']].drop_duplicates().sort_values(['method','scale']).to_records(index=False).tolist() == [('absolute',1.0),('annual_sd',0.5),('annual_sd',1.0),('annual_sd',2.0)]
    metrics = [c for c in d if c not in TILE_ID]
    assert all(pd.api.types.is_numeric_dtype(d[c]) for c in metrics)
    partitions(d)
    pairkeys = ['model','tile','radius','ref','method','scale']
    pp = d.pivot(index=pairkeys, columns='scenario', values='paired')
    np.testing.assert_allclose(pp.ssp245, pp.ssp585, atol=1e-12, rtol=0)
    monotonic_checks = 0
    ann = d.loc[d.method == 'annual_sd']
    for endpoint, sign in [('absent',-1),('fixed_loss',-1),('cap100_loss',-1),('paired',1)]:
        z = ann.pivot(index=['model','tile','radius','ref','scenario'], columns='scale', values=endpoint)
        step = np.diff(z[[.5,1.,2.]].to_numpy(), axis=1)*sign
        assert np.all(step >= -1e-12), endpoint
        monotonic_checks += step.size
    for endpoint, sign in [('absent',-1),('fixed_loss',-1),('cap100_loss',-1),('paired',1)]:
        z = d.pivot(index=['model','tile','ref','scenario','method','scale'], columns='radius', values=endpoint)
        step = (z[1000]-z[100])*sign
        assert (step >= -1e-12).all(), endpoint
        monotonic_checks += len(step)
    oldmetrics = [c for c in pd.read_csv(args.baseline/'bridge_tile.csv', nrows=1)
                  if c not in TILE_ID]
    tile_replay = compare_old(d, args.baseline/'bridge_tile.csv',
                             ['model','tile','radius','ref','scenario'], oldmetrics)
    roster = pd.read_csv(args.roster).rename(columns={'source_id':'model','institution_id':'institution'})
    m0 = d.groupby(['model']+KEY, as_index=False)[metrics].mean()
    m0 = m0.merge(roster[['model','institution']], on='model', validate='many_to_one')
    assert len(m0) == 416 and m0.institution.nunique() == 10
    rows = []; units = []
    for setting, z in m0.groupby(KEY, sort=True):
        base = dict(zip(KEY,setting))
        for weight, g in weighting_panels(z, metrics):
            r = dict(base, weight=weight, n_units=len(g))
            r.update(g[metrics].mean().to_dict())
            for endpoint in ['split','split_deep_only','split_unrecovered','paired']:
                r[endpoint+'_units_positive'] = int((g[endpoint] > EPS).sum())
                r[endpoint+'_units_zero'] = int((abs(g[endpoint]) <= EPS).sum())
            r['n_models'] = 12 if weight == 'omit_MRI' else 13
            rows.append(r)
            gc = condition(g)
            if 'model' in gc:
                gc = gc.rename(columns={'model':'unit'})
            else:
                gc = gc.rename(columns={'institution':'unit'})
            for field,value in base.items(): gc[field] = value
            gc['weight'] = weight
            units.append(gc)
    e = condition(pd.DataFrame(rows)); m = condition(m0)
    assert len(e) == 96
    partitions(m); partitions(e)
    replay_metrics = oldmetrics + [x[2] for x in RATIOS]
    model_replay = compare_old(m, args.baseline/'bridge_model.csv',
                              ['model','radius','ref','scenario'], replay_metrics)
    ensemble_replay = compare_old(e.loc[e.weight=='model_equal'], args.baseline/'bridge_ensemble.csv',
                                 ['radius','ref','scenario'], replay_metrics)
    # P-denominator contrasts share the paired cohort. P-and-split denominators
    # can differ between scenarios; their recovery ratios are descriptive only.
    us = pd.concat(units, ignore_index=True)
    uk = ['unit','radius','ref','method','scale','weight']
    h = us.loc[us.scenario=='ssp585'].set_index(uk)
    b = us.loc[us.scenario=='ssp245'].set_index(uk).loc[h.index]
    du = (h[CONTRASTS]-b[CONTRASTS]).reset_index()
    du['comparison'] = 'ssp585_minus_ssp245'
    ek = ['radius','ref','method','scale','weight']
    eh = e.loc[e.scenario=='ssp585'].set_index(ek)
    eb = e.loc[e.scenario=='ssp245'].set_index(ek).loc[eh.index]
    de = (eh[CONTRASTS]-eb[CONTRASTS]).reset_index()
    de['comparison'] = 'ssp585_minus_ssp245'
    for i,row in de.iterrows():
        selected = np.ones(len(du), bool)
        for k in ek: selected &= du[k].eq(row[k]).to_numpy()
        z = du.loc[selected]
        for endpoint in CONTRASTS:
            a = z[endpoint]
            for label,flag in [('positive',a>EPS),('negative',a< -EPS),('tied',abs(a)<=EPS),('undefined',a.isna())]:
                de.loc[i,endpoint+'_'+label] = int(flag.sum())
    # MRI contribution uses the primary model weights, with 0/0 explicitly undefined.
    influence = []
    for setting,z in m0.groupby(KEY,sort=True):
        r = dict(zip(KEY,setting)); total = z.split_deep_only.sum()
        mri = z.loc[z.model=='MRI-ESM2-0','split_deep_only'].iloc[0]
        r.update(mri_share=float(mri/total) if total>0 else np.nan,
                 largest_model=z.loc[z.split_deep_only.idxmax(),'model'] if total>0 else '',
                 largest_model_share=float(z.split_deep_only.max()/total) if total>0 else np.nan,
                 informative_models=int((z.split>EPS).sum()),
                 recovered_models=int((z.split_deep_only>EPS).sum()),
                 zero_split_models=int((abs(z.split)<=EPS).sum()),
                 loo_mean_min=float((total-z.split_deep_only.max())/12),
                 loo_mean_max=float((total-z.split_deep_only.min())/12))
        influence.append(r)
    inf = pd.DataFrame(influence)
    outputs = {
        'bridge_tile.csv.gz': d,
        'bridge_model.csv': m,
        'bridge_summary.csv': e,
        'bridge_scenario_contrast_unit.csv': du,
        'bridge_scenario_contrast_summary.csv': de,
        'bridge_influence.csv': inf,
    }
    for name,frame in outputs.items():
        compression = {'method':'gzip','mtime':0} if name.endswith('.gz') else None
        frame.to_csv(out/name, index=False, float_format='%.17g', compression=compression)
    headline = e.loc[(e.ref=='shallow') & (e.weight=='model_equal'),
        KEY+['paired','split','split_deep_only','split_recovery_fraction','cap100_loss',
             'witness_depth_conditional','witness_depth_offset_conditional',
             'witness_g_T_conditional','witness_g_S_conditional',
             'witness_too_warm_conditional','witness_too_fresh_conditional',
             'split_units_positive','split_deep_only_units_positive']]
    headline.to_csv(out/'TableS11_shallow_complete.csv',index=False,float_format='%.17g')
    receipts = [json.loads(x.read_text()) for x in sorted((out/'checkpoints').glob('*_qa.json'))]
    assert len(receipts) == 13
    qa = {
        'tile_rows':len(d),'model_rows':len(m),'summary_rows':len(e),
        'weightings':['model_equal','institution_equal','omit_MRI'],
        'tile_replay':tile_replay,'model_replay':model_replay,'ensemble_replay':ensemble_replay,
        'monotonic_checks':int(monotonic_checks),'scenario_paired_support_checks':len(pp),
        'scoring_receipts':receipts,
        'aggregation_code_sha256':sha(Path(__file__)),
        'design_sha256':sha(out/'DESIGN.md'),
        'roster_sha256':sha(args.roster),
        'software':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__},
        'output_sha256':{name:sha(out/name) for name in list(outputs)+['TableS11_shallow_complete.csv']},
    }
    (out/'aggregation_qa.json').write_text(json.dumps(qa,indent=2)+'\n')
    print(headline.to_string(index=False, float_format=lambda x:f'{x:.6f}'))
    print(json.dumps({k:v for k,v in qa.items() if k not in ['scoring_receipts','output_sha256']},indent=2))

if __name__ == '__main__': main()
