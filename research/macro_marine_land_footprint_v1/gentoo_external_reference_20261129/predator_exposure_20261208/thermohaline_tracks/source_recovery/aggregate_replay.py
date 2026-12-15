"""Combine executed primary panel replays; aggregate masses before ratios, never impute undefined."""
from pathlib import Path
import pandas as pd,numpy as np,json
P=Path(__file__).resolve().parent
A=pd.read_csv(P/'bas/model.csv');B=pd.read_csv(P/'raatd/model.csv');C=pd.read_csv(P/'petrel_model.csv');C['panel']='NPDC restricted petrel'
D=pd.concat([A,B,C],ignore_index=True);assert len(D)==11*27*2 and D.model.nunique()==27 and D.institution.nunique()==16 and not D.duplicated(['panel','model','cohort']).any()
assert D.groupby(['panel','cohort']).model.nunique().eq(27).all()
for scenario in ['moderate','high']:
 np.testing.assert_allclose(D[scenario+'_joint_loss'],D[scenario+'_scalar_union']+D[scenario+'_joint_only'],atol=1e-12)
E=D.groupby(['panel','cohort']).mean(numeric_only=True)
for scenario in ['moderate','high']:
 for metric in ['disjoint','distance']:E[scenario+'_'+metric]=E[scenario+'_'+metric+'_mass']/E.paired
rows=[];error=[]
for line in (P/'figure3_source_table.md').read_text().splitlines()[2:]:
 if not line.strip():continue
 label,*pairs=[x.strip() for x in line.strip().strip('|').split('|')];v=[float(z) for p in pairs for z in p.split('/')];a=E.loc[(label,'used')];b=E.loc[(label,'available')];z=D.query('panel==@label and cohort=="used"');delta=z.high_distance-z.moderate_distance
 row=[label,100*a.paired,100*b.paired,100*a.moderate_disjoint,100*a.high_disjoint,100*b.moderate_disjoint,100*b.high_disjoint,a.moderate_distance,a.high_distance,b.moderate_distance,b.high_distance,int((delta>1e-10).sum()),int(delta.notna().sum())];assert not (delta< -1e-10).any();assert row[-2:]==[int(v[-2]),int(v[-1])];error.extend(abs(np.array(row[1:-2])-v[:-2]));rows.append(row)
cols=['panel','paired_used','paired_available','disjoint_used_moderate','disjoint_used_high','disjoint_available_moderate','disjoint_available_high','distance_used_moderate','distance_used_high','distance_available_moderate','distance_available_high','positive_distance_models','defined_distance_models']
F=pd.DataFrame(rows,columns=cols);assert len(F)==11 and max(error)<.00501
for k in ['disjoint','distance']:
 for cohort in ['used','available']:
  F[f'{k}_{cohort}_increment']=F[f'{k}_{cohort}_high']-F[f'{k}_{cohort}_moderate'];assert (F[f'{k}_{cohort}_increment']>0).all()
 F[f'{k}_relative_increment']=F[f'{k}_used_increment']-F[f'{k}_available_increment']
assert (F.disjoint_relative_increment>0).sum()==5 and (F.distance_relative_increment>0).sum()==7
F['undefined_distance_models']=27-F.defined_distance_models;F['tied_distance_models']=F.defined_distance_models-F.positive_distance_models
assert F[['positive_distance_models','tied_distance_models','undefined_distance_models']].sum().tolist()==[74,206,17]
q=[json.loads((P/x/'qa.json').read_text()) for x in ['bas','raatd']];q0=json.loads((P/'petrel_qa.json').read_text());assert all(x['status']=='NUMERIC_REPLAY_PASS' for x in q) and q0['status']=='REPLAY_PASS'
assert sum(x['support']['retained_histories'] for x in q)==190 and sum(x['support']['total_matched_points'] for x in q)==24953
qa=dict(status='ALL_11_PRIMARY_PANELS_REPLAYED',models=27,panels=11,model_cohort_rows=len(D),rounded_values=len(error),max_rounded_receipt_error=float(max(error)),sphere_checks=sum(x['sphere_checks'] for x in q)+q0['sphere_checks'],positive_tied_undefined=[74,206,17],penguin_histories=190,penguin_matched_points=24953,petrel_birds=78,petrel_points=15438,positive_relative_disjoint_panels=5,positive_relative_distance_panels=7,bas_archive_identity='CURRENT_RELEASE_STABLE_MEMBERS_NOT_OLD_WRAPPER_IDENTITY')
D.to_csv(P/'figure3_model_replay.csv',index=False);E.to_csv(P/'figure3_ensemble_replay.csv');F.to_csv(P/'figure3_panel_replay.csv',index=False);(P/'figure3_qa.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2));print(F[['panel','disjoint_relative_increment','distance_relative_increment']].to_string(index=False))
