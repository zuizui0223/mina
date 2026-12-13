from pathlib import Path
import pandas as pd,numpy as np,json
P=Path(__file__).resolve().parent;C=P/'checkpoints'
q=[json.loads(p.read_text()) for p in sorted(C.glob('*_qa.json'))];assert len(q)==13
D=pd.concat([pd.read_csv(C/(a['model']+'_tile.csv')) for a in q],ignore_index=True)
assert len(D)==13*38*2*2*2 and not D.duplicated(['model','tile','radius','ref','scenario']).any()
assert D.groupby(['model','radius','ref','scenario']).tile.nunique().eq(38).all()
assert np.allclose(D.fixed_loss,D.absent+D.split,atol=1e-12)
assert np.allclose(D.cap100_loss,D.absent_unrecovered+D.split_unrecovered,atol=1e-12)
metrics=[k for k in D.columns if k not in ['model','tile','block','radius','ref','scenario','depth_m']]
M=D.groupby(['model','radius','ref','scenario'],as_index=False)[metrics].mean(); E=M.groupby(['radius','ref','scenario'],as_index=False)[metrics].mean()
for d in [M,E]:
 for num,den,key in [('split_deep_only','split','split_deep_fraction'),('split_recovered','split','split_recovery_fraction'),('absent_recovered','absent','absent_recovery_fraction'),('paired_split','paired','paired_disjoint_fraction'),('paired_split_deep_only','paired','paired_split_deep_fraction'),('paired_split_recovered','paired_split','paired_split_recovery_fraction')]:d[key]=d[num]/d[den].replace(0,np.nan)
D.to_csv(P/'bridge_tile.csv',index=False);M.to_csv(P/'bridge_model.csv',index=False);E.to_csv(P/'bridge_ensemble.csv',index=False)
# Archived primary SD1 regional shallow-reference receipt at 1,000 km under high emissions.
z=E.query('radius==1000 and ref=="shallow" and scenario=="ssp585"').iloc[0]
assert abs(z.fixed_loss*100-16.0828)<.000051 and abs(z.cap100_loss*100-.8765)<.000051
h={}
for a in q:
 for k,v in a['archive_sha256'].items():
  if k in h:assert h[k]==v
  h[k]=v
assert len(h)==15
qa=dict(archive_sha256=h,internal_member_checks_including_repeated_shared=sum(a['internal_member_checks'] for a in q),independent_boolean_checks=sum(a['independent_boolean_checks'] for a in q),fig4_overlap_count=sum(a['fig4_overlap_count'] for a in q),fig4_max_error=max(a['fig4_max_error'] for a in q),shallow_archive_overlap_count=sum(a['shallow_archive_overlap_count'] for a in q),shallow_archive_max_error=max((a['shallow_archive_max_error'] for a in q if a['shallow_archive_max_error'] is not None),default=None),tile_rows=len(D),model_rows=len(M),ensemble_rows=len(E));(P/'qa.json').write_text(json.dumps(qa,indent=2)+'\n')
cols=['paired','fixed_loss','absent','split','split_deep_only','split_unrecovered','split_recovery_fraction','absent_recovery_fraction','paired_disjoint_fraction','paired_split_deep_fraction','paired_split_recovery_fraction','cap100_loss']
Z=E.copy(); Z[cols]*=100
print(Z[['radius','ref','scenario']+cols].to_string(index=False,float_format=lambda x:f'{x:.5f}'))
for (r,ref,sc),m in M.groupby(['radius','ref','scenario']):
 print('counts',r,ref,sc,'split >0',sum(m.split>1e-10),'split+deeper >0',sum(m.split_deep_only>1e-10),'split residual >0',sum(m.split_unrecovered>1e-10),'paired split >0',sum(m.paired_split>1e-10),'paired split recovered >0',sum(m.paired_split_recovered>1e-10))
for (r,ref),m in M.groupby(['radius','ref']):
 w=m.pivot(index='model',columns='scenario',values=['split','split_deep_only','paired_disjoint_fraction','paired_split_deep_fraction','paired_split_recovery_fraction']); print('delta',r,ref,[(k,round((w[k].ssp585-w[k].ssp245).mean()*100,4),sum((w[k].ssp585-w[k].ssp245)>1e-10),sum((w[k].ssp585-w[k].ssp245)<-1e-10),sum((w[k].ssp585-w[k].ssp245).abs()<=1e-10)) for k in w.columns.levels[0]])
print({k:v for k,v in qa.items() if k!='archive_sha256'})
