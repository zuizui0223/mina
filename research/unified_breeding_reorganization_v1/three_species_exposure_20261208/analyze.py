"""Reproduce from four pinned archive ZIPs. Usage: python analyze.py input_dir output_dir."""
import sys,json,hashlib,zipfile,io,itertools
from pathlib import Path
import numpy as np
import pandas as pd
P=Path(sys.argv[1]); O=Path(sys.argv[2]); O.mkdir(parents=True,exist_ok=True)
pins={'census':'add9f2a4c9a82279a70b4e9edb4156f5dc9d21fbe55122276e5199a02487f38a','ice':'58c9bacc331b8aefb35027ee248a09076cf96e4f71f681543444da1850347bd8','hydro':'247204637096ae7659f16286b43c75f3801dc9068f619bc3446df5f0438061d9','cmip6':'c91e3a1126bdb9af2345fe08bcb201b3c21e802cbd2fcfe21db99faa2163c4d0'}
def read(key,suffix,sha=None):
 p=P/f'mina-expansion-{key}.zip'; assert hashlib.sha256(p.read_bytes()).hexdigest()==pins[key],key
 with zipfile.ZipFile(p) as z:
  names=[n for n in z.namelist() if n.endswith(suffix)]; assert len(names)==1,names; b=z.read(names[0])
 if sha: assert hashlib.sha256(b).hexdigest()==sha,suffix
 return pd.read_csv(io.BytesIO(b))
c=read('census','source_observed_2456.csv','ab131e5828674b88623d372ce8a1758a6bb1fc63972301f9676534ebf870d28c'); a=read('census','panantarctic_595_site_inventory.csv','543056ded5e2b896ba5f447db690f6537ff07cecb78d89d66b4868728e53de24').set_index('site_id')
i=read('ice','original_595_site_months_120_source_QA.csv','881fafb70a84042aafb7bee968ad59faf1af812b89d42256beb8466ce380ae97'); h=read('hydro','all_original_eligible_colony_GLORYS12_1993_2020_AugNov_monthly.csv','db285134130017563f8b6d222015adf92fdded042ce0e5bae1f7866bc2d4fac0'); f=read('cmip6','site_model_changes.csv'); g=read('cmip6','coastal_grid_support.csv')
assert len(c)==2456 and len(a)==595 and len(i)==71400 and len(h)==65856 and len(f)==21420 and len(g)==5355
assert not c.duplicated(['species','site_id','season']).any() and c.groupby(['species','site_id']).original_survey_method.nunique().max()==1
assert c.observed_nest_count.ge(0).all() and np.equal(c.observed_nest_count,c.observed_nest_count.astype(int)).all()
for d in [c,f,g]:
 q=d.join(a[['latitude','longitude']],on='site_id',rsuffix='_atlas'); np.testing.assert_allclose(q[['latitude','longitude']],q[['latitude_atlas','longitude_atlas']],atol=1e-8,rtol=0)
assert not i.duplicated(['site_id','year','month']).any() and not h.duplicated(['site_id','year','month']).any(); assert set(i.month)==set(h.month)=={8,9,10,11}
i['sic']=i.source_25km_buffer_mean_SIC_pct.where(i.source_full_595_site_monthly_support.eq('OK')); h['sal']=h.surface_GLORYS_salinity.where(h.source_both_ocean_variables_valid); h['sst']=h.surface_GLORYS_thetao_C.where(h.source_both_ocean_variables_valid)
def annual(d,v):
 t=d.groupby(['site_id','year'])[v].agg(['count','mean']);return t['mean'].where(t['count'].eq(4)).unstack().reindex(columns=range(1993,2021))
fields={'sic':annual(i,'sic'),'sal':annual(h,'sal'),'sst':annual(h,'sst')}; ice=set(fields['sic'].dropna().index); hydro=ice&set(fields['sal'].dropna().index)&set(fields['sst'].dropna().index)
assert len(ice)==595 and len(hydro)==588
W={'long':((1993,2000),(2011,2020)),'short':((2004,2010),(2013,2020))}; species=['ADPE','CHPE','GEPE']; commonregions={'Central-west Antarctic Peninsula','South Shetland Islands'}
rosters={}; support=[]; checks=0; history=[]; temporal=[]; future=[]; rosterrows=[]; coverage=[]
def add(window,sp,scope,r,minsites=3):
 key=(window,sp,scope); valid=len(r)>=minsites and r.source_region.nunique()>=2 and r.n0.sum()>0 and r.n1.sum()>0
 support.append(dict(window=window,species=sp,scope=scope,n=len(r),regions=r.source_region.nunique(),ids=';'.join(r.index),pass_gate=bool(valid)))
 if valid: rosters[key]=r
