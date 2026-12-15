"""Rebuild the deployment-to-climate comparison from derived v0.21 inputs. Run without -O."""
from pathlib import Path
import numpy as np,pandas as pd,hashlib,json
from collections import OrderedDict
R=Path(__file__).resolve().parent
I=R/'inputs'
O=R/'tables'
O.mkdir(exist_ok=True)
def read(f):return pd.read_csv(I/f,float_precision='round_trip')
def save(d,f):d.to_csv(O/f,index=False,float_format='%.11g')
tags=read('Signy_q95.csv').fillna({'stage':'unknown'})
assert not tags.duplicated(['species','index_within_species']).any()
assert tags.groupby('species').size().to_dict()=={'ADPE':47,'CHPE':118,'GEPE':11}
curve=read('cap_curve.csv')
physical=read('physical.csv')
prior=read('species.csv')
institutions=read('TableS6_CMIP6_model_roster.csv').set_index('source_id').institution_id
K=['site','scenario','method','scale','model']
assert curve.radius.eq(100).all() and physical.radius.eq(100).all() and prior.radius.eq(100).all()
assert not curve.duplicated(K+['cap_m']).any()
assert curve.loss.between(0,1).all() and curve.cap_m.between(0,100).all()
curve=curve.sort_values(K+['cap_m'])
assert curve.groupby(K).loss.diff().dropna().le(1e-12).all()
last=curve.groupby(K).tail(1).merge(physical,on=K,validate='1:1')
assert len(last)==len(physical)==208
assert np.max(np.abs(last.loss-last.cap100_loss))<1e-12
pred={}
labels=[]
for key,g in curve.groupby(K,sort=True):
    labels.append(key)
    for kind in ['time','dive']:
        caps=np.minimum(tags['cap_'+kind].values,100.0)
        ii=np.searchsorted(g.cap_m.values,caps,side='right')-1
        assert ii.min()>=0
        pred.setdefault(kind,[]).append(g.loss.values[ii]*100)
X={k:np.vstack(v) for k,v in pred.items()}
idx=pd.DataFrame(labels,columns=K)
idx['institution']=idx.model.map(institutions)
assert idx.institution.notna().all() and idx.institution.nunique()==10
idx=idx.reset_index(drop=True)
A,C,G='ADPE','CHPE','GEPE'
def mask(sp,year=None,stage=None):
    m=tags.species==sp
    if year is not None:m &= tags.season==year
    if stage is not None:m &= tags.stage==stage
    return m.to_numpy()
replay=[]
for sp in (A,C,G):
    for cohort,yr,st in [('all',None,None),('2013_guard',2013,'Guard'),('2013_incubation',2013,'Incubation')]:
        m=mask(sp,yr,st)
        replay.append(idx.assign(cohort=cohort,species=sp,n=m.sum(),rebuilt=X['time'][:,m].mean(axis=1)/100))
check=pd.concat(replay).merge(prior,on=K+['cohort','species'],how='outer',validate='1:1',indicator=True)
assert len(check)==1872 and check._merge.eq('both').all() and (check.deployments==check.n).all() and check.unsupported.eq(0).all()
err=(check.rebuilt-check.loss).abs().max()
assert err<1e-12,err
print('v0.21 verified',len(check),err,flush=True)
both=lambda s: set(tags.loc[tags.species.eq(s),'season'])
years=sorted(both(A)&both(C))
def labels_for(sp):
    t=tags[tags.species.eq(sp)&tags.stage.isin(['Creche','Guard','Incubation'])]
    return set(zip(t.season,t.stage))
cells=sorted(labels_for(A)&labels_for(C))
assert years==[2011,2013,2015] and cells==[(2011,'Guard'),(2013,'Guard'),(2013,'Incubation')]
sample=tags.assign(flagged=tags.cap_time>200).groupby(['species','season','stage']).agg(n=('cap_time','size'),median_q95_m=('cap_time','median'),flagged_gt200=('flagged','sum')).reset_index()
save(sample,'coverage.csv')
plans=OrderedDict()
plans['pooled']=[(None,None)]
for year in sorted(both(A)|both(C)):plans['season_'+str(year)]=[(year,None)]
plans['shared_years_equal']=[(y,None) for y in years]
plans['shared_years_pooled']=[('common',None)]
for y,s in cells:plans[str(y)+'_'+s]=[(y,s)]
plans['2013_common_pooled']=[('2013both',None)]
plans['2013_stage_equal']=cells[1:]
plans['guard_seasons_equal']=cells[:2]
plans['common_cells_equal']=cells
plans['common_cells_year_equal']=[cells[0],cells[0],*cells[1:]]
def select(sp,y,s):
    if y=='common':return mask(sp)&tags.season.isin(years).to_numpy()
    if y=='2013both':return mask(sp,2013)&tags.stage.isin(['Guard','Incubation']).to_numpy()
    return mask(sp,y,s)
