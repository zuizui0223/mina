"""Paired SSP5-8.5 and SSP2-4.5 loss curves. All changes are percentage points."""
from pathlib import Path
import numpy as np
import pandas as pd
import json, hashlib, sys
P=Path(__file__).resolve().parent
S=P.parent/'signy'
OUT=P/'tables'
OUT.mkdir(exist_ok=True)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return pd.read_csv(p,float_precision='round_trip')
def dump(rows,filename):
    df=pd.DataFrame(rows)
    df.to_csv(OUT/(filename+'.csv'),index=False,float_format='%.17g')
    return df
pins=json.loads((S/'tables/verification.json').read_text())['input_sha256']
for name,pin in pins.items():assert digest(S/'inputs'/name)==pin
base=read(S/'inputs/cap_curve.csv')
ref=read(S/'inputs/physical.csv')
tags=read(S/'inputs/Signy_q95.csv')
roster=read(S/'inputs/TableS6_CMIP6_model_roster.csv').set_index('source_id').institution_id
old=read(S/'tables/models.csv')
assert len(tags)==176 and not tags.duplicated(['species','index_within_species']).any()
assert base.radius.eq(100).all() and base.loss.between(0,1).all()
assert set(base.scenario)=={'ssp245','ssp585'} and base.cap_m.le(100).all()
assert set(base.site)=={'GOPT','BISC'}
key=['site','method','scale']
idx=key+['model','cap_m']
paired=base.pivot(index=idx,columns='scenario',values='loss').reset_index()
assert len(paired)*2==len(base) and not paired.isna().any().any()
assert not old.duplicated(key+['definition','comparison','model','scenario']).any()
kinds={'time_q95':('cap_time',False),'time_excl_gt200':('cap_time',True),
       'dive_q95':('cap_dive',False),'dive_excl_gt200':('cap_dive',True)}
spcodes=['ADPE','CHPE','GEPE']
stages=['2011_Guard','2013_Guard','2013_Incubation']
eps=1e-10
def directions(xx,axis=0):
    return [(xx>eps).sum(axis=axis),(np.abs(xx)<=eps).sum(axis=axis),(xx< -eps).sum(axis=axis)]
def masks(t):
    year=t.season.to_numpy(); st=t.stage.fillna('').to_numpy()
    combos=[(year==2011)&(st=='Guard'),(year==2013)&(st=='Guard'),(year==2013)&(st=='Incubation')]
    out={'pooled':[year>0],**{'season_'+str(y):[year==y] for y in [2011,2013,2015,2018]},
      'shared_years_equal':[year==y for y in (2011,2013,2015)],'shared_years_pooled':[year!=2018],
      **{c:[a] for c,a in zip(stages,combos)},'2013_common_pooled':[combos[1]|combos[2]],'2013_stage_equal':combos[1:],
      'guard_seasons_equal':combos[:2],'common_cells_equal':combos,'common_cells_year_equal':[combos[0]]+combos}
    assert set(out)==set(old.comparison)
    return out