for w,win in W.items():
 parents={}
 for sp in species:
  x=c[c.species.eq(sp)]; z=[]
  for j,(lo,hi) in enumerate(win):
   y=x[x.season.between(lo,hi)].groupby('site_id').agg(n=('observed_nest_count','median'),years=('season','nunique'),census_years=('season',lambda v:';'.join(map(str,sorted(v)))))
   z.append(y[y.years.ge(2)].add_suffix(str(j)))
  r=z[0].join(z[1],how='inner').join(a[['source_region','latitude','longitude']]); assert set(r.index)<=ice
  parents[sp]=r;add(w,sp,'parent',r)
  t=r.loc[r.index.isin(hydro)];
  if len(t)!=len(r):add(w,sp,'hydro_complete',t)
  add(w,sp,'common_regions',r[r.source_region.isin(commonregions)])
  # No climate values used to define these panels.
 for group in [tuple(species),*itertools.combinations(species,2)]:
  ids=set.intersection(*(set(parents[s].index) for s in group));scope='shared_'+'_'.join(group)
  for s in group:add(w,s,scope,parents[s].loc[parents[s].index.isin(ids)],5)
assert [len(rosters[(w,s,'parent')]) for w in W for s in species]==[23,12,10,15,18,23]
assert len(rosters[('long','ADPE','hydro_complete')])==17 and len(rosters[('short','ADPE','hydro_complete')])==9
# Prior source replay: four exact SIC spatial SD and synchrony results.
prior={('long','parent'):(15.117538821954012,8.356902852097754,.273614352493851,.42601712807008185),('long','hydro_complete'):(21.179473535672965,12.57989984709396,.2425939207447025,.2450943148609762),('short','parent'):(6.262635001354147,5.397989784821906,.4769727796205502,.5349107059776151),('short','hydro_complete'):(11.889426746958074,11.198368969738633,.31861785322317504,.3540881590305114)}
def weights(r):
 n=r[['n0','n1']].to_numpy(float).T;return n/n.sum(axis=1)[:,None]
def spatial(r,x):
 global checks
 p=weights(r); mu=p@x; v=np.sum(p*(x-mu[:,None])**2,axis=1); H=np.sum(p*p,axis=1); pair=np.einsum('ai,aj,ij->a',p,p,(x[:,None]-x[None,:])**2); np.testing.assert_allclose(v,pair/2,atol=1e-9,rtol=1e-10); checks+=2
 between=np.zeros(2)
 for reg in r.source_region.unique():
  j=r.source_region.eq(reg).to_numpy(); q=p[:,j].sum(axis=1); mm=np.divide(p[:,j]@x[j],q,out=np.zeros(2),where=q>0); between+=q*(mm-mu)**2
 return dict(mean0=mu[0],mean1=mu[1],sd0=np.sqrt(v[0]),sd1=np.sqrt(v[1]),conditional0=np.sqrt(2*v[0]/(1-H[0])) if H[0]<1 else np.nan,conditional1=np.sqrt(2*v[1]/(1-H[1])) if H[1]<1 else np.nan,between_delta=between[1]-between[0],within_delta=(v-between)[1]-(v-between)[0])
def time(r,X,years,detrend=True):
 global checks
 t=np.array(years,float);X=X-X.mean(axis=1,keepdims=True)
 if detrend:
  t-=t.mean();X-=np.outer(X@t/(t@t),t)
 C=X@X.T/(len(years)-1); p=weights(r); s=np.sqrt(np.maximum(0,np.diag(C))); A=p@s; V=np.einsum('ai,ij,aj->a',p,C,p); D=np.sum(p*p*s*s,axis=1); direct=np.var(p@X,axis=1,ddof=1); np.testing.assert_allclose(V,direct,rtol=1e-9,atol=1e-10);checks+=2
 phi=np.divide(V,A*A,out=np.full(2,np.nan),where=A>0); cr=np.divide(V-D,A*A-D,out=np.full(2,np.nan),where=A*A-D>1e-14);assert np.all((phi[np.isfinite(phi)]>=-1e-10)&(phi[np.isfinite(phi)]<=1+1e-10));return dict(sd0=np.sqrt(max(0,V[0])),sd1=np.sqrt(max(0,V[1])),phi0=phi[0],phi1=phi[1],cross_r0=cr[0],cross_r1=cr[1],local_sd0=A[0],local_sd1=A[1])
