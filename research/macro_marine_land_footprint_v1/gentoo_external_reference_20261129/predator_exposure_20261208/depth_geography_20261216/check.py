"""Test combinatorics and summaries against archived transfer scores, without the climate ZIP."""
import numpy as np,pandas as pd,itertools,json,sys
from pathlib import Path
from controls import curve
R=Path(__file__).resolve().parent
D=R/(sys.argv[1] if len(sys.argv)>1 else 'out')
if not __debug__:raise RuntimeError('Assertions must be enabled')
for n in range(1,10):
    for k in range(1,n+1):
        for m in range(n+1):
            p=np.mean([min(x)>=m for x in itertools.combinations(range(n),k)])
            assert abs(curve(n,k)[m]-p)<1e-12
def read(f):return pd.read_csv(D/f,float_precision='round_trip')
c=read('coverage_by_tile.csv')
a=read('estimates_by_tile.csv').query('radius==100')
sup=c.query('radius==100 and n_valid==13')
assert len(c)==108*6 and c.tile.nunique()==108 and len(sup)==a.tile.nunique() and len(a)==2*len(sup)
assert set(a.tile)==set(sup.tile)
v=read('scores_model.csv').query('group!="anchor" and radius==100').copy()
v['tile']=v.site.astype(int)
v=v[v.tile.isin(sup.tile)]
assert len(v)==26*len(sup)
def chk(a,b):np.testing.assert_allclose(a,b,atol=1e-9,rtol=0)
for species in ['ADPE','CHPE','GEPE','50m']:
    v['gap']=v[species+'_pct' if species!='50m' else 'to50_pct']-v.to100_pct
    matrix=v.pivot(index=['tile','model'],columns='scenario',values='gap')
    assert (matrix>=-1e-9).all().all()
    delta=(matrix.ssp585-matrix.ssp245)
    for key in ['model','tile']:
        t=read('depth_emissions_by_'+key+'.csv')
        chk(t[t.species==species].set_index(key).delta.sort_index(),delta.groupby(key).mean())
    t=read('depth_emissions.csv')
    row=t[(t.species==species)&(t.year=='pooled')&(t.subset=='all')].iloc[0]
    chk(delta.mean(),row.delta);assert (delta>1e-9).sum()==row.pairs_pos and (delta< -1e-9).sum()==row.pairs_neg
    assert row.pairs_pos+row.pairs_tied+row.pairs_neg==len(delta)
u=read('controls_by_tile.csv')
chk(u.interaction,u.matched_count_interaction+u.count_component)
assert not u.duplicated(['query_radius','scenario','tile']).any()
qa=json.loads((D/'verification.json').read_text())
assert qa['fig4_values']==2964 and qa['tableS14_values']==12 and max(qa['max_error_pp'],qa['tableS14_max_pp'])<1e-9
print('PASS',len(sup),'eligible 100-km tiles,',len(v),'matched score rows,',len(u),'control rows')
