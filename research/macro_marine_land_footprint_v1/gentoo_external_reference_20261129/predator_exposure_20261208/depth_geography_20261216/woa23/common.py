from pathlib import Path
from dist import dists
import numpy as np,pandas as pd
root=Path(__file__).resolve().parent
a=np.load(root/'regional.npz');A=a['field'];O=a['observed'];y,x=a['xy'].T
wet=np.isfinite(A).all(axis=(0,3));obs=np.isfinite(O[:,:,0]).all(axis=-1)&(a['count'][:,:,0]>0).all(axis=-1)
out=[]
for t in pd.read_csv(root/'roster.csv').itertuples():
 d=dists(t.lat,t.lon,y,x);ii=np.flatnonzero((d>2)&(d<=100)&wet[:,0]&wet[:,6])
 subsets=[ii[obs[k,ii]] for k in range(3)]
 if min(map(len,subsets))<5:continue
 ids=subsets[0];wt=np.cos(np.radians(y[ids]));wt/=wt.sum()
 for T,S in [(.25,.1),(.125,.05),(.5,.2),(.125,.1),(.5,.1),(.25,.05),(.25,.2)]:
  for source in ['means','analysis']:
   q=(O if source=='means' else A)[0,ids,0]
   mask=np.ones(len(ids),bool);miss={}
   for key,data,idx in [('all',A,[ii]*3),('sampled',A,subsets),('means',O,subsets)]:
    for k in (1,2):
     hit=abs(q[:,None]-data[k,idx[k],0][None])<=np.array([T,S])+1e-10
     mask&=hit.any(1).all(1);miss[key,k]=~hit.all(2).any(1)
   for key in ['all','sampled','means']:
    out.append(dict(tile=t.tile,block=t.block,T=T,S=S,source=source,method=key,eligible=wt@mask,count=mask.sum(),mid=wt@(mask&miss[key,1]),late=wt@(mask&miss[key,2])))
v=pd.DataFrame(out);v.to_csv(root/'common.csv',index=False)
g=v.groupby(['T','S','source','method']).agg(n=('tile','size'),informative=('count',lambda x:(x>0).sum()),eligible=('eligible','mean'),mid=('mid','mean'),late=('late','mean'))
for k in ['mid','late']:g[k]=100*g[k]/g.eligible
g['delta']=g.late-g.mid;g.to_csv(root/'common_summary.csv')
print(g.loc[(.25,.1)].round(2))
