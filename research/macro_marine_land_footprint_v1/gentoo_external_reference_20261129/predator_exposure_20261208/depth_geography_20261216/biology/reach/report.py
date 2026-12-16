import pandas as pd,numpy as np
a=pd.read_csv('reach/gains.csv.gz')
v=list(a.columns[5:])
z=pd.read_csv('reach/peaks.csv')
a['species']=a.dep.str[:3]
assert not a.duplicated(['tile','model','dep','status']).any()
b=pd.read_csv('equal/common.csv.gz').query("status!='onlyM'")
c=a.merge(b,on=['tile','model','dep','status'],validate='one_to_one')
assert len(c)==len(a)==len(b)
np.testing.assert_allclose(c[['mass_x','D25','R25']],c[['mass_y','HD','HR']],atol=1e-9)
for key in 'DRB':
 assert (np.diff(a[[key+str(k) for k in [25,50,75,100,999]]].values,axis=1)>=-1e-9).all()
assert (a.D999<=a.B999+1e-9).all() and (a.B999<=a.mass+1e-9).all()
assert (a.d10_300_25<=a.D25+1e-9).all()
out=[];audit=[]
for sp,x in a.groupby('species'):
 for label in ['all','clean',*sorted(x.dep.unique())]:
  y=x if label=='all' else x[~x.dep.isin(z[z.flagged>0].dep)] if label=='clean' else x[x.dep!=label]
  site=y.groupby(['status','model','tile'])[v].mean()
  assert len(site)==2340
  mean=site.groupby('status').mean()
  if label=='all':
   site.groupby(['status','model']).mean().to_csv('reach/'+sp+'_model.csv')
   for unit in ['model','tile']:
    s=site.groupby(['status',unit]).mean()
    for k in ['D25','d10_300','D999','B999']:
     r=(s[k]/s.mass).unstack('status').dropna()
     audit.append((sp,unit,k,len(r),(r.onlyH>r.shared).sum()))
  for status,m in mean.iterrows():
   out.append([sp,label,status,m.mass,*list(100*m.iloc[1:]/m.mass),100*m.d10_300_25/m.D25,100*m.d10_300/m.D999])
r=pd.DataFrame(out,columns=['sp','subset','status','mass',*v[1:],'pctD25seen','pctD999seen'])
r.to_csv('reach/summary.csv',index=False)
print(r.query("subset=='all'").set_index(['sp','status']).T.round(2))
print(r.query("subset=='clean'")[['sp','status','d10_300','pctD25seen','B999']].round(2))
print(audit)
# The full search is independent of deployment. Both status classes partition its residual.
for sp,s in r.query("subset=='all'").groupby('sp'):
 np.testing.assert_allclose((s.mass*(1-s.B999/100)).sum(),17.67587569200931,atol=1e-7)
valid=a[~a.dep.isin(z.loc[z.events300<10,'dep'])].copy()
assert set(a.dep)-set(valid.dep)=={'SIA031'}
stats=valid.groupby(['species','status','tile','model'])[v].mean()
for unit in ['model','tile']:
 s=stats.groupby(['species','status',unit]).mean()
 o=(s.d10_300/s.mass).unstack('status')*100
 print(unit,o.groupby('species').apply(lambda d:(d.onlyH>d.shared).sum()))
 o.to_csv('reach/by_'+unit+'.csv')
