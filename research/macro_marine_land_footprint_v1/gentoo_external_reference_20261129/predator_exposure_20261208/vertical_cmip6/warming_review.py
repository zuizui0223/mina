"""Reproduce descriptive review from verified run 51744476877 aggregate."""
import sys
from pathlib import Path
import pandas as pd
import numpy as np

p=Path(sys.argv[1])
o=Path(sys.argv[2])
o.mkdir(parents=True,exist_ok=True)
m=pd.read_csv(p/"model_available.csv").query("method=='SD1'")
labels=["gwl_1.5","gwl_2","gwl_3","gwl_4"]
h=m.query("scenario=='ssp585' and label in @labels")
common=h.groupby("model").label.nunique()
h=h[h.model.isin(common[common==4].index)].copy()
assert h.model.nunique()==10
metrics=["warming","baseline_loss","residual_depth50","residual_depth100","recovered_depth100","capref_loss","capref_depth25_recovered","capref_radius25_recovered"]
def summarize(d,keys):
    a=d.groupby(keys)[metrics].mean()
    a["models"]=d.groupby(keys).model.nunique()
    a["models_with_loss"]=d.groupby(keys).baseline_loss.apply(lambda x:(x>0).sum())
    a["models_with_residual100"]=d.groupby(keys).residual_depth100.apply(lambda x:(x>0).sum())
    a["conditional_depth100"]=a.recovered_depth100/a.baseline_loss.replace(0,np.nan)
    return a
summarize(h,["label"]).to_csv(o/"warming_common10.csv")
h.to_csv(o/"warming_common10_models.csv",index=False)
loo=[]
for mod in sorted(h.model.unique()):
    x=summarize(h[h.model!=mod],["label"])
    loo.append(dict(omitted=mod,delta_residual_4_minus_1p5=x.loc["gwl_4","residual_depth100"]-x.loc["gwl_1.5","residual_depth100"],delta_baseline_4_minus_1p5=x.loc["gwl_4","baseline_loss"]-x.loc["gwl_1.5","baseline_loss"]))
pd.DataFrame(loo).to_csv(o/"warming_common10_LOO.csv",index=False)
e=pd.read_csv(p/"model_common_three_ssp.csv").query("method=='SD1' and label.str.startswith('calendar_')",engine="python")
assert e.model.nunique()==11
summarize(e,["label","scenario"]).to_csv(o/"calendar_common11.csv")
w=pd.read_csv(p/"woa_bias_summary.csv").query("field=='mn'")
def summarize_woa(g):
    return pd.Series(dict(n=g.n.sum(),T_RMSE=np.sqrt(np.average(g.T_RMSE**2,weights=g.n)),S_RMSE=np.sqrt(np.average(g.S_RMSE**2,weights=g.n)),T_bias=np.average(g.T_bias,weights=g.n),S_bias=np.average(g.S_bias,weights=g.n)))
s=w.groupby("model").apply(summarize_woa,include_groups=False)
assert len(s)==13 and w.n.sum()==4747
s["rank_sum"]=s.T_RMSE.rank()+s.S_RMSE.rank()
s=s.sort_values(["rank_sum","T_RMSE"])
s.to_csv(o/"woa_13_pooled.csv")
best=s[s.index.isin(h.model.unique())].head(5).index
summarize(h[h.model.isin(best)],["label"]).to_csv(o/"warming_low_error5_exploratory.csv")
print("Common 10:",sorted(h.model.unique()),"low-error subset:",list(best))
