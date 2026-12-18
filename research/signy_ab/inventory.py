from pathlib import Path
import zipfile,pandas as pd,numpy as np,sys
sys.path.insert(0,'bio')
from tracks import read
with zipfile.ZipFile('raw/cgps.zip') as z:
 m=pd.read_csv(z.open(next(k for k in z.namelist() if 'metadata' in k.lower())),encoding_errors='replace')
 print('metadata fields',list(m))
 m=m[m.Dep_ID.str.startswith('SIC',na=False)]
 for k in m:
  if any(s in k.lower() for s in ['logger','tdr','model','instrument','resolution','type','tag','frequency','interv','press','utc']) and m[k].nunique()<15:print(k,m[k].unique()[:15])
rows=[]
for f in sorted(Path('raw/sic').glob('SIC*.csv')):
 df=pd.read_csv(f,usecols=[0,1,2],low_memory=False)
 t=pd.to_datetime(df.iloc[:,0],format='mixed',errors='coerce').dropna().sort_values().drop_duplicates()
 if not len(t): continue
 dt=np.diff(t.array.asi8)/1e9
 v=pd.to_numeric(df.iloc[:,1],errors='coerce').dropna()
 step=np.diff(np.unique(v.round(5)))
 rows.append(dict(year=t.iloc[0].year-int(t.iloc[0].month<7),header='|'.join(df.columns),median_s=np.median(dt),gaps=(dt>1.5).sum(),min_step=step.min() if step.size else np.nan))
r=pd.DataFrame(rows)
print(r.groupby(['year','header','median_s']).agg({'gaps':['size','sum'],'min_step':['min','max']}).to_string())
