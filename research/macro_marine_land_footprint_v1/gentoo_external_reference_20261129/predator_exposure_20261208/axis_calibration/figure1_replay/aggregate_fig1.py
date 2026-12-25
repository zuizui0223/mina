"""Aggregate all 27 verified model checkpoints and replay Figure 2 SD1 partition."""
import json,hashlib
from pathlib import Path
import numpy as np,pandas as pd
O=Path(__file__).parent; C=O/'checkpoints'; names=pd.read_csv(O/'input_manifest.csv').model.tolist();assert len(names)==27
cols=['sic_loss','sst_loss','sss_loss','scalar_union','joint_only','joint_loss','joint_match']
D=pd.concat([pd.read_csv(C/(m+'_tile.csv.gz')) for m in names],ignore_index=True)
assert len(D)==27*1346*5*3 and not D.duplicated(['model','tile','period','scale']).any() and D.institution.nunique()==16
assert D.groupby(['model','period','scale']).tile.nunique().eq(1346).all()
assert np.isfinite(D[cols]).all().all() and (D[cols]>=0).all().all() and (D[cols]<=1+1e-12).all().all()
np.testing.assert_allclose(D.scalar_union+D.joint_only,D.joint_loss,atol=1e-12)
np.testing.assert_allclose(D.joint_loss+D.joint_match,1,atol=1e-12)
assert (D[['sic_loss','sst_loss','sss_loss']].max(axis=1)<=D.scalar_union+1e-12).all()
assert (D.sort_values('scale').groupby(['model','tile','period'])['joint_loss'].diff().fillna(0)<=1e-12).all()
M=D.groupby(['model','institution','period','scale'],as_index=False)[cols].mean(); E=M.groupby(['period','scale'],as_index=False)[cols].mean()
# Exact figure 2 overlap at original tile grain (within roundoff).
F=pd.read_csv(O.parent/'mina_v08_fig2'/'figure2_tile.csv.gz');err=[]
for period,prefix in [('ssp245_late','mod'),('ssp585_late','high')]:
 x=D.query('period==@period and scale==1').merge(F,on=['model','institution','tile'],validate='one_to_one');assert len(x)==36342
 for a,b in [('scalar_union','union3'),('joint_only','joint_only3'),('joint_loss','joint_loss3')]:
  err.append(np.abs(x[a].to_numpy()-x[prefix+'_'+b].to_numpy()));
assert max(map(np.max,err))<1e-12
# Compare earlier rounded results in axis_calibration/RESULT.md and manuscript v0.8.
ref=[('historical_split',1,'joint_loss',.74),('historical_split',1,'joint_only',.60),('ssp245_mid',1,'joint_loss',3.20),('ssp585_mid',1,'joint_loss',5.25),('ssp245_late',1,'joint_loss',10.50),('ssp585_late',1,'joint_loss',30.44),('ssp245_late',1,'joint_only',6.70),('ssp585_late',1,'joint_only',16.19),('ssp585_late',.5,'joint_loss',52.45),('ssp585_late',.5,'joint_only',29.85),('ssp585_late',2,'joint_loss',10.63),('ssp585_late',2,'joint_only',4.36)]
errs=[]
for p,s,c,v in ref:
 val=100*E.query('period==@p and scale==@s')[c].iloc[0];errs.append(abs(val-v))
assert max(errs)<.00501,errs
X=M.query('scale==1').pivot(index='model',columns='period',values=['joint_loss','joint_only']); delta=X['joint_loss']['ssp585_late']-X['joint_loss']['ssp245_late']; assert (delta>0).all()
Q=[json.loads((C/(m+'_qa.json')).read_text()) for m in names]; assert [q['model'] for q in Q]==names
# The archived baseline FGOALS calculation (NumPy) was compared to compiled minima in the actual run.
if (O/'FGOALS_reference.csv.gz').exists():
 pd.testing.assert_frame_equal(pd.read_csv(O/'FGOALS_reference.csv.gz'),pd.read_csv(C/'FGOALS-g3_tile.csv.gz'),check_exact=True)
D.to_csv(O/'figure1_tile.csv.gz',index=False,compression={'method':'gzip','mtime':0}); M.to_csv(O/'figure1_model.csv',index=False); E.to_csv(O/'figure1_ensemble.csv',index=False)
qa=dict(models=27,institutions=16,tiles=1346,rows=len(D),model_rows=len(M),ensemble_rows=len(E),archive_pins=55,member_hash_checks=sum(q['member_hash_checks'] for q in Q),direct_distance_minima_checks=sum(q['direct_distance_minima_checks'] for q in Q),figure2_overlap_values=sum(x.size for x in err),figure2_max_abs_error=float(max(map(np.max,err))),rounded_receipts=len(ref),max_receipt_error_pp=float(max(errs)),late_joint_loss_positive_models=int((delta>0).sum()),late_joint_only_positive_models=int((X['joint_only']['ssp585_late']>X['joint_only']['ssp245_late']).sum()),compiled_numpy_full_rows_exact=20190 if (O/'FGOALS_reference.csv.gz').exists() else None)
(O/'qa.json').write_text(json.dumps(qa,indent=2));print(E.to_string(index=False));print(json.dumps(qa,indent=2))
