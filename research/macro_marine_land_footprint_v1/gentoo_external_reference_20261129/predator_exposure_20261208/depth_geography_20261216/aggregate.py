"""Summarize supported sets only. A block omission reweights remaining tiles equally."""
import pandas as pd,numpy as np,sys
from pathlib import Path
R=Path(__file__).resolve().parent
D=R/(sys.argv[1] if len(sys.argv)>1 else 'out')
def read(f):return pd.read_csv(f,float_precision='round_trip')
meta=read(D/'roster.csv')
sp=['ADPE','CHPE','GEPE']
gps=read(R/'input'/'Signy_GPS_species_footprints.csv').set_index('species').median_max_km.to_dict()
def load(n):
    d=read(D/(n+'_model.csv')).query('group!="anchor"').copy()
    d['tile']=d.site.astype(int)
    return d.drop(columns='site')
s=load('coverage');v=load('scores')
keys=['tile','group','radius']
assert not s.duplicated(keys+['model']).any() and not v.duplicated(keys+['model','scenario']).any()
assert s.model.nunique()==13 and s.groupby(keys).size().eq(13).all()
for reason in ['archive_gap','reference_support','target_support','supported']:s[reason]=(s.status==reason).astype(int)
cover=s.groupby(keys,as_index=False).agg(n_model=('model','nunique'),n_valid=('supported','sum'),n_gap=('archive_gap','sum'),n_ref_fail=('reference_support','sum'),n_radius_fail=('target_support','sum'),min_native=('target_native','min'),min_query_native=('query_native','min'),min_wet=('target_wet','min'),target_frame=('target_frame','first'),query_frame=('query_frame','first'))
cover['status']=np.select([cover.n_gap>0,cover.n_ref_fail>0,cover.n_radius_fail>0],['archive_gap','reference_support','target_support'],default='supported')
assert (cover.n_valid.eq(13)==cover.status.eq('supported')).all()
cover=cover.merge(meta,on='tile',validate='many_to_one')
cover.to_csv(D/'coverage_by_tile.csv',index=False)
cov=cover.assign(two=(cover.min_native>=2)&(cover.n_valid==13)).groupby(['radius','status']).agg(n=('tile','size'),blocks=('block','nunique'),two_or_more=('two','sum')).reset_index()
cov.to_csv(D/'coverage_summary.csv',index=False)
print(cov.to_string(index=False))
ok=cover.query('n_valid==13 and radius!=25')
z=v.merge(ok,on=keys,validate='many_to_one')
assert len(z)==len(ok)*26 and z.groupby(keys+['scenario']).size().eq(13).all()
cols=['fixed_pct','to50_pct','to100_pct']+[a+b for a in sp for b in ['_pct','_extra_pp']]
z[cols]=z[cols].mask(z[cols].abs()<1e-10,0)
assert z[cols].ge(0).all().all() and (z[cols]<=100+1e-9).all().all()
tile=z.groupby(keys+['scenario'])[cols].mean().reset_index().merge(ok,on=keys,validate='many_to_one')
tile.to_csv(D/'estimates_by_tile.csv',index=False)
tile.groupby(['scenario','radius','block']).agg({'tile':'size',**{k:'mean' for k in cols}}).reset_index().rename(columns={'tile':'n_tiles'}).to_csv(D/'estimates_by_block.csv',index=False)
rows=[]
def stats(data,scenario,radius,scope,variables):
    n=data.tile.nunique()
    if not n:return
    assert len(data)==13*n
    m=data.groupby('model')[variables].mean()
    t=data.groupby(['tile','block'])[variables].mean().reset_index()
    b=t.groupby('block')[variables].mean();bc=t.groupby('block').size()
    a=t[variables].mean()
    np.testing.assert_allclose(a,m.mean(),atol=1e-10,rtol=0)
    jm=(a*13-m)/12
    jb=(a*n-b.mul(bc,axis=0)).div(n-bc,axis=0) if len(b)>1 else b*np.nan
    for col in variables:
        x=t[col]
        rows.append(dict(scenario=scenario,radius=radius,subset=scope,metric=col,n_tiles=n,n_blocks=len(b),tile_mean=a[col],median=x.median(),minimum=x.min(),maximum=x.max(),q25=x.quantile(.25),q75=x.quantile(.75),equal_block=b[col].mean(),omit_model_min=jm[col].min(),omit_model_max=jm[col].max(),omit_block_min=jb[col].min(),omit_block_max=jb[col].max(),pos=(x>1e-9).sum(),zero=(x.abs()<=1e-9).sum(),neg=(x< -1e-9).sum(),model_means_pos=(m[col]>1e-9).sum(),model_means_neg=(m[col]<-1e-9).sum()))
for (sc,r),u in z.groupby(['scenario','radius']):
    for name,d in [('all',u),('original38',u[u.group=='original38']),('additional',u[u.group=='additional']),('native2',u[u.min_native>=2])]:
        stats(d,sc,r,name,cols)
    for a in sp:
        for ns,sel in [('',u),('_native2',u[u.min_native>=2])]:
            stats(sel[sel['recorded_'+a]==1],sc,r,'recorded_'+a+ns,['to100_pct',a+'_pct',a+'_extra_pp'])
