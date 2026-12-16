from tracks import *
from scipy.stats import binomtest,t
a=pd.concat([pd.read_csv('bio/'+i+'_tracks.csv') for i in 'acg'],ignore_index=True)
assert not a.duplicated(['dep','seconds']).any()
a.stage=a.stage.replace('G','Guard')
def paired(z):
 d=z.difference.dropna()
 n=(d!=0).sum()
 return [len(z),len(d),int((d>0).sum()),int((d==0).sum()),d.median(),binomtest(int((d>0).sum()),int(n)).pvalue if n else np.nan,z.deep50.sum(),z.deep100.sum(),(z.minutes50>=10).sum(),(z.minutes100>=10).sum(),z.share50.median(),z.share100.median()]
def mass(z,adj):
 z=z.dropna(subset=['initial','final','stage','q95']).copy()
 z['change']=z.final-z.initial;z['depth']=z.q95/10;z['logh']=np.log(z.hours)
 g=['species','year','stage'];z=z[z.groupby(g).dep.transform('size')>=2]
 cols=['change','depth']+(['initial','logh'] if adj else [])
 f=z[cols]-z.groupby(g)[cols].transform('mean')
 X=f.values[:,1:];y=f.change.values;df=len(y)-z.groupby(g).ngroups-X.shape[1]
 if df<1 or np.linalg.matrix_rank(X)<X.shape[1]:return [len(y),df,np.nan,np.nan,np.nan]
 b=np.linalg.lstsq(X,y,rcond=None)[0]
 se=np.sqrt(np.linalg.inv(X.T@X)[0,0]*np.sum((y-X@b)**2)/df)
 return [len(y),df,b[0],b[0]-t.ppf(.975,df)*se,b[0]+t.ppf(.975,df)*se]
rows=[];weights=[]
for choice,z in [('main',a.query('seconds==300')),('tight',a.query('seconds==120')),('clean',a.query('seconds==300 & flagged==0'))]:
 for label,b in [('all',z),*z.groupby('species'),*[(f'{i}_{j}',b) for (i,j),b in z.groupby(['species','stage'])],*[(f'omit_{i}',z[z.year!=i]) for i in z.year.unique()]]:
  rows.append([choice,label,*paired(b)])
  if label in ['all','SIA','SIC'] or label.startswith('omit'):
   for adj in [False,True]:weights.append([choice,label,adj,*mass(b,adj)])
res=pd.DataFrame(rows,columns='selection group matched eligible positive tied median_far_minus_near sign_p deep50 deep100 ten50 ten100 share50 share100'.split())
m=pd.DataFrame(weights,columns='selection group adjusted n df kg_per10 lower upper'.split())
res.to_csv('bio/behaviour.csv',index=False);m.to_csv('bio/mass.csv',index=False)
print(res.query("selection=='main' or group=='all'").round(3).to_string(index=False))
print(m.query("group=='all' or (selection=='main' and group in ['SIA','SIC'])").round(4).to_string(index=False))
