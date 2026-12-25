"""Post hoc stability of the difference between depth limits across scenarios."""
from pathlib import Path
import pandas as pd,numpy as np,sys
R=Path(__file__).resolve().parent
D=R/(sys.argv[1] if len(sys.argv)>1 else 'out')
def read(k):return pd.read_csv(D/k,float_precision='round_trip')
cov=read('coverage_by_tile.csv').query('radius==100 and n_valid==13')
def load(k):
    a=read(k).query('radius==100 and group!="anchor"').copy()
    a['tile']=a.site.astype(int)
    a=a.merge(cov[['tile','block','recorded_ADPE','recorded_CHPE','recorded_GEPE']],on='tile',validate='many_to_one')
    a['institution']=a.model.map(pd.read_csv(R/'input/TableS6_CMIP6_model_roster.csv').set_index('source_id').institution_id)
    assert a.institution.notna().all()
    return a
s=load('scores_model.csv');c=load('cohorts_model.csv')
keys=['tile','block','group','model','institution','recorded_ADPE','recorded_CHPE','recorded_GEPE']
u=s[keys+['scenario','to100_pct','to50_pct']].copy()
u['50m']=u.to50_pct-u.to100_pct
for a in ['ADPE','CHPE','GEPE']:u[a]=s[a+'_extra_pp']
for sp,f in c.groupby('species'):
    w=f.assign(m=f.n*f.difference).groupby(['tile','model','scenario'])[['m','n']].sum()
    np.testing.assert_allclose(w.m/w.n,u.set_index(['tile','model','scenario'])[sp].sort_index(),atol=1e-9,rtol=0)
pooled=u.melt(id_vars=keys+['scenario'],value_vars=['50m','ADPE','CHPE','GEPE'],var_name='species',value_name='difference').assign(year='pooled',stage='pooled',n=0)
v=pd.concat([pooled,c],ignore_index=True)
v.year=v.year.fillna('unknown').astype(str);v.stage=v.stage.fillna('unknown')
av=v.pivot(index=keys+['species','year','stage','n'],columns='scenario',values='difference').reset_index()
assert av[['ssp245','ssp585']].notna().all().all()
av['delta']=av.ssp585-av.ssp245
summ=[]
for (a,yr,st,n),t in av.groupby(['species','year','stage','n']):
    assert len(t)==len(cov)*13
    subsets=[('all',t),('original38',t[t.group=='original38']),('additional',t[t.group=='additional'])]
    if a!='50m':subsets.append(('recorded',t[t['recorded_'+a]==1]))
    for sub,q in subsets:
        x=q.groupby('tile').delta.mean();m=q.groupby('model').delta.mean();b=q.groupby('block').delta.mean()
        inst=q.groupby('institution').delta.mean()
        jk=[q[q.institution!=i].delta.mean() for i in inst.index]
        summ.append(dict(species=a,year=yr,stage=st,deployments=n if n else {'ADPE':47,'CHPE':118,'GEPE':11}.get(a,''),subset=sub,tiles=len(x),blocks=len(b),extra245=q.ssp245.mean(),extra585=q.ssp585.mean(),delta=q.delta.mean(),tile_pos=(x>1e-9).sum(),tile_min=x.min(),tile_max=x.max(),model_pos=(m>1e-9).sum(),model_min=m.min(),model_max=m.max(),pairs_pos=(q.delta>1e-9).sum(),pairs_tied=(q.delta.abs()<=1e-9).sum(),pairs_neg=(q.delta< -1e-9).sum(),block_mean=b.mean(),block_pos=(b>1e-9).sum(),institution_equal=inst.mean(),omit_inst_min=min(jk),omit_inst_max=max(jk)))
f=pd.DataFrame(summ)
f.to_csv(D/'depth_emissions.csv',index=False)
v=av[av.year=='pooled']
for key in ['tile','model','block']:
    g=v.groupby(['species',key])[['ssp245','ssp585','delta']].mean().reset_index()
    g.to_csv(D/('depth_emissions_by_'+key+'.csv'),index=False)
print(f.query('subset=="all" or (species=="ADPE" and year=="pooled")').drop(columns=['model_min','model_max','block_pos','block_mean']).round(2).to_string(index=False))