j=['tile','scenario','model','block','group',*['recorded_'+a for a in sp]]
pair=z[z.radius==50].merge(z[z.radius==100],on=j,suffixes=('_50','_100'),validate='one_to_one')
assert len(pair)==len(z[z.radius==50])
pair['min_native']=pair[['min_native_50','min_native_100']].min(axis=1)
for a in sp:
    pair[a+'_interaction_pp']=pair[a+'_extra_pp_50']-pair[a+'_extra_pp_100']
for k in ['to100_pct']+[a+'_pct' for a in sp]:
    pair[k+'_distance_pp']=pair[k+'_50']-pair[k+'_100']
    assert (pair[k+'_distance_pp']>=-1e-9).all()
    if k!='to100_pct':np.testing.assert_allclose(pair[k[:4]+'_interaction_pp'],pair[k+'_distance_pp']-pair['to100_pct_distance_pp'],atol=1e-9,rtol=0)
ic=[k for k in pair.columns if k.endswith(('_interaction_pp','_distance_pp'))]+[k+'_'+str(r) for k in cols for r in [50,100]]
pair.groupby([k for k in j if k!='model']+['min_native'])[ic].mean().reset_index().to_csv(D/'paired_distance_by_tile.csv',index=False)
for sc,d in pair.groupby('scenario'):
    for name,sel in [('all',d),('native2',d[d.min_native>=2]),('original38',d[d.group=='original38']),('additional',d[d.group=='additional'])]+[('recorded_'+a,d[d['recorded_'+a]==1]) for a in sp]:
        stats(sel,sc,'50-100',name,ic)
# Same tiles and models under both emissions scenarios.
gkey=[k for k in j if k!='scenario']+['radius','min_native']
delta=z.query("scenario=='ssp585'").merge(z.query("scenario=='ssp245'"),on=gkey,suffixes=('_high','_moderate'),validate='one_to_one')
for k in cols:delta[k+'_contrast_pp']=delta[k+'_high']-delta[k+'_moderate']
for r,u in delta.groupby('radius'):
    stats(u,'ssp585-ssp245',r,'all',[k+'_contrast_pp' for k in cols])
df=pd.DataFrame(rows)
df.to_csv(D/'summary.csv',index=False)
d=df[(df.scenario=='ssp585') & (df.radius.isin([100,'50-100'])) & (df.metric.isin(['to100_pct','ADPE_pct','ADPE_extra_pp','ADPE_interaction_pp','to100_pct_distance_pp','ADPE_pct_distance_pp'])) & (df.subset.isin(['all','native2','recorded_ADPE','additional','original38']))]
print(d.drop(columns=['scenario','q25','q75','zero','model_means_neg']).round(2).to_string(index=False))
g=df[(df.scenario=='ssp585') & df.subset.isin(['all','native2','recorded_ADPE','recorded_CHPE','recorded_GEPE','recorded_GEPE_native2','recorded_ADPE_native2','recorded_CHPE_native2'])]
gps_table=pd.concat([g[(g.radius==gps[a])& g.subset.isin(['all','native2','recorded_'+a,'recorded_'+a+'_native2']) &g.metric.isin(['to100_pct',a+'_pct',a+'_extra_pp'])].assign(dive=a) for a in sp])
gps_table.to_csv(D/'gps_scenarios.csv',index=False)
cc=load('controls')
base=cc.merge(pair[j+['min_native','ADPE_interaction_pp']],on=j[:1]+j[1:3]+['group'],validate='many_to_one')
assert len(base)==len(pair)*2
v=base[base.query_radius==100]
np.testing.assert_allclose(v.interaction,v.ADPE_interaction_pp,rtol=0,atol=1e-9)
ccols=['interaction','matched_count_interaction','count_component']+[s+'_'+a for s in ('near','full','sample') for a in ('100m','ADPE','difference')]
rows=[]
for (sc,rad),x in base.groupby(['scenario','query_radius']):
    for name,d in [('all',x),('native2',x[x.min_native>=2]),('original38',x[x.group=='original38']),('additional',x[x.group=='additional']),('recorded_ADPE',x[x.recorded_ADPE==1])]:
        stats(d,sc,rad,name,ccols)
ccdf=pd.DataFrame(rows).rename(columns={'radius':'query_radius'})
ccdf.to_csv(D/'controls_summary.csv',index=False)
base.groupby(['query_radius','scenario','tile','block','group'])[ccols].mean().reset_index().to_csv(D/'controls_by_tile.csv',index=False)
print(ccdf.query('subset=="all" and metric in ["interaction","matched_count_interaction","count_component"]')[['scenario','query_radius','metric','tile_mean','equal_block','omit_model_min','omit_model_max','omit_block_min','omit_block_max','pos','neg','model_means_pos']].round(3).to_string(index=False))
