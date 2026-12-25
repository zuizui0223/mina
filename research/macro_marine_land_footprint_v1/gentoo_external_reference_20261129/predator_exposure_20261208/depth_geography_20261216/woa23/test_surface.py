from pathlib import Path
from dist import dists
import pandas as pd,numpy as np
root=Path(__file__).resolve().parent
a=np.load(root/'regional.npz');A=a['field'];O=a['observed'];y,x=a['xy'].T
wet=np.isfinite(A).all(axis=(0,3));obs=np.isfinite(O[:,:,0]).all(axis=-1)&(a['count'][:,:,0]>0).all(axis=-1)
records=[];cov=[]
caps=pd.read_csv(root/'Signy_q95.csv').query("species=='ADPE'").cap_time.clip(upper=100).values
tol=np.array([.25,.1])
for t in pd.read_csv(root/'roster.csv').itertuples():
 d=dists(t.lat,t.lon,y,x);ii=np.flatnonzero((d>2)&(d<=100)&wet[:,0]&wet[:,6])
 if len(ii)<5:continue
 subsets=[ii[obs[k,ii]] for k in range(3)]
 cov.append([t.tile,*map(len,subsets),obs[:,ii].all(axis=0).sum()])
 for key,field,group in [('full',A,[ii]*3),('sampled',A,subsets),('means',O,subsets)]:
  if min(map(len,group))<5:continue
  ids=group[0];wt=np.cos(np.radians(y[ids]));wt/=wt.sum()
  q=field[0,ids,0];ok=[];split=[]
  for k,j in enumerate(group[1:],1):
   X=field[k,j,0];comp=abs(q[:,None]-X[None])<=tol+1e-10
   ok.append(comp.any(1).all(1));split.append(~comp.all(2).any(1))
  common=ok[0]&ok[1];new=common&~split[0]&split[1]
  row=dict(tile=t.tile,block=t.block,method=key,eligible=wt@common,mid=wt@(common&split[0]),late=wt@(common&split[1]),new=wt@new,reverse=wt@(common&split[0]&~split[1]))
  if key=='full':
   z=A[2,ii];match=((abs(q[:,None,None]-z[None])<=tol+1e-10).all(3)&wet[ii][None]).any(1)
   f=np.where(match,5*np.arange(21),np.inf).min(1)
   assert not (f[new]==0).any()
   row.update(found100=wt@(new&(f<=100)),found_cap=wt@(new*(f[:,None]<=caps).mean(1)))
  records.append(row)
c=pd.DataFrame(cov,columns=['tile','baseline','middle','late','common']);c.to_csv(root/'sample_support.csv',index=False)
d=pd.DataFrame(records);d.to_csv(root/'surface.csv',index=False)
s=d.query('method=="means"').tile
def score(g,name):
 m=g.mean(numeric_only=True);a=m.eligible
 return dict(label=name,n=len(g),eligible=100*a,mid=100*m.mid/a,late=100*m.late/a,delta=100*(m.late-m.mid)/a,new_all=100*m.new,reverse_all=100*m.reverse,found100_given_new=100*m.found100/m.new,found_cap_given_new=100*m.found_cap/m.new)
f=d.query('method=="full"');out=[score(f,'full'),score(f.groupby('block').mean(numeric_only=True),'blocks')]
for k,g in d[d.tile.isin(s)].groupby('method'):out.append(score(g,k+'_same_tiles'))
for b in f.block.unique():out.append(score(f[f.block!=b],'omit_'+b))
p=pd.DataFrame(out);p.to_csv(root/'surface_summary.csv',index=False)
print(p.head(5).round(3).to_string(index=False));print(p.iloc[5:].delta.agg(['min','max']),c.common.max())
ts=pd.read_csv(root/'tile_results.csv').query('sampling=="all" and T==0.25 and S==0.1').iloc[:108]
for col,other in [('mid','mid_split_mass'),('late','late_split_mass'),('eligible','eligible')]:np.testing.assert_allclose(f[col].values*100,ts[other],atol=1e-8)
om=[]
for k,g in ts.groupby('block'):
 z=ts[ts.block!=k];om.append([k,len(g),g.delta_gain.mean(),z.delta_gain.mean(),z.groupby('block').delta_gain.mean().mean()])
pd.DataFrame(om,columns=['block','tiles','gain_delta','remaining_tile','remaining_block']).to_csv(root/'influence.csv',index=False)
