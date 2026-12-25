import pandas as pd,numpy as np,zipfile,itertools
from scipy.stats import t
z=zipfile.ZipFile('raw/cgps.zip')
m=pd.read_csv(z.open(next(k for k in z.namelist() if 'metadata' in k.lower())),encoding_errors='replace')
a=pd.read_csv('bio/c_tracks.csv').query('year==2018').merge(m,left_on='dep',right_on='Dep_ID',validate='many_to_one')
a['clutch']=a['Nest_on_dep [b]'].str.extract(r'^Eggs - ([12])$')[0]
a['return_code']=a.Nest_on_return
a['zero']=a.return_code.eq('0')
a['day']=(pd.to_datetime(a.Date_deployed,dayfirst=True)-pd.Timestamp('2018-12-01')).dt.days+1
a=a.dropna(subset=['clutch'])
a['change']=a.final-a.initial
a[['dep','seconds','clutch','return_code','day','hours','q95','rmax','change','flagged']].to_csv('bio/egg_records.csv',index=False)
def contrast(b,col,exact=False):
 vals=[];obs=0;n=0
 for _,d in b.groupby('clutch'):
  k=int(d.zero.sum());v=d[col].to_numpy()
  if not k:continue
  if k==len(v):return np.nan,np.nan
  n+=k;obs+=k*(v[d.zero].mean()-v[~d.zero].mean())
  if exact:
   sums=np.array([sum(i) for i in itertools.combinations(v,k)])
   vals.append(sums-k*(v.sum()-sums)/(len(v)-k))
 if not n:return np.nan,np.nan
 p=np.mean(np.abs([sum(i) for i in itertools.product(*vals)])>=abs(obs)-1e-9) if exact else np.nan
 return obs/n,p
out=[]
for name,s in [('primary',a.query('seconds==300')),('tight',a.query('seconds==120')),('clean',a.query('seconds==300 & flagged==0'))]:
 b=s.dropna(subset=['return_code'])
 print(name,b.groupby('zero')[['q95','day','hours','rmax']].agg(['size','mean']).round(2))
 effect,p=contrast(b,'q95',True)
 loo=[contrast(b.drop(i),'q95')[0] for i in b[b.zero].index]
 out.append([name,len(b),b.zero.sum(),effect,p,min(loo),max(loo),contrast(b,'day')[0],contrast(b,'hours')[0]])
 if name=='primary':
  d=s.dropna(subset=['change']);x=d.q95/10;X=np.stack([np.ones(len(d)),x,d.clutch.eq('2')],1);df=len(d)-3
  beta=np.linalg.lstsq(X,d.change,rcond=None)[0]
  se=np.sqrt(np.linalg.inv(X.T@X)[1,1]*np.sum((d.change-X@beta)**2)/df)
  print(pd.crosstab(b.clutch,b.zero));print('Mass sensitivity',len(d),beta[1]+np.array([0,-1,1])*se*t.ppf(.975,df))
res=pd.DataFrame(out,columns='set n zeros depth_diff exact_p loo_min loo_max start_diff_days hours_diff'.split())
print(res.round(4));res.to_csv('bio/nest_results.csv',index=False)
# Post-hoc description of common dates. No testing after seeing the difference in timing.
early=a.query('seconds==300 & day<=13').dropna(subset=['return_code'])
print(early.groupby('zero')[['hours','rmax','q95']].agg(['size','mean']).round(2))
print('Early clutch-standardised differences', {v:contrast(early,v)[0] for v in ['q95','hours','rmax']})
