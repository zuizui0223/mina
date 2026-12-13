from pathlib import Path
import pandas as pd,numpy as np,hashlib,json,sys
P=Path(__file__).resolve().parent;C=P/'checkpoints'
q=[json.loads(p.read_text()) for p in sorted(C.glob('*_qa.json'))];assert len(q)==13
D=pd.concat([pd.read_csv(C/(a['model']+'_tile.csv')) for a in q],ignore_index=True)
assert len(D)==4160 and D.model.nunique()==13 and not D.duplicated(['model','region','tile','scenario','method','scale']).any()
K=['model','region','scenario','method','scale']
assert D.groupby(K).size().eq(D.groupby(K).size().index.get_level_values('region').map({'regional':38,'BISC':1,'GOPT':1})).all()
for c in ['T_offset_change','S_offset_change','future_D','historical_D','T_vertical_offset','S_vertical_offset']:assert D[c].notna().all()
np.testing.assert_allclose(D.T_offset_change+D.S_offset_change,D.future_D-D.historical_D,atol=1e-12)
np.testing.assert_allclose(D.T_vertical_offset+D.S_vertical_offset,D.future_D,atol=1e-12)
np.testing.assert_allclose(D[[k for k in D if k.startswith('residual_')]].sum(axis=1),D.future_lower,atol=1e-12)
np.testing.assert_allclose(D[[k for k in D if k.startswith('future_lower_historical_')]].sum(axis=1),D.future_lower,atol=1e-12)
R=pd.read_csv(P/'TableS6_CMIP6_model_roster.csv').rename(columns={'source_id':'model','institution_id':'institution'})
M=D.groupby(K,as_index=False).mean(numeric_only=True).drop(columns='tile').merge(R[['model','institution']],on='model',validate='many_to_one');assert len(M)==312 and M.institution.nunique()==10
M['offset_change']=M.future_D-M.historical_D
cols=[k for k in M if k not in K+['institution']]
E=[]
for keys,z in M.groupby(K[1:]):
 for name,zz in [('model_equal',z),('omit_MRI',z.query('model!="MRI-ESM2-0"')),('institution_equal',z.groupby('institution')[cols].mean()),('exact_equal_offsets',z[np.isclose(z.offset_up,z.offset_down)])]:
  a=zz[cols].mean();r=dict(zip(K[1:],keys));r.update(weight=name,n=len(zz),**a.to_dict())
  if a.future_lower>0:
   r['same_exclusive_fraction']=a.future_lower_historical_lower/a.future_lower
   r['same_lower_match_fraction']=(a.future_lower_historical_lower+a.future_lower_historical_both)/a.future_lower
   for key in [k for k in cols if k.startswith('residual_') or (k.startswith('lower_') and k.endswith('_mass'))]:r[key+'_conditional']=a[key]/a.future_lower
  else:r['same_exclusive_fraction']=np.nan;r['same_lower_match_fraction']=np.nan
  for met in ['future_D','historical_D','offset_change']:
   for sign,flag in [('positive',zz[met]>1e-10),('negative',zz[met]< -1e-10),('tied',zz[met].abs()<=1e-10)]:r[met+'_'+sign]=int(flag.sum())
  E.append(r)
E=pd.DataFrame(E);assert len(E)==96
D.to_csv(P/'vertical_structure_tile.csv.gz',index=False,compression={'method':'gzip','mtime':0});M.to_csv(P/'vertical_structure_model.csv',index=False);E.to_csv(P/'vertical_structure_summary.csv',index=False)
archive={}
for a in q:
 for k,v in a['archive_sha256'].items():
  if k in archive:assert archive[k]==v
  archive[k]=v
assert len(archive)==20
qa=dict(models=len(q),tile_rows=len(D),model_rows=len(M),summary_rows=len(E),distinct_pinned_archives=len(archive),archive_sha256=archive,independent_boolean_checks=sum(a['independent_boolean_checks'] for a in q),prior_endpoint_comparisons=sum(a['prior_endpoint_comparisons'] for a in q),prior_max_error=max(a['prior_max_error'] for a in q),field_identity_checks='all evaluated rows passed',note='Only the original 100 km adjacent-layer endpoint; no new raw CMIP6 extraction or dynamics/biological response inference.')
(P/'qa.json').write_text(json.dumps(qa,indent=2)+'\n')
print({k:v for k,v in qa.items() if k!='archive_sha256'})
print(E.query('method=="annual_sd" and scale==1 and scenario=="ssp585" and weight=="model_equal"')[['region','future_D','historical_D','same_exclusive_fraction','same_lower_match_fraction','T_vertical_offset','S_vertical_offset','T_offset_change','S_offset_change','historical_D_positive','historical_D_negative','historical_D_tied']].to_string(index=False))