def omissions(r):
 for reg in r.source_region.unique():
  q=r[r.source_region.ne(reg)]
  if len(q)>=3 and q.n0.sum()>0 and q.n1.sum()>0:yield reg,q
for (w,sp,scope),r in rosters.items():
 meta=dict(window=w,species=sp,scope=scope,n=len(r),regions=r.source_region.nunique()); p=weights(r);H=np.sum(p*p,axis=1);lat,lon=np.deg2rad(r[['latitude','longitude']].to_numpy().T); d=2*6371.0088*np.arcsin(np.sqrt(np.clip(np.sin((lat[:,None]-lat)/2)**2+np.cos(lat[:,None])*np.cos(lat)*np.sin((lon[:,None]-lon)/2)**2,0,1)));dist=np.einsum('ai,ij,aj->a',p,d,p)
 rosterrows.extend(r.reset_index().assign(**{k:v for k,v in meta.items() if k not in ['n','regions']}).to_dict('records'))
 sub=c[c.species.eq(sp)&c.site_id.isin(r.index)];cy=sorted(sub.groupby('season').site_id.nunique().loc[lambda x:x.eq(len(r))].index);coverage.append({**meta,'complete_census_years':';'.join(map(str,cy)),'adjacent_pairs':sum(y+1 in cy for y in cy)})
 for v,F in fields.items():
  if not set(r.index)<=set(F.dropna().index):continue
  X=F.loc[r.index]; x0,x1=[X.loc[:,lo:hi].mean(axis=1).to_numpy() for lo,hi in W[w]]; x=(x0+x1)/2; s=spatial(r,x); changes=(p[1]-p[0])@(x1-x0)
  om=[spatial(q,pd.Series(x,index=r.index).loc[q.index].to_numpy()) for _,q in omissions(r)]; dd=[o['sd1']-o['sd0'] for o in om];history.append({**meta,'variable':v,'neff0':1/H[0],'neff1':1/H[1],'sum0':r.n0.sum(),'sum1':r.n1.sum(),'tv':abs(p[1]-p[0]).sum()/2,'distance0':dist[0],'distance1':dist[1],'mean_reweight':(p[1]-p[0])@x,'local_change':((p[1]+p[0])/2)@(x1-x0),'mean_change_field':changes,**s,'omit_n':len(dd),'omit_sd_min':min(dd) if dd else np.nan,'omit_sd_max':max(dd) if dd else np.nan})
  for period,ys in [('full',list(range(1993,2021))),*([('pre2019',list(range(1993,2019)))] if v!='sic' else [])]:
   Y=X[ys]; z=time(r,Y.to_numpy(),ys); center=time(r,Y.to_numpy(),ys,False); block=[time(r,Y[yy].to_numpy(),yy) for yy in [ys[:14],ys[14:]]]; reg=[time(q,Y.loc[q.index].to_numpy(),ys) for _,q in omissions(r)]; yr=[time(r,Y[[y for y in ys if y!=o]].to_numpy(),[y for y in ys if y!=o]) for o in ys]
   row={**meta,'variable':v,'period':period,**z}
   for k in ['sd','phi','cross_r']:
    delta=z[k+'1']-z[k+'0'];row['delta_'+k]=delta;row['center_'+k]=center[k+'1']-center[k+'0'];
    for label,rr in [('region',reg),('year',yr),('block',block)]:
     dlt=[u[k+'1']-u[k+'0'] for u in rr];row[label+'_'+k+'_same']=bool(dlt and np.all(np.sign(dlt)==np.sign(delta)));row[label+'_'+k+'_min']=min(dlt) if dlt else np.nan;row[label+'_'+k+'_max']=max(dlt) if dlt else np.nan
   temporal.append(row)
   if sp=='ADPE' and (w,scope) in prior and v=='sic':np.testing.assert_allclose([s['sd0'],s['sd1'],z['phi0'],z['phi1']],prior[w,scope],atol=1e-9,rtol=0)
 # future same exact three-model source, sensitivity all marine grid matches <=50km
 gm=g[g.variable_id.isin(['siconc','sos'])].groupby('site_id').agg(n=('distance_km','size'),maxd=('distance_km','max'));ok=set(gm[(gm.n==6)&(gm.maxd<=50)].index)
 for grid,q in [('all',r),('marine50',r[r.index.isin(ok)])]:
  valid=len(q)>=3 and q.source_region.nunique()>=2 and q.n0.sum()>0 and q.n1.sum()>0
  if not valid:continue
  ff=f[f.variable_id.eq('siconc')&f.site_id.isin(q.index)]; assert len(ff)==len(q)*12
  for (model,scenario,period),k in ff.groupby(['source_id','experiment_id','period']):
   x=k.set_index('site_id').loc[q.index,'change']; assert x.notna().all() and len(x)==len(q)
   z=spatial(q,x.to_numpy());ds=[o['sd1']-o['sd0'] for _,a1 in omissions(q) for o in [spatial(a1,x.loc[a1.index].to_numpy())]]
   future.append({**meta,'grid':grid,'n_grid':len(q),'regions_grid':q.source_region.nunique(),'model':model,'scenario':scenario,'period':period,**z,'delta_sd':z['sd1']-z['sd0'],'omit_n':len(ds),'omit_same':bool(ds and np.all(np.sign(ds)==np.sign(z['sd1']-z['sd0'])))})
