import numpy as np,pandas as pd,json
from pathlib import Path
O=Path(__file__).parent; C=O/'checkpoints'
models=['FGOALS-g3','MPI-ESM1-2-LR','CIESM','BCC-CSM2-MR','CESM2','EC-Earth3','EC-Earth3-Veg-LR','MRI-ESM2-0','CanESM5','CanESM5-CanOE','CESM2-WACCM','CMCC-CM2-SR5','HadGEM3-GC31-LL']
D=pd.concat([pd.read_csv(C/(m+'_tile.csv')) for m in models],ignore_index=True);S=pd.concat([pd.read_csv(C/(m+'_support.csv')) for m in models],ignore_index=True)
qa0=[json.loads((C/(m+'_qa.json')).read_text()) for m in models];hashes={}
for a in qa0:
 for k,v in a['archive_sha256'].items():
  if k in hashes:assert hashes[k]==v
  hashes[k]=v
assert len(hashes)==15 and not D.duplicated(['model','tile','radius','scenario']).any() and not S.duplicated(['model','tile','radius']).any()
assert len(D)==13*38*4*2 and len(S)==13*38*4
D.to_csv(O/'figure4_tile.csv',index=False);S.to_csv(O/'figure4_support.csv',index=False)
cols=['fixed_loss','cap50_loss','cap100_loss','deeper_only','shallower_only','both','adj_lower_only','adj_upper_only','adj_delta']
M=D.groupby(['model','scenario','radius'],as_index=False)[cols].mean();M.to_csv(O/'figure4_model.csv',index=False)
E=M.groupby(['scenario','radius'],as_index=False)[cols].mean();E.to_csv(O/'figure4_ensemble.csv',index=False)
# Compare independent published aggregate receipt at four decimal percent rounding.
published={'ssp245':[[44.8119,20.5168,14.2024],[10.1323,.9006,.6843],[2.0468,0,0],[.6155,0,0]],'ssp585':[[71.1727,46.3007,29.5267],[40.8862,7.5701,4.0027],[26.4354,.4753,.1488],[4.6266,.1573,0]]}
err=[]
for e,vals in published.items():
 actual=E.query('scenario==@e').sort_values('radius')[cols[:3]].to_numpy()*100
 err.extend(abs(actual-np.array(vals)).ravel())
assert max(err)<=0.000051,max(err)
for e,u,l in [('ssp585',.030897,11.137519),('ssp245',.117186,18.292377)]:
 x=E.query('scenario==@e and radius==100').iloc[0];assert abs(x.adj_upper_only*100-u)<.000001 and abs(x.adj_lower_only*100-l)<.000001
qa=dict(archive_sha256=hashes,internal_member_checks_including_repeated_shared_archives=sum(x['internal_member_checks'] for x in qa0),independent_distance_checks=sum(x['independent_distance_checks'] for x in qa0),prior_stage2_tile_comparisons=sum(x['prior_stage2_tile_comparisons'] for x in qa0),prior_stage2_tile_max_error=max(x['prior_stage2_tile_max_error'] for x in qa0),published_aggregate_max_error_pp=float(max(err)),rows=len(D),support_rows=len(S),model_rows=len(M),ensemble_rows=len(E))
(O/'qa.json').write_text(json.dumps(qa,indent=2));print(E.to_string(index=False));print(qa)
