"""Bounded post-result reviewer influence audit of the pinned v0.5 source package.
Usage: python review_influence.py SOURCE.zip OUTPUT_DIRECTORY
No new CMIP6 or biological outcome fit.
"""
from pathlib import Path
import hashlib,sys,zipfile
import pandas as pd
import numpy as np
PIN='6be004ea26f81f87cd0c39bbfc0e1ecb783a619d2669539e28b0ddb8c5d146e4'
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
assert hashlib.sha256(p.read_bytes()).hexdigest()==PIN
with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    for line in z.read('SHA256SUMS').decode().splitlines():
        h,n=line.split(maxsplit=1);assert hashlib.sha256(z.read(n.strip().removeprefix('./'))).hexdigest()==h,n
    m=pd.read_csv(z.open('aggregate_replay/signed_patterns/pattern_model.csv'))
    b=pd.read_csv(z.open('aggregate_replay/signed_patterns/pattern_block.csv'))
    c=pd.read_csv(z.open('aggregate_replay/signed_patterns/pattern_comparison.csv'))
q='cohort=="recorded" and period=="2081-2100" and multiplier==1'
m=m.query(q).copy();b=b.query(q).copy();c=c.query(q+' and scenario=="ssp585" and weight=="tile_model" and support_status=="DESCRIPTIVE_SUPPORT"').copy()
assert len(c)==5 and m.model.nunique()==27 and m.institution.nunique()==16 and len(m)==108 and len(b)==432
patterns=sorted(c.pattern)
assert set(patterns)=={'sst_upper','sss_lower','sst_upper__sss_lower','sic_lower__sst_upper','alternative2'}
metrics=['a300','a1000']+[f'{k}__{suffix}' for k in patterns for suffix in ['mass','r1000']]
keys=['model','institution','region','scenario']
def evaluate(d):
    a=d.groupby(['region','scenario'])[metrics].mean()
    h=a.xs('ssp585',level='scenario');lo=a.xs('ssp245',level='scenario')
    result={}
    for k in patterns:
        v=h[k+'__r1000']/h[k+'__mass'];result[k]=100*(v.AP-v.Ross)
    for region in ['AP','Ross']:
        result['cross_budget_'+region]=100*(h.loc[region,'a1000']-lo.loc[region,'a300'])
    return result
rows=[]
def save(kind,excluded,t):
    for k,v in evaluate(t).items():
        rows.append({'weight':'block_model' if kind.startswith('block') else 'tile_model','audit':kind,'excluded':excluded,'metric':k,'value_pp':v})
save('baseline','none',m)
for i in sorted(m.institution.unique()):save('institution_omit',i,m[m.institution!=i])
for i in sorted(m.model.unique()):save('model_omit',i,m[m.model!=i])
save('block_baseline','none',b.groupby(keys,as_index=False)[metrics].mean())
for region,block in b[['region','block']].drop_duplicates().sort_values(['region','block']).itertuples(index=False):
    t=b[~((b.region==region)&(b.block==block))].groupby(keys,as_index=False)[metrics].mean()
    assert len(t)==108
    save('block_omit',region+':'+block,t)
a=pd.DataFrame(rows)
assert len(a)==(1+16+27+1+8)*7 and np.isfinite(a.value_pp).all()
base=a.query('audit=="baseline"').set_index('metric').value_pp
for x in c.itertuples():assert abs(base[x.pattern]-x.AP_minus_Ross_recovery_pp)<1e-9
assert abs(base['cross_budget_AP']-19.022)<.01 and abs(base['cross_budget_Ross']+18.493)<.01
summary=a.groupby(['metric','audit']).value_pp.agg(['min','max','count']).reset_index()
a.to_csv(out/'influence_omissions.csv',index=False,float_format='%.12g')
summary.to_csv(out/'influence_summary.csv',index=False,float_format='%.12g')
print(summary.to_string(index=False,float_format=lambda v:f'{v:.2f}'))