def wrange(x):return [float(np.min(x)),float(np.max(x))]
bounds=[]; details=[]; models=[]; allgroups=[]; stress=[]; exclusions=[]; comp=[]; deplo=[]; cross=[];maxerr=0.
nchecked=0
for setting,frame in paired.groupby(key):
    head=dict(zip(key,setting))
    names=sorted(frame.model.unique());institutes=roster.loc[names].to_numpy();origins=sorted(set(institutes))
    assert len(names)==13 and len(origins)==10
    weights=np.array([1/(len(origins)*(institutes==v).sum()) for v in institutes])
    assert np.isclose(weights.sum(),1)
    # Matched native levels in both scenarios. One evaluation at the left
    # endpoint of each interval is sufficient because the curves are steps.
    blocks=[]
    for name in names:
        g=frame[frame.model==name].sort_values('cap_m')
        v=g[['ssp245','ssp585']].to_numpy()*100.
        assert np.all(np.diff(v,axis=0)<=eps)
        f=ref.loc[(ref.model==name)&(ref.site==setting[0])&(ref.method==setting[1])&(ref.scale==setting[2])].set_index('scenario')
        assert len(f)==2
        np.testing.assert_allclose(v[-1],f.loc[['ssp245','ssp585'],'cap100_loss'].values*100,atol=1e-11,rtol=0.)
        blocks.append((g.cap_m.to_numpy(),v))
    def eval_at(z):
        results=[]
        for native,v in blocks:
            jj=np.searchsorted(native,z,side='right')-1
            assert np.all(jj>=0)
            results.append(v[jj])
        return np.array(results)
    for definition,(col,exclude) in kinds.items():
        meta=dict(head,definition=definition)
        u=tags[tags.cap_time<=200] if exclude else tags
        caps=np.minimum(u[col].to_numpy(),100.)
        assert caps.max()==100. and len(caps)==(169 if exclude else 176)
        zgrid=np.unique(np.r_[min(caps),frame.cap_m.loc[frame.cap_m.between(min(caps),100)].values,100.])
        U=eval_at(zgrid)
        D=U[:,:,1]-U[:,:,0]
        obs=eval_at(caps)
        inc=obs[:,:,1]-obs[:,:,0]
        np.testing.assert_allclose(D[:,np.searchsorted(zgrid,caps,side='right')-1],inc,atol=1e-11)
        q=D.mean(axis=0); emp=inc.mean(axis=0)
        mdl_loo=(D.sum(axis=0)-D)/12.
        inst_loo=np.stack([D[institutes!=k].mean(axis=0) for k in origins])
        eqinst=weights@D
        for role,scores,nlist in [('model',mdl_loo,names),('institution',inst_loo,origins)]:
            for n,d in zip(nlist,scores):
                exclusions.append(dict(meta,omitted_type=role,omitted=n,min_pp=min(d),max_pp=max(d)))
        mn=q.argmin();mx=q.argmax()
        minima=directions(D[:,mn])
        bounds.append(dict(meta,n=len(caps),unique_caps=len(set(caps)),steps_including_endpoint=len(zgrid),
          min_depth_m=zgrid[0],matched_min_pp=q[mn],matched_max_pp=q[mx],first_min_at_m=zgrid[mn],first_max_at_m=zgrid[mx],
          observed_min_pp=emp.min(),observed_max_pp=emp.max(),n_positive_observed=(emp>eps).sum(),
          at_min_positive=minima[0],at_min_tied=minima[1],at_min_negative=minima[2],
          inst_equal_min_pp=min(eqinst),omit_model_min_pp=mdl_loo.min(),omit_institution_min_pp=inst_loo.min(),
          models_negative_somewhere=(D.min(axis=1)<-eps).sum(),models_positive_somewhere=(D.max(axis=1)>eps).sum(),
          models_positive_everywhere=(D.min(axis=1)>eps).sum(),separate_caps_min_pp=U[:,-1,1].mean()-U[:,0,0].mean(),
          separate_caps_max_pp=U[:,0,1].mean()-U[:,-1,0].mean()))
        for j,z in enumerate(zgrid):
            pos,tie,neg=directions(D[:,j])
            details.append(dict(meta,cap_m=z,moderate_pct=U[:,j,0].mean(),high_pct=U[:,j,1].mean(),delta_pp=q[j],
              pos=pos,tie=tie,neg=neg,inst_equal_pp=eqinst[j],omit_one_min_pp=mdl_loo[:,j].min(),omit_one_max_pp=mdl_loo[:,j].max(),
              omit_one_inst_min_pp=inst_loo[:,j].min(),omit_one_inst_max_pp=inst_loo[:,j].max()))
            for i,n in enumerate(names):
                models.append(dict(meta,model=n,institution=institutes[i],cap_m=z,moderate_pct=U[i,j,0],high_pct=U[i,j,1],delta_pp=D[i,j]))
        for j,tag in enumerate(u.itertuples()):
            pos,tie,neg=directions(inc[:,j])
            deplo.append(dict(meta,species=tag.species,row_id=tag.index_within_species,cap_m=caps[j],moderate_pct=obs[:,j,0].mean(),
              high_pct=obs[:,j,1].mean(),delta_pp=emp[j],pos=pos,tie=tie,neg=neg))
        groups=masks(u)
        lookup=old.loc[(old.site==setting[0])&(old.method==setting[1])&(old.scale==setting[2])&(old.definition==definition)].set_index(['comparison','model','scenario']).sort_index()
        score={}
        for code,group in groups.items():
            vv=lookup.loc[code].reindex(pd.MultiIndex.from_product([names,['ssp245','ssp585']]))
            for sp in spcodes:
                original=vv[sp+'_pct'].values.reshape(len(names),2)
                ms=[m & (u.species.values==sp) for m in group]
                if any(not np.any(m) for m in ms):
                    assert np.isnan(original).all()
                    continue
                w=np.mean([m/m.sum() for m in ms],axis=0)
                t=np.einsum('ijk,j->ik',obs,w)
                assert np.isfinite(original).all()
                maxerr=max(maxerr,np.abs(t-original).max());nchecked+=t.size
                assert maxerr<1e-8
                score[sp,code]=t
                base_delta=U[:,-1,1]-U[:,-1,0]
                change=t[:,1]-t[:,0]
                excess=t-U[:,-1,:]
                add=excess[:,1]-excess[:,0]
                expanded=U[:,-1,1]-t[:,0]
                assert np.min(excess)>-eps and np.all(expanded<=change+eps)
                assert np.allclose(add+base_delta,change,atol=1e-11,rtol=0)
                assert min(q)-eps<=change.mean()<=max(q)+eps
                p,h,n=directions(change);p2,h2,n2=directions(expanded)
                allgroups.append(dict(meta,species=sp,comparison=code,n=int((w>0).sum()),moderate_pct=t[:,0].mean(),high_pct=t[:,1].mean(),
                  delta_pp=change.mean(),pos=p,tie=h,neg=n,moderate_full_pct=U[:,-1,0].mean(),high_full_pct=U[:,-1,1].mean(),
                  delta_full_pp=base_delta.mean(),extra_moderate_pp=excess[:,0].mean(),extra_high_pp=excess[:,1].mean(),delta_extra_pp=add.mean(),
                  inst_equal_pp=weights@change,omit_one_min_pp=(change.sum()-change.max())/12,omit_one_max_pp=(change.sum()-change.min())/12,
                  full_high_minus_empirical_mod_pp=expanded.mean(),expanded_positive=p2,expanded_ties=h2,expanded_negative=n2,
                  expanded_omit_one_min_pp=(expanded.sum()-expanded.max())/12,expanded_omit_one_max_pp=(expanded.sum()-expanded.min())/12))
                if code=='pooled' or code in stages:
                    for i,model in enumerate(names):
                        comp.append(dict(meta,model=model,species=sp,comparison=code,moderate_pct=t[i,0],high_pct=t[i,1],delta_pp=change[i],
                           delta_full_pp=base_delta[i],delta_extra_pp=add[i],full_high_minus_empirical_mod_pp=expanded[i]))
        for label,opts in [('pooled_species',[(s,'pooled') for s in spcodes])]+[(s+'_shared_groups',[(s,code) for code in stages]) for s in spcodes[:2]]:
            vals=[]
            for x in opts:
                for y in opts:
                    delta=(score[y][:,1]-score[x][:,0]).mean()
                    vals.append(delta)
                    cross.append(dict(meta,set=label,moderate='.'.join(x),high='.'.join(y),delta_pp=delta))
            stress.append(dict(meta,set=label,min_pp=min(vals),max_pp=max(vals),n_positive=sum(x>eps for x in vals),n_pairs=len(vals)))
