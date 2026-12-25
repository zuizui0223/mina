"""Combine the original verified aggregate and two exact-source retries."""
import sys
from pathlib import Path
import pandas as pd
import numpy as np
import hashlib,zipfile
p=Path(sys.argv[1]); o=Path(sys.argv[2]);o.mkdir(exist_ok=True,parents=True)
pins={17834336290:"cce7a5b3c9644c332db1184949c4bcda8327b2ded5df4623b6cbf7f7ce6f9d6d",17836207263:"abeeedf5b43d045f30bb39998dbef980e11b7919759fadf3c42aa58bd476019b",17836393788:"5f8eb2799dacf44e5188df9ed450f662825cfb5317a330920481e8070067c91b"}
z={}
for i,h in pins.items():
 b=p/f"{i}.zip";assert hashlib.sha256(b.read_bytes()).hexdigest()==h
 z[i]=zipfile.ZipFile(b)
def read(i,n):return pd.read_csv(z[i].open(n))
a=17834336290
d=pd.concat([read(a,"tile_all.csv"),read(17836207263,"tile_recovery.csv"),read(17836393788,"tile_recovery.csv")],ignore_index=True)
keys=["model","scenario","tile","label","method"]
assert not d[d.status=="SCORED"].duplicated(keys).any()
assert d.groupby(["model","scenario"]).ngroups==39
d.groupby(["model","scenario","label","status"]).tile.nunique().reset_index(name="tiles").to_csv(o/"support.csv",index=False)
s=d[d.status=="SCORED"].copy()
assert s.groupby(["model","scenario","label","method"]).tile.nunique().eq(38).all()
assert s.groupby(["model","scenario"]).ngroups==39
m=s.groupby(["model","scenario","label","method"],as_index=False)[[c for c in s if c=="baseline_loss" or c.startswith(("residual_","recovered_","capref_"))]+["warming"]].mean()
m.to_csv(o/"model_all.csv",index=False)
m=m.query("method=='SD1'")
calendar=m[m.label.str.startswith("calendar_")]
assert calendar.groupby(["scenario","label"]).model.nunique().eq(13).all()
labels=["gwl_1.5","gwl_2","gwl_3","gwl_4"]
h=m.query("scenario=='ssp585' and label in @labels")
h=h[h.model.isin(h.groupby("model").label.nunique().loc[lambda x:x==4].index)]
assert h.model.nunique()==10
w=read(a,"woa_bias_summary.csv").query("field=='mn'")
def obs(g):
 return pd.Series(dict(n=g.n.sum(),T_RMSE=np.sqrt(np.average(g.T_RMSE**2,weights=g.n)),S_RMSE=np.sqrt(np.average(g.S_RMSE**2,weights=g.n)),T_bias=np.average(g.T_bias,weights=g.n),S_bias=np.average(g.S_bias,weights=g.n)))
r=w.groupby("model").apply(obs,include_groups=False)
assert len(r)==13 and w.n.sum()==4747
r["rank_sum"]=r.T_RMSE.rank()+r.S_RMSE.rank()
r=r.sort_values(["rank_sum","T_RMSE"])
r.to_csv(o/"woa_13.csv")
best=r[r.index.isin(h.model.unique())].head(5).index
def summary(x,keys):
 c=["warming","baseline_loss","residual_depth50","residual_depth100","recovered_depth100","capref_loss","capref_depth25_recovered","capref_radius25_recovered"]
 a=x.groupby(keys)[c].mean()
 for col in ["baseline_loss","residual_depth100"]:
  a[col+"_min"]=x.groupby(keys)[col].min();a[col+"_max"]=x.groupby(keys)[col].max()
 a["models"]=x.groupby(keys).model.nunique()
 a["conditional_recovery"]=a.recovered_depth100/a.baseline_loss.replace(0,np.nan)
 return a
for name,x,k in [("calendar_13",calendar,["scenario","label"]),("gwl_10",h,["label"]),("gwl_low_error5",h[h.model.isin(best)],["label"])]:
 summary(x,k).to_csv(o/f"{name}.csv")
calendar.to_csv(o/"calendar_model.csv",index=False)
h.to_csv(o/"gwl_model.csv",index=False)
print("Rows",d.status.value_counts().to_dict(),"models",m.model.nunique(),"low-error",list(best))
print(summary(calendar,["scenario","label"]).loc[(slice(None),"calendar_2081"),:].to_string())
