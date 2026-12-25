from pathlib import Path
import numpy as np,pandas as pd
from dist import dists
from scipy.spatial import cKDTree
root=Path(__file__).resolve().parent
a=np.load(root/'regional.npz')
A=a['field'];N=a['count'];y,x=a['xy'].T
wet=np.isfinite(A).all(axis=(0,3))
r=pd.read_csv(root/'roster.csv')
for name,lat,lon in [('Signy',-60.7309,-45.5863),('Biscoe',-64.8114,-63.7775)]:
 r.loc[len(r)]=[name,lat,lon,name,1,0,0]
depth=np.arange(0,101,5)
caps=pd.read_csv(root/'Signy_q95.csv').query("species=='ADPE'").cap_time.clip(upper=100).values
assert len(caps)==47 and len(r)==110
rows=[];support=[];ncheck=0
for t in r.itertuples():
 d=dists(t.lat,t.lon,y,x);ii=np.flatnonzero((d>2)&(d<=100)&wet[:,0]&wet[:,6])
 base=dict(tile=t.tile,block=t.block,lon=t.lon,lat=t.lat,ADPE=t.recorded_ADPE,cells=len(ii))
 ok=(N[:,ii]>0).all(axis=-1)
 support.append(dict(**base,**{f'{v}_{j*5}m':int(ok[i,:,j].sum()) for i,v in enumerate(['early','mid','late']) for j in (0,6)},common30=int(ok[:,:,6].all(axis=0).sum())))
 if len(ii)<5:continue
 W=wet[ii];wt=np.cos(np.radians(y[ii]));wt/=wt.sum()
 for T,S in [(0.25,.1),(.125,.05),(.5,.2),(.125,.1),(.5,.1),(.25,.05),(.25,.2)]:
  tol=np.array([T,S])
  q=A[0,ii,6];o=A[0,ii,0];arr={};el=[]
  for u,tag in enumerate(['mid','late'],1):
   z=A[u,ii]
   surface=(abs(o[:,None]-z[None,:,0])<=tol+1e-10)
   el.append(surface.any(axis=1).all(axis=1))
   arr[tag+'_split']=~surface.all(axis=2).any(axis=1)
   found=((abs(q[:,None,None,:]-z[None,:,:,:])<=tol+1e-10).all(axis=-1)&W[None,:,:]).any(axis=1)
   first=np.where(found,depth,np.inf).min(axis=1)
   if T==.25 and S==.1:
    hit=cKDTree(z[W]/tol).query_ball_point(q/tol,1+1e-9,p=np.inf)
    f=np.array([depth[np.nonzero(W)[1][h]].min() if h else np.inf for h in hit])
    assert np.array_equal(first,f);ncheck+=len(f)
   arr[tag+'_unmatched']=first>100
   arr[tag+'_capped']=(first[:,None]>caps).mean(axis=1)
   arr[tag+'_gain']=arr[tag+'_capped']-arr[tag+'_unmatched']
   assert (arr[tag+'_gain']>=0).all()
  common=el[0]&el[1]
  for k,mask in [('all',np.ones(len(ii),bool)),('baseline',ok[0,:,6]),('three',ok[:,:,6].all(axis=0))]:
   if k!='all' and (T!=.25 or S!=.1):continue
   if mask.sum()<5:continue
   w=wt*mask;w/=w.sum()
   row=dict(**base,T=T,S=S,sampling=k,queries=int(mask.sum()))
   for col,b in arr.items():
    if col.endswith('split'):
     if k=='all':row[col+'_mass']=100*(w@(common&b))
    else:row[col]=100*(w@b)
   if k=='all':row['eligible']=100*(w@common)
   for field in ['unmatched','gain','capped']:row['delta_'+field]=row['late_'+field]-row['mid_'+field]
   rows.append(row)
pd.DataFrame(support).to_csv(root/'support.csv',index=False)
f=pd.DataFrame(rows);f.to_csv(root/'tile_results.csv',index=False)
summary=[]
for (T,S,k),df in f.groupby(['T','S','sampling']):
 b=df[~df.tile.isin(['Signy','Biscoe'])]
 for name,g in [('all',b),('Adelie',b[b.ADPE==1]),('west',b[b.lon<0]),('east',b[b.lon>0]),('Signy',df[df.tile=='Signy']),('Biscoe',df[df.tile=='Biscoe'])]:
  if g.empty:continue
  h=g.groupby('block').mean(numeric_only=True)
  for weights,l in [('tile',g),('block',h)]:
   m=l.mean(numeric_only=True)
   z=dict(T=T,S=S,sampling=k,region=name,weights=weights,n=len(g),blocks=len(h),positive=int((g.delta_gain>1e-9).sum()),negative=int((g.delta_gain< -1e-9).sum()))
   z.update({c:m[c] for c in ['mid_gain','late_gain','delta_gain','mid_unmatched','late_unmatched','mid_capped','late_capped','eligible']})
   if m.eligible>0:
    for p in ['mid','late']:z[p+'_split']=100*m[p+'_split_mass']/m.eligible
    z['delta_split']=z['late_split']-z['mid_split']
   summary.append(z)
s=pd.DataFrame(summary);s.to_csv(root/'summary.csv',index=False)
print('check',ncheck)
print(s.query('weights=="tile" and (region=="all" or (T==.25 and S==.1 and sampling=="all"))').round(2).to_string(index=False))
