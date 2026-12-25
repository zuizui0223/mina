"""Reaggregate archived surface cohorts and construct source/version crosswalk. No new climate scoring."""
from pathlib import Path
import sys, hashlib, json, zipfile, io
import pandas as pd
import numpy as np
R=Path(sys.argv[1]); O=Path(__file__).resolve().parent
pins={'mina_v08_figure2_replay.zip':'fdd37c862fa206f931b8400ecaa39f6b98da23a6f1417132c2a7fdfa7a8a9339','regional_frame.zip':'13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060','surface_catalog_original.zip':'eae51a0c9d9307654e95ba0feee5756095143970100715c6f15293a26f6bfc47','vertical_inventory_original.zip':'7cde44d958bf402e0abd06b23e6a7b817d717330e145a83020536fbd0084a3d1','mina_v09_supplement.zip':'628f8041e123b0557910a59df370cad7af1a8ef7622effc7096ae4f56c27a57f'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def op(n):
 p=R/n;assert sha(p)==pins[n],(n,sha(p)); z=zipfile.ZipFile(p);assert z.testzip() is None
 if 'SHA256SUMS' in z.namelist():
  for l in z.read('SHA256SUMS').decode().splitlines():
   h,f=l.split(maxsplit=1);assert hashlib.sha256(z.read(f.removeprefix('./'))).hexdigest()==h
 return z
with op('mina_v08_figure2_replay.zip') as z:
 D=pd.read_csv(io.BytesIO(z.read('figure2_tile.csv.gz')),compression='gzip'); M=pd.read_csv(z.open('input_manifest.csv'))
with op('regional_frame.zip') as z:F=pd.read_csv(z.open('opportunity_tiles.csv')).query('band_km==5')
assert len(F)==1722 and F.tile.is_unique and len(D)==36342 and not D.duplicated(['model','tile']).any()
assert D.model.nunique()==27 and D.institution.nunique()==16
D=D.merge(F[['tile','lon','recorded_modern']],on='tile',validate='many_to_one');assert D.tile.nunique()==1346
cols=['paired','mod_paired_disjoint_mass','high_paired_disjoint_mass','mod_paired_distance_mass','high_paired_distance_mass']
models=[];summary=[]
for name,d,n in [('all_coast',D,1346),('recorded_penguin',D[D.recorded_modern.eq(1)],108),('east_30_150E',D[D.lon.between(30,150)],339)]:
 assert d.groupby('model').tile.nunique().eq(n).all(),(name,d.tile.nunique())
 m=d.groupby(['model','institution'],as_index=False)[cols].mean();m['cohort']=name
 for p in ['mod','high']:
  for k in ['disjoint','distance']:m[p+'_'+k]=m[p+'_paired_'+k+'_mass']/m.paired.replace(0,np.nan)
 for k in ['disjoint','distance']:m['delta_'+k]=m['high_'+k]-m['mod_'+k]
 e=m[cols].mean();row=dict(cohort=name,tiles=n,models=len(m),paired_pct=100*e.paired)
 for p in ['mod','high']:
  row[p+'_disjoint_pct']=100*e[p+'_paired_disjoint_mass']/e.paired;row[p+'_distance_km']=e[p+'_paired_distance_mass']/e.paired
 for k in ['disjoint','distance']:
  delta=m['delta_'+k];row[k+'_positive']=int((delta>1e-10).sum());row[k+'_negative']=int((delta< -1e-10).sum());row[k+'_tied']=int((delta.abs()<=1e-10).sum());row[k+'_undefined']=int(delta.isna().sum())
 row['delta_disjoint_pp']=row['high_disjoint_pct']-row['mod_disjoint_pct'];row['delta_distance_km']=row['high_distance_km']-row['mod_distance_km'];summary.append(row);models.append(m)
E=pd.DataFrame(summary);assert abs(E.iloc[0].mod_disjoint_pct-2.9188)<.000051 and abs(E.iloc[0].high_disjoint_pct-15.7687)<.000051
E.to_csv(O/'TableS5_paired_surface_cohorts.csv',index=False);pd.concat(models).to_csv(O/'TableS5_model_cohorts.csv',index=False)
with op('surface_catalog_original.zip') as z:cat=json.loads(z.read('metadata_receipt.json'))
with op('vertical_inventory_original.zip') as z:inv=json.loads(z.read('inventory.json'))
with op('mina_v09_supplement.zip') as z:deep=pd.read_csv(z.open('TableS3_local_physical.csv')).model.unique().tolist()
assert len(deep)==13 and len(M)==27
src=[];si={r['zstore']:r for r in cat['stores']};expected={(v,e) for v in ['siconc','tos','sos'] for e in ['historical','ssp245','ssp585']}
for r in M.itertuples():
 p=R/('original_surface_geometry.zip' if r.model=='FGOALS-g3' else 'surface-'+r.model+'.zip');assert sha(p)==r.surface_sha256
 with zipfile.ZipFile(p) as z:rec=json.loads(z.read('receipt.json'))
 assert rec['model']==r.model and {(s['variable'],s['experiment']) for s in rec['sources']}==expected
 for s in rec['sources']:
  a=si[s['zstore']];assert a['metadata_sha256']==s['metadata_sha256'] and a['source_id']==r.model
  src.append(dict(scope='surface',**{k:a.get(k,'') for k in ['institution_id','source_id','experiment_id','member_id','table_id','variable_id','grid_label','version','zstore','metadata_sha256','tracking_id','units']},source_basis='exact executed model receipt and pinned catalogue'))
for m in deep:
 v=[s for s in inv['stores'] if s['source_id']==m and s['status']=='verified_metadata'];assert len(v)==6 and {(s['variable_id'],s['experiment_id']) for s in v}=={(a,b) for a in ['thetao','so'] for b in ['historical','ssp245','ssp585']}
 for a in v:src.append(dict(scope='depth',**{k:a.get(k,'') for k in ['institution_id','source_id','experiment_id','member_id','table_id','variable_id','grid_label','version','zstore','metadata_sha256','tracking_id','units']},source_basis='pinned inventory of 13 executed models; exact raw source download pending'))
S=pd.DataFrame(src);assert len(S)==321 and S.zstore.is_unique
S['dataset_id']=S.zstore.str.removeprefix('gs://cmip6/').str.rstrip('/').str.replace('/','.',regex=False)
S['license_policy']='CMIP6 WCRP CC BY 4.0 (2022-10-12; official current policy; individual citation pending)'
S.to_csv(O/'TableS6_CMIP6_source_versions.csv',index=False)
roster=S.groupby(['source_id','institution_id']).agg(surface_stores=('scope',lambda x:(x=='surface').sum()),depth_stores=('scope',lambda x:(x=='depth').sum()),members=('member_id',lambda x:';'.join(sorted(set(x))))).reset_index();assert len(roster)==27
roster.to_csv(O/'TableS6_CMIP6_model_roster.csv',index=False)
qa={'cohorts':len(E),'cohort_model_rows':len(pd.concat(models)),'surface_source_receipts':243,'depth_inventory_rows':78,'models':27,'institutions':16,'model_experiment_pairs':int(S[['source_id','experiment_id']].drop_duplicates().shape[0]),'surface_tracking_ids_present':int(S[S.scope=='surface'].tracking_id.fillna('').ne('').sum()),'input_pins':pins,'note':'Source version and receipt crosswalk; not DOI resolution or raw re-extraction. Cohort reaggregation of existing scores, not independent test.'};(O/'qa.json').write_text(json.dumps(qa,indent=2)+'\n');print(E.to_string(index=False));print(json.dumps(qa,indent=2))
