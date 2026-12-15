from pathlib import Path
import pandas as pd,numpy as np,os
os.chdir(Path(__file__).resolve().parent)
f=pd.read_csv('../fig2/figure2_model.csv')
m=pd.read_csv('tile.csv.gz').query("method=='annual_sd' and scale==1 and cap==100 and scenario=='ssp585' and mode=='equal'").merge(f[['model','institution']],validate='m:1')
assert len(m)==13*38*4 and m.institution.nunique()==10 and m.block.nunique()==4
assert np.allclose(m.fixed-m.loss,m.split+m.absent)
v=['split','absent']
def group(x,k):
 return x.groupby(['radius',k])[v].mean().groupby(level=0).mean()
out={'model':group(m,'model'),'institution':group(m,'institution'),'block':group(m,'block')}
for b in m.block.unique():out['omit '+b]=group(m[m.block!=b],'model')
x=pd.concat(out,names=['weight','radius'])
x['total']=x.split+x.absent
x['share']=x.split/x.total
x.to_csv('sensitivity.csv')
print(x[['total','share']].unstack().round(5))
for var in ['split','absent','total','share']:
 y=m.groupby(['model','radius'])[v].mean()
 y['total']=y.split+y.absent
 y['share']=y.split/y.total.where(y.total>1e-12)
 z=y[var].unstack()
 print(var,(z[1000]>z[100]+1e-12).sum(),(z[1000]<z[100]-1e-12).sum())
for s in ['mod','high']:
 a=f[s+'_paired_disjoint_mass'];b=f[s+'_paired_distance_mass']
 f[s+'_conditional_km']=b/a.where(a>0)
 print(s,b.sum()/a.sum())
d=f.high_conditional_km-f.mod_conditional_km
print((d>0).sum(),(d<0).sum(),d.isna().sum())
f[['model','mod_conditional_km','high_conditional_km']].to_csv('distance.csv',index=False)
q=pd.read_csv('models.csv').query("mode=='equal'").pivot(index=['scenario','method','scale','cap','model'],columns='radius',values='split')
(q[1000]-q[100]).rename('wide_minus_local_fraction').to_csv('contrasts.csv')
