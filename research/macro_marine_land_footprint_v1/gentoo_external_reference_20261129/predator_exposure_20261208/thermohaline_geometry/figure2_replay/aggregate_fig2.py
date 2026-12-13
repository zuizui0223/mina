"""Assemble verified archived-input scores; compare to frozen published receipts."""
import json,hashlib
from pathlib import Path
import numpy as np,pandas as pd
O=Path(__file__).parent;C=O/'checkpoints'; manifest=pd.read_csv(O/'input_manifest.csv'); names=manifest.model.tolist()
D=pd.concat([pd.read_csv(C/f'{m}_tile.csv') for m in names],ignore_index=True)
assert len(D)==27*1346 and not D.duplicated(['model','tile']).any() and D.groupby('model').tile.nunique().eq(1346).all()
assert D.institution.nunique()==16
cols=[c for c in D if c not in ['model','institution','tile']];assert np.isfinite(D[cols]).all().all()
for s in ['mod','high']:
 np.testing.assert_allclose(D[[f'{s}_ts_union',f'{s}_ts_disjoint',f'{s}_ts_joint']].sum(axis=1),1,atol=1e-12)
 np.testing.assert_allclose(D[f'{s}_joint_loss3'],D[f'{s}_union3']+D[f'{s}_joint_only3'],atol=1e-12)
 np.testing.assert_allclose(D[f'{s}_joint_only3'],D[f'{s}_empty_pair']+D[f'{s}_triple_only'],atol=1e-12)
 assert (D[f'{s}_paired_disjoint_mass']<=D.paired+1e-12).all()
M=D.groupby(['model','institution'],as_index=False)[cols].mean(); E=M[cols].mean().to_dict()
for s in ['mod','high']:
 M[f'{s}_paired_disjoint']=M[f'{s}_paired_disjoint_mass']/M.paired; M[f'{s}_paired_distance']=M[f'{s}_paired_distance_mass']/M.paired
 E[f'{s}_paired_disjoint']=E[f'{s}_paired_disjoint_mass']/E['paired'];E[f'{s}_paired_distance']=E[f'{s}_paired_distance_mass']/E['paired']
M['delta_disjoint_pp']=100*(M.high_paired_disjoint-M.mod_paired_disjoint);M['delta_distance_km']=M.high_paired_distance-M.mod_paired_distance
E['delta_disjoint_pp']=100*(E['high_paired_disjoint']-E['mod_paired_disjoint']);E['delta_distance_km']=E['high_paired_distance']-E['mod_paired_distance']
# Published receipts rounded percentages (4 or 5 decimals) and distance (3 decimals).
published={'mod_ts_union':3.2589,'high_ts_union':12.6889,'mod_ts_disjoint':5.3369,'high_ts_disjoint':13.8236,'mod_ts_joint':91.4042,'high_ts_joint':73.4876,'paired':87.2326,'mod_paired_disjoint':2.9188,'high_paired_disjoint':15.7687,'mod_ice_temp':.5320,'high_ice_temp':1.1170,'mod_ice_salt':3.0787,'high_ice_salt':8.0992,'mod_temp_salt':5.1538,'high_temp_salt':13.3596,'mod_empty_pair':6.5384,'high_empty_pair':15.9310,'mod_triple_only':.1614,'high_triple_only':.2632,'T_high_S_mod':10.1424,'T_mod_S_high':7.7966,'mean_only':12.2361,'residual_only':6.5594,'mod_joint_only3':6.69985,'high_joint_only3':16.19421}
errors={k:100*E[k]-v for k,v in published.items()}; distances={k:E[k]-v for k,v in {'mod_paired_distance':3.113,'high_paired_distance':23.782}.items()}
print('published percentage comparison:',errors);print('distance comparison:',distances)
print('27 model signs',int((M.delta_disjoint_pp>0).sum()),int((M.delta_distance_km>0).sum()));print('ranges',M.delta_disjoint_pp.agg(['min','max']).to_dict(),M.delta_distance_km.agg(['min','max']).to_dict())
assert max(map(abs,errors.values()))<=.000055,errors
assert max(map(abs,distances.values()))<=.00055,distances
assert (M.delta_disjoint_pp>0).all() and (M.delta_distance_km>0).all()
for t,a,b in [('TS','T_high_S_mod','T_mod_S_high'),('mean_residual','mean_only','residual_only')]:
 for df in [M]:
  df[t+'_component1_pp']=50*((df[a]-df.mod_ts_disjoint)+(df.high_ts_disjoint-df[b]))
  df[t+'_component2_pp']=50*((df[b]-df.mod_ts_disjoint)+(df.high_ts_disjoint-df[a]))
  np.testing.assert_allclose(df[t+'_component1_pp']+df[t+'_component2_pp'],100*(df.high_ts_disjoint-df.mod_ts_disjoint),atol=1e-12)
 for k in ['component1_pp','component2_pp']:E[t+'_'+k]=float(M[t+'_'+k].mean())
Q=[json.loads((C/f'{m}_qa.json').read_text()) for m in names];assert [q['model'] for q in Q]==names
qa={'models':27,'institutions':16,'tiles':1346,'tile_model_rows':len(D),'archive_zip_pins':55,'model_archive_member_hash_checks':sum(q['member_hash_checks'] for q in Q),'raw_boolean_comparisons':sum(q['direct_boolean_checks'] for q in Q),'direct_spherical_distance_comparisons':sum(q['sphere_checks'] for q in Q),'percentage_receipt_errors_pp':errors,'max_receipt_error_pp':max(map(abs,errors.values())),'distance_receipt_errors_km':distances,'delta_distance_range_km':[float(M.delta_distance_km.min()),float(M.delta_distance_km.max())],'both_model_positive_counts':27,'scale':'annual SD1, 1000km, fixed 1995–2014 reference, late century DJF'}
D.to_csv(O/'figure2_tile.csv.gz',index=False,compression={'method':'gzip','mtime':0});M.to_csv(O/'figure2_model.csv',index=False);pd.DataFrame([E]).to_csv(O/'figure2_ensemble.csv',index=False);pd.DataFrame([dict(model=q['model'],sic=q['tolerance'][0],sst=q['tolerance'][1],sss=q['tolerance'][2]) for q in Q]).to_csv(O/'figure2_scales.csv',index=False);(O/'qa.json').write_text(json.dumps(qa,indent=2)); print(json.dumps(qa,indent=2))
