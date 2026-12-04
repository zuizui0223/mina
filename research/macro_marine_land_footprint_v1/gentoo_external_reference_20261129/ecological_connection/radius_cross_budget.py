"""Exploratory cross-budget comparison of previously calculated physical analogues.
Usage: python radius_cross_budget.py REVIEW.zip SHARD0.zip SHARD1.zip SHARD2.zip OUTDIR
No new climate-field fit or cross-scenario query-identity claims.
"""
import hashlib, itertools, json, sys, zipfile
from pathlib import Path
import pandas as pd
import numpy as np

PINS = ['f8a2640a42ed086c905ee1174f98fe63e06daa3a827295651037dc095f6ee471',
        'e432a5acf57042ff26f912831b1de4208aed5c7f8cc01227381af5f3a212f07e',
        'bd65fa9f8e3b66697fa884d606d93b5560cbc9e5668ee2e9ae7add4b53bff96a',
        '53d27d080967c667941e85f996c25b877fa267b9c8f914d6745906703ea58709']
RADII = [100, 300, 1000]
COLS = ['availability', 'a300', 'a1000']
G = ['cohort','region','period','multiplier','scenario']
K = G + ['model','institution']
EPS = 1e-12

def verified(path, pin):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == pin
    z=zipfile.ZipFile(path)
    assert z.testzip() is None
    for line in z.read('SHA256SUMS').decode().splitlines():
        h,n=line.split(maxsplit=1)
        assert hashlib.sha256(z.read(n.strip().removeprefix('./'))).hexdigest()==h, n
    return z

def read(z, name):
    return pd.read_csv(z.open(name))

def summarize(frame, weight, support):
    unit = 'institution' if weight=='tile_institution' else 'model'
    group = [k for k in G if k!='scenario']
    idx = group+[unit]
    assert not frame.duplicated(idx+['scenario']).any()
    lo=frame[frame.scenario=='ssp245'].set_index(idx)[COLS].sort_index()
    hi=frame[frame.scenario=='ssp585'].set_index(idx)[COLS].sort_index()
    assert lo.index.equals(hi.index)
    rows=[]
    for i,j in itertools.combinations_with_replacement(range(3),2):
        d=pd.DataFrame({'moderate':lo[COLS[i]],'high':hi[COLS[j]]})
        d['delta']=d.high-d.moderate
        for lab,x in d.groupby(level=group):
            neg=int((x.delta<-EPS).sum()); pos=int((x.delta>EPS).sum())
            cohort,region,*_=lab
            rows.append(dict(zip(group,lab),weight=weight,moderate_radius_km=RADII[i],high_radius_km=RADII[j],
                moderate_mean=x.moderate.mean(),high_mean=x.high.mean(),delta_pp=100*x.delta.mean(),
                negative=neg,positive=pos,tied=len(x)-neg-pos,n_units=len(x),support=support[(cohort,region)]))
    return rows

def main(paths,out):
    z,*shards=[verified(p,h) for p,h in zip(paths,PINS,strict=True)]
    d=read(z,'aggregate_replay/regional/region_model.csv')
    b=pd.concat([read(s,'region_block.csv') for s in shards],ignore_index=True)
    m=pd.concat([read(s,'region_model.csv') for s in shards],ignore_index=True)
    assert not d.duplicated(K).any() and not m.duplicated(K).any() and not b.duplicated(K+['block']).any()
    assert d.model.nunique()==27 and d.institution.nunique()==16
    replay=d[K+COLS].merge(m[K+COLS],on=K,validate='one_to_one',suffixes=('_agg','_shard'))
    assert len(replay)==len(d)==len(m)
    err=max((replay[c+'_agg']-replay[c+'_shard']).abs().max() for c in COLS)
    assert err<1e-10
    for t in [d,b]:
        assert np.isfinite(t[COLS]).all().all()
        assert ((t[COLS]>=-EPS)&(t[COLS]<=1+EPS)).all().all()
        assert (t.availability<=t.a300+EPS).all() and (t.a300<=t.a1000+EPS).all()
    cov=read(z,'aggregate_replay/regional/region_support.csv')
    support={(cohort,r.region):getattr(r,cohort+'_status') for r in cov.itertuples() for cohort in ['all','recorded']}
    frames={'tile_model':d[K+COLS], 'block_model':b.groupby(K,as_index=False)[COLS].mean(),
            'tile_institution':d.groupby(G+['institution'],as_index=False)[COLS].mean()}
    old=read(z,'aggregate_replay/regional/region_summary.csv')
    errors=[]
    for w,t in frames.items():
        x=t.groupby(G,as_index=False)[['availability','a1000']].mean().merge(old[old.weight==w],on=G,validate='one_to_one',suffixes=('_new','_old'))
        assert len(x)==len(old[old.weight==w])
        errors.extend((x[c+'_new']-x[c+'_old']).abs().max() for c in ['availability','a1000'])
    assert max(errors)<1e-10
    rows=[]
    for w,t in frames.items(): rows+=summarize(t,w,support)
    reg=pd.DataFrame(rows)
    assert len(reg)==864 and reg.n_units.isin([16,27]).all()
    f=read(z,'aggregate_replay/radius/full/model_transitions.csv')
    f=f[f.group.isin(['all','recorded'])].rename(columns={'group':'cohort'}).copy(); f['region']='Antarctic_coast'
    full=[]
    sp={(c,'Antarctic_coast'):'FULL_COHORT' for c in ['all','recorded']}
    for w,t in f.groupby('weighting'):
        stack=[]
        for sc,suffix in [('ssp245','lo'),('ssp585','hi')]:
            x=t[['cohort','region','period','multiplier','model','institution','a100_'+suffix,'a300_'+suffix,'wide_'+suffix]].copy()
            x=x.rename(columns=dict(zip(['a100_'+suffix,'a300_'+suffix,'wide_'+suffix],COLS)));x['scenario']=sc;stack.append(x)
        v=pd.concat(stack,ignore_index=True)
        full+=summarize(v,{'tile_equal':'tile_model','block_equal':'block_model'}[w],sp)
        if w=='tile_equal': full+=summarize(v.groupby(G+['institution'],as_index=False)[COLS].mean(),'tile_institution',sp)
    full=pd.DataFrame(full);assert len(full)==216
    out.mkdir(parents=True,exist_ok=True)
    reg.to_csv(out/'regional_cross_budget.csv',index=False,float_format='%.12g')
    full.to_csv(out/'full_coast_cross_budget.csv',index=False,float_format='%.12g')
    cov.to_csv(out/'regional_support.csv',index=False)
    receipt={'status':'EXECUTED_EXPLORATORY_AGGREGATE','source_sha256':PINS,'region_rows':len(reg),'full_rows':len(full),
        'max_region_shard_replay_error':float(err),'max_weighted_endpoint_replay_error':float(max(errors)),
        'radii_km':RADII,'comparison':'A585(R_high) - A245(R_moderate), for all R_high >= R_moderate',
        'limits':'Availability fractions, not same-query cross-budget replacement or animal accessibility; no independent model-field rerun; limited/absent regions retained in support table.'}
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main([Path(p) for p in sys.argv[1:5]],Path(sys.argv[5]))