for nm,rows in [('support',support),('rosters',rosterrows),('historical',history),('temporal',temporal),('future',future),('census_coverage',coverage)]:pd.DataFrame(rows).to_csv(O/(nm+'.csv'),index=False)
ht=pd.DataFrame(history); tt=pd.DataFrame(temporal);ft=pd.DataFrame(future);su=pd.DataFrame(support);pr=ht[(ht.variable=='sic') & ht.scope.isin(['parent','hydro_complete','common_regions'])];out=pr.merge(tt[(tt.variable=='sic')&(tt.period=='full')][['window','species','scope','phi0','phi1','sd0','sd1','cross_r0','cross_r1','region_phi_same','year_phi_same','block_phi_same']].rename(columns={'sd0':'annual_sd0','sd1':'annual_sd1'}),on=['window','species','scope']);out.to_csv(O/'summary.csv',index=False)
fs=ft.groupby(['window','species','scope','grid','scenario','period']).agg(n=('n_grid','first'),models=('model','nunique'),sd0=('sd0','mean'),sd1=('sd1','mean'),negative=('delta_sd',lambda x:int(sum(x<0))),omit_all=('omit_same','all')).reset_index();fs.to_csv(O/'future_summary.csv',index=False)
qa={'status':'EXECUTED','source_zip_sha256':pins,'moment_checks':checks,'ADPE_prior_replay':'PASS four historical SD + phi pairs at 1e-9','rows':{n:len(v) for n,v in [('support',support),('rosters',rosterrows),('historical',history),('temporal',temporal),('future',future)]},'unique_parent_sites':{w:len(set.union(*(set(rosters[(w,s,'parent')].index) for s in species))) for w in W},'unique_parent_sites_both_windows':len(set.union(*(set(rosters[(w,s,'parent')].index) for w in W for s in species)))}
(O/'qa.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2));print('\nSUPPORT\n',su[['window','species','scope','n','regions','pass_gate']].to_string(index=False));print('\nHISTORICAL\n',out[['window','species','scope','n','regions','sum0','sum1','neff0','neff1','distance0','distance1','sd0','sd1','omit_sd_min','omit_sd_max','phi0','phi1','annual_sd0','annual_sd1','region_phi_same','year_phi_same','block_phi_same']].round(4).to_string(index=False));print('\nFUTURE all parent counts\n',fs[(fs.scope=='parent')&(fs.grid=='all')].groupby(['window','species']).agg(negative=('negative','sum'),model_mean_down=('sd1',lambda x:0),omit_all=('omit_all','sum')).to_string());print('\nFuture late high\n',fs[(fs.scope.isin(['parent','common_regions','hydro_complete']))&(fs.grid=='all')&(fs.scenario=='ssp585')&(fs.period=='2081-2100')].round(5).to_string(index=False))
