"""Post-result exploratory paired diagnostics: no additional climate extraction."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
p=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
m=pd.read_csv(p).query("method=='SD1'")
cols=['model','warming','baseline_loss','residual_depth100']
comparisons=[
 ('high_first2_vs_low_late',"scenario=='ssp585' and label=='gwl_2'","scenario=='ssp126' and label=='calendar_2081'"),
 ('low_2061_vs_2081',"scenario=='ssp126' and label=='calendar_2061'","scenario=='ssp126' and label=='calendar_2081'"),
 ('high_vs_low_first2',"scenario=='ssp585' and label=='gwl_2'","scenario=='ssp126' and label=='gwl_2'")]
pairs=[];summary=[]
def summarise(name,tag,b):
 d={'comparison':name,'subset':tag,'n':len(b)}
 for k in cols[1:]:
  t=b['delta_'+k]
  d.update({k+'_a':b[k+'_a'].mean(),k+'_b':b[k+'_b'].mean(),k+'_mean_delta':t.mean(),k+'_median_delta':t.median(),k+'_positive':int((t>1e-12).sum()),k+'_negative':int((t< -1e-12).sum())})
 return d
for name,q1,q2 in comparisons:
 a=m.query(q1)[cols].merge(m.query(q2)[cols],on='model',suffixes=('_a','_b'),validate='one_to_one')
 for k in cols[1:]:a['delta_'+k]=a[k+'_b']-a[k+'_a']
 a.insert(0,'comparison',name);pairs.append(a)
 summary.append(summarise(name,'all_common',a))
 for tol in [.1,.2,.25,.5]:summary.append(summarise(name,f'abs_delta_T_le_{tol}',a[abs(a.delta_warming)<=tol]))
 for mod in a.model:summary.append(summarise(name,'leave_'+mod,a[a.model!=mod]))
 if name=='low_2061_vs_2081':
  summary.append(summarise(name,'omit_CESM2_FGOALS_descriptive',a[~a.model.isin(['CESM2','FGOALS-g3'])]))
pd.concat(pairs).to_csv(out/'path_model_pairs.csv',index=False)
pd.DataFrame(summary).to_csv(out/'path_summary.csv',index=False)
print(pd.DataFrame(summary).query("subset in ['all_common','abs_delta_T_le_0.1','omit_CESM2_FGOALS_descriptive']")[['comparison','subset','n','warming_mean_delta','baseline_loss_mean_delta','baseline_loss_median_delta','baseline_loss_positive','residual_depth100_mean_delta','residual_depth100_positive']].to_string(index=False))
