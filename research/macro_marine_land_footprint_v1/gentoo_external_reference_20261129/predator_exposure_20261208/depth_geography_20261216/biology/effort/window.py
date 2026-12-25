import pandas as pd,numpy as np
from scipy.stats import binomtest
u=np.load('effort/series.npz');m=pd.concat([pd.read_csv('bio/'+s+'_tracks.csv') for s in 'ac']).query('seconds==300').set_index('dep')
r=[]
for dep,seq in u.items():
 if len(seq)<762:continue
 a,b=seq[:381],seq[-381:]
 r.append([dep,m.loc[dep,'year'],m.loc[dep,'stage'],len(seq),np.sort(a)[-10],np.sort(b)[-10],np.median(a),np.median(b)])
d=pd.DataFrame(r,columns='dep year stage dives early late med_early med_late'.split())
d['diff']=d.late-d.early;d['species']=d.dep.str[:3]
d.to_csv('effort/windows.csv',index=False)
print(d.groupby(['species','year']).agg({'diff':['size','median',lambda x:(x<0).sum()]}))
x=pd.read_csv('effort/weights.csv.gz')
x=x.merge(d,on='dep')
x['first']=x.weight*(x.required<=x.early)
x['last']=x.weight*(x.required<=x.late)
a=x.groupby(['species','tile','model','status','dep','year'])[['first','last','weight']].sum().reset_index()
out=[]
for sp,z in a.groupby('species'):
 t=d[d.species==sp]
 print(sp,len(t),t['diff'].median(),(t['diff']<0).sum(),t.early.median(),t.late.median())
 for label in ['all',*sorted(z.year.unique()),*sorted(z.dep.unique())]:
  b=z if label=='all' else z[z.dep!=label] if isinstance(label,str) else z[z.year!=label]
  if b.empty:continue
  g=b.groupby(['tile','model','status'])[['weight','first','last']].mean()
  for status,v in g.groupby('status'):
   s=v.mean()
   out.append([sp,label,status,len(v),b.dep.nunique(),100*s['first']/s.weight,100*s['last']/s.weight])
o=pd.DataFrame(out,columns=['species','omitted','status','pairs','N','first','last'])
o.to_csv('effort/window_gains.csv',index=False)
print(o[~o.omitted.astype(str).str.startswith('SI')].round(2).to_string(index=False))
