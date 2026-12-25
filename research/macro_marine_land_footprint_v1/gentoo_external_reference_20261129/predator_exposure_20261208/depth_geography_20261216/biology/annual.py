from tracks import *
from scipy.stats import t
def data(prefix,stem):
 z=zipfile.ZipFile(next(Path('raw').glob(prefix+'*.zip')))
 return pd.read_csv(z.open(next(k for k in z.namelist() if Path(k).name.startswith(stem))))
a=data('penguin_GLORYS','original')
a=a[(dist(a.latitude,a.longitude)<=100)&(a.original_source_4_GLORYS_months==4)]
cols=['mean_GLORYS_thetao_C','mean_GLORYS_salinity']
ids=['GLORYS_cell_y','GLORYS_cell_x']
g=a.groupby(['year']+ids)[cols]
print(a.site_id.nunique(),g.nunique().max())
b=g.mean().unstack(ids).dropna(axis=1)
assert b.shape[1]%2==0 and b.index.tolist()==list(range(1993,2021))
v=b.values.reshape(len(b),2,-1).transpose(0,2,1)
print(v.shape)
e=np.abs(v[:10].mean(0)[None,:,None,:]-v[:,None,:,:])/[.25,.1]
nearest=e.max(3).min(2)
split=(e.min(2)<=1).all(2)&(nearest>1)
env=pd.DataFrame(dict(year=b.index,unmatched_pp=(nearest>1).mean(1)*100,distance=nearest.mean(1),split_pp=split.mean(1)*100))
f=data('signy_pol','fixed').query('primary').merge(env,on='year',validate='many_to_one')
assert f.groupby('species').size().eq(9).all()
print(f[f.species=='Adelie'][['year','unmatched_pp','split_pp','median_ratio']].round(3).to_string(index=False))
env.to_csv('bio/annual_exposure.csv',index=False)
f.to_csv('bio/paired_seasons.csv',index=False)
def fit(z,x,y):
 X=np.stack([np.ones(len(z)),z.year-2010,z[x]/(10 if x=='unmatched_pp' else 1)],1)
 if np.linalg.matrix_rank(X)<3:return [np.nan]*3
 beta=np.linalg.lstsq(X,z[y],rcond=None)[0];df=len(z)-3
 se=np.sqrt(np.linalg.inv(X.T@X)[2,2]*np.sum((z[y]-X@beta)**2)/df)
 return beta[2]+np.array([0,-1,1])*se*t.ppf(.975,df)
out=[]
for sp,z in f.groupby('species'):
 for x in ['unmatched_pp','distance']:
  for y in ['median_ratio','ratio_of_sums']:
   lo=[fit(z[z.year!=yr],x,y)[0] for yr in z.year]
   out.append([sp,x,y,*fit(z,x,y),min(lo),max(lo),fit(z[z.year!=2019],x,y)[0]])
o=pd.DataFrame(out,columns='species exposure metric slope lower upper loo_min loo_max omit2019'.split())
o.to_csv('bio/annual_models.csv',index=False)
print(o.iloc[::2].round(4).to_string(index=False))
