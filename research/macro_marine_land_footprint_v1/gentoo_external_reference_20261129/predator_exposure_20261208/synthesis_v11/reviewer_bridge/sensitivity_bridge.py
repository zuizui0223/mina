from pathlib import Path
import pandas as pd,numpy as np
P=Path(__file__).resolve().parent
M=pd.read_csv(P/'bridge_model.csv'); R=pd.read_csv(P/'TableS6_CMIP6_model_roster.csv').rename(columns={'source_id':'model','institution_id':'institution'})
M=M.merge(R[['model','institution']],on='model',validate='many_to_one');assert M.institution.nunique()==10 and M.model.nunique()==13
out=[]
for r in [100,1000]:
 a=M.query('ref=="shallow" and radius==@r and scenario=="ssp585"')
 for label,z in [('model_equal',a),('omit_MRI',a.query('model!="MRI-ESM2-0"')),('institution_equal',a.groupby('institution',as_index=False).mean(numeric_only=True))]:
  out.append(dict(radius=r,weight=label,n=len(z),split_pct=100*z.split.mean(),split_deep_only_pct=100*z.split_deep_only.mean(),cap100_loss_pct=100*z.cap100_loss.mean(),conditional_split_recovery_pct=100*z.split_recovered.sum()/z.split.sum()))
 assert len(a)==13
 print(r,'largest contribution',a.loc[a.split_deep_only.idxmax(),'model'],a.split_deep_only.max()/a.split_deep_only.sum(),'LOO range',100*(a.split_deep_only.sum()-a.split_deep_only.max())/12,100*(a.split_deep_only.sum()-a.split_deep_only.min())/12)
S=pd.DataFrame(out);S.to_csv(P/'bridge_sensitivity.csv',index=False);print(S.to_string(index=False))