def weights(sp,plan,keep):
    # One unit of mass divided between the cells, then equally between deployments.
    groups=[np.where(select(sp,y,s)&keep)[0] for y,s in plan]
    if min(map(len,groups))==0:return None
    v=np.zeros(len(tags))
    for g in groups:v[g]+=1/len(groups)/len(g)
    assert np.isclose(v.sum(),1)
    return v
out=[];modelout=[];single=[]
conditions=idx.groupby(K[:-1]).indices
assert len(conditions)==16
for spec,kind,drop in [('time_q95','time',False),('time_excl_gt200','time',True),('dive_q95','dive',False),('dive_excl_gt200','dive',True)]:
    keep=(tags.cap_time<=200).to_numpy() if drop else np.ones(len(tags),bool)
    for code,plan in plans.items():
        W={s:weights(s,plan,keep) for s in (A,C,G)}
        # Difference under each single deployment deletion, keeping original cell weights.
        alt=[]
        if W[A] is not None and W[C] is not None:
            for i in np.where((W[A]+W[C])>0)[0]:
                k=keep.copy();k[i]=False
                a,c=weights(A,plan,k),weights(C,plan,k)
                assert a is not None and c is not None
                alt.append(c-a)
        wmat=np.column_stack([W[s] if W[s] is not None else np.full(len(tags),np.nan) for s in (A,C,G)])
        score=np.einsum('ij,jk->ik',X[kind],wmat)
        for key,ids in conditions.items():
            assert len(ids)==13 and idx.iloc[ids].model.nunique()==13
            meta=dict(zip(K[:-1],key),definition=spec,comparison=code)
            sub=idx.iloc[ids].copy()
            for j,sp in enumerate((A,C,G)):
                sub[sp+'_pct']=score[ids,j]
                meta['n_'+sp]=0 if W[sp] is None else int(np.sum(W[sp]>0))
                meta[sp+'_pct']=float(sub[sp+'_pct'].mean())
            sub['gap_pp']=sub.CHPE_pct-sub.ADPE_pct
            sub['definition']=spec;sub['comparison']=code
            modelout.append(sub)
            if alt:
                d=sub.gap_pp.to_numpy()
                loo=(d.sum()-d)/12
                ind=np.einsum('ij,j->i',np.array(alt),X[kind][ids].mean(axis=0))
                meta.update(gap_pp=d.mean(),positive=int((d>1e-10).sum()),negative=int((d< -1e-10).sum()),ties=int((abs(d)<=1e-10).sum()),equal_institution_pp=sub.groupby('institution').gap_pp.mean().mean(),omit_model_min=loo.min(),omit_model_max=loo.max(),omit_deployment_min=ind.min(),omit_deployment_max=ind.max())
            out.append(meta)
D=pd.DataFrame(out);M=pd.concat(modelout)
assert not M.duplicated(K+['definition','comparison']).any()
focal=(D.site=='GOPT')&(D.scenario=='ssp585')&(D.method=='annual_sd')&(D.scale==1)
save(D,'contrasts.csv');save(M,'models.csv');save(D[focal],'TableS13_Signy.csv')
q=dict(primary='GOPT ssp585 annual_sd 1.0 time_q95',v021_rows=len(check),curve_rows=len(curve),max_absolute_difference_fraction=err,deployments=len(tags),flagged=int((tags.cap_time>200).sum()),contrasts_rows=len(D),model_rows=len(M),input_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(I.glob('*.csv'))},numpy=np.__version__,pandas=pd.__version__)
(O/'verification.json').write_text(json.dumps(q,indent=2)+'\n')
print(D[focal & D.definition.isin(['time_q95','time_excl_gt200'])].iloc[:,4:].round(3).to_string(index=False))