B=dump(bounds,'bounds');G=dump(allgroups,'cohorts')
dump(details,'curves');dump(models,'curves_by_model');dump(stress,'changing_samples')
dump(cross,'changing_samples_all');dump(exclusions,'omissions');dump(deplo,'deployments');dump(comp,'paired_models')
filt=(G.definition=='time_q95')&(G.method=='annual_sd')&(G.scale==1)&(G.comparison=='pooled')
primary=G.loc[filt]
assert len(primary)==6 and len(B)==32
dump(primary,'TableS14')
qa=dict(source='v0.22',python=sys.version.split()[0],np=np.__version__,pd=pd.__version__,source_sha256=pins,old_model_table_sha256=digest(S/'tables/models.csv'),
        checked_nonmissing_model_values=nchecked,archived_nonmissing_model_values=int(old[['ADPE_pct','CHPE_pct','GEPE_pct']].notna().sum().sum()),
        max_error_pp=maxerr,settings=len(B),cohort_rows=len(G),curves=len(details),models=len(models),scenario_values_in_curves=len(base))
assert qa['checked_nonmissing_model_values']==qa['archived_nonmissing_model_values']
(OUT/'qa.json').write_text(json.dumps(qa,indent=2)+'\n')
print(B[B.definition=='time_q95'].round(4).to_string(index=False));print(primary.round(4).to_string(index=False))
