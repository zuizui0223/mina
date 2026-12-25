"""Same-field scale sensitivity, fixed native references and tolerances, 23 verified trips."""
import hashlib,json
from pathlib import Path
import numpy as np,pandas as pd
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha('highres_fields.npz')=='b1b917f94ccbb7bfa15f379de18da0466f1bf4a5600c46eee141881e81c9ff32'
assert sha('highres_costs.json')=='d0ecc539bd03754485cdd6667850ad354c621c7e0a41800a479f4cbb015a61a7'
t=pd.read_json('highres_costs.json',dtype={'N':str},precise_float=True)
assert (len(t),t.dep.nunique(),t.season.nunique())==(23,19,3)
np.testing.assert_allclose(t.groupby('dep')[['cycle','time_radius']].median().median(),[172.40961490570527,9217.89482092285],rtol=1e-9)
def distance(lat,lon):
 a,b=np.radians([-60.7309,-45.5863]);lat,lon=np.radians(lat),np.radians(lon)
 return 6371.0088*2*np.arcsin(np.sqrt(np.clip(np.sin((lat-a)/2)**2+np.cos(a)*np.cos(lat)*np.sin((lon-b)/2)**2,0,1)))
a=np.load('highres_fields.npz');dep=a['depth'];j=np.argmin(abs(dep-30));lat=a['lat'].ravel();lon=(a['lon'].ravel()+180)%360-180;area=a['area'].ravel();d=distance(lat,lon)
exps=['historical','rcp45','rcp85']
data={e:np.stack([a[e+'_'+v].reshape(20,3,len(dep),-1) for v in ['TEMP','SALT']],axis=-1) for e in exps}
wet=np.logical_and.reduce([np.isfinite(x).all(axis=(0,1,4)) for x in data.values()])
site=np.flatnonzero((d>2)&(d<=100)&wet[j]&np.isfinite(area)&(area>0));site=site[np.argsort(d[site])]
assert len(site)==1047
X=data['historical'][:,:,j,site,:];tol=np.quantile(np.abs(X-X.mean(axis=0)).reshape(-1,2),.9,axis=0)
clim={e:np.mean(x[:,:,:,site,:],axis=0).transpose(0,2,1,3) for e,x in data.items()}
refs=clim['historical'][:,:,j,:];w=area[site]/area[site].sum()/3
base=json.loads(Path('native_results.json').read_text())
np.testing.assert_allclose(tol,base['resolution']['tol_local_q90'],rtol=1e-12)
# Native calibration and reference mass are invariant.  Latitude/longitude bins are
# deliberately clipped at the same 2–100 km reference frame. Wet-area centroids
# define access; second origin shifts BOTH axes by half a bin.
thresholds={'local_q90':tol,'local_half':tol*.5,'local_1p5':tol*1.5}
def grids(step,offset):
 if step==0:return d[site],wet[:,site].T,clim
 key=np.stack([np.floor((lat[site]+90-offset)/step),np.floor((lon[site]+180-offset)/step)],axis=1).astype(int)
 _,groups=np.unique(key,axis=0,return_inverse=True)
 C=[];W=[];D={e:[] for e in exps}
 for g in range(groups.max()+1):
  idx=np.flatnonzero(groups==g);weights=area[site[idx]]
  C.append(distance(np.average(lat[site[idx]],weights=weights),np.average(lon[site[idx]],weights=weights)))
  mask=wet[:,site[idx]].T
  W.append(mask.any(axis=0))
  for e in exps:
   x=clim[e][:,idx,:,:]
   # At each level use the identical common wet members in all three experiments.
   ww=weights[:,None]*mask
   s=ww.sum(axis=0)
   D[e].append((np.where(mask[None,:,:,None],x,0)*ww[None,:,:,None]).sum(axis=1)/np.where(s>0,s,np.nan)[None,:,None])
 order=np.argsort(C)
 return np.array(C)[order],np.array(W)[order],{e:np.stack(v,axis=1)[:,order] for e,v in D.items()}
def requirements(Y,W,th,n):
 # Same-calendar-month and simultaneous T/S match; min reachable depth by radius.
 chunks=[]
 for m in range(3):
  for i in range(0,len(site),100):
   r=refs[m,i:i+100]
   hit=(np.max(np.abs(r[:,None,None,:]-Y[m,None,:n,:,:])/th,axis=-1)<=1+1e-10)&W[None,:n,:]
   chunks.append(np.minimum.accumulate(np.where(hit,dep,np.inf).min(axis=2),axis=1))
 return np.concatenate(chunks)
def metrics(z):
 q=z.groupby(['season','dep'],sort=True)[['mass','gainD','gainR','D_pct','R_pct','adv']].median()
 out={'n':len(z),'deployments':len(q),'loss_n':int((z.mass>1e-12).sum())}
 for k in q:out[k]=float(q[k].median()) if q[k].notna().any() else None
 return out
def paired_delta(q):
 if not len(q):return {'median':None,'ci95':None}
 v=q.groupby(['season','dep']).delta.median()
 ans={'median':float(v.median()),'ci95':None}
 if len(v)>=6 and v.index.get_level_values(0).nunique()>=2:
  rng=np.random.default_rng(20261220)
  a=np.concatenate([rng.choice(g.to_numpy(),(9999,len(g)),replace=True) for _,g in v.groupby(level=0)],axis=1)
  ans['ci95']=np.quantile(np.median(a,axis=1),[.025,.975]).tolist()
 return ans
rows=[];supports={}
for name,step,off in [('native',0,0)]+[(f'{h:g}_{o}',h,h/2 if o else 0) for h in [.25,.5,1.] for o in [0,1]]:
 dist,W,C=grids(step,off)
 bn=np.searchsorted(dist,t.radius,side='right');en=np.searchsorted(dist,1.25*t.radius,side='right')
 supports[name]={'cells':len(dist),'bins_at_10_20km':[int((dist<=r).sum()) for r in [10,20]],'n1':int((bn>=1).sum()),'n2':int((bn>=2).sum()),'n5':int((bn>=5).sum()),'added':int((en>bn).sum()),'base_min_med_max':[int(bn.min()),float(np.median(bn)),int(bn.max())]}
 n=int(en.max())
 print(name,supports[name],flush=True)
 if n==0:continue
 for label,th in thresholds.items():
  mod,hi=[requirements(C[e],W,th,n) for e in exps[1:]]
  ww=np.tile(w,3)
  for i,r in t.iterrows():
   if not bn[i]:continue
   H=r.depth;m=hi[:,bn[i]-1]>H;other=mod[:,bn[i]-1]>H
   for status,sel in [('onlyH',m&~other),('shared',m&other),('allH',m)]:
    mass=ww[sel].sum();D=ww[sel&(hi[:,bn[i]-1]<=1.25*H)].sum();R=ww[sel&(hi[:,en[i]-1]<=H)].sum()
    assert max(D,R)<=mass+1e-10
    rows.append(dict(grid=name,tol=label,status=status,trip=i,dep=r.dep,season=int(r.season),b=int(bn[i]),mass=100*mass,gainD=100*D,gainR=100*R,D_pct=100*D/mass if mass else np.nan,R_pct=100*R/mass if mass else np.nan,adv=100*(D/(r.cycle/3600)-R/(r.time_radius/3600))))
df=pd.DataFrame(rows);out={'protocol':'Fixed native historical references and tolerances; wet-area means within centre-assigned bins; clipped local frame; both origins; all supported and paired native intersection. No interpolation.','support':supports,'scores':{},'native_check':{}}
for label in thresholds:
 for status in ['onlyH','shared']:
  q=df.query("grid=='native' and tol==@label and status==@status and b>=5")
  orig=next(x for x in base['scores'][label]['5'] if x['status']==status)
  # Exact re-score check on native conditional medians, support and unconditional efficiency.
  z=metrics(q);assert z['n']==orig['supported_trips'] and z['loss_n']==orig['conditional_trips']
  for x,y in [('D_pct','D_pct_median'),('R_pct','R_pct_median'),('adv','difference_all_median')]:
   if y in orig:np.testing.assert_allclose(z[x],orig[y],rtol=1e-9,atol=1e-8)
  out['native_check'][label+'_'+status]=True
for name in supports:
 out['scores'][name]={}
 for label in thresholds:
  out['scores'][name][label]={}
  for status in ['onlyH','shared','allH']:
   q=df.query('grid==@name and tol==@label and status==@status')
   nat=df.query("grid=='native' and tol==@label and status==@status")
   ans={}
   for k in [1,2,5]:
    v=q[q.b>=k];u=nat[nat.b>=k];p=v.merge(u,on='trip',suffixes=('','_native'))
    ans[str(k)]={'available':metrics(v),'paired_coarse':metrics(v[v.trip.isin(p.trip)]),'paired_native':metrics(u[u.trip.isin(p.trip)]),'delta_mass':paired_delta(p.assign(delta=p.mass-p.mass_native)),'delta_adv':paired_delta(p.assign(delta=p.adv-p.adv_native))}
   out['scores'][name][label][status]=ans
Path('coarsen_results.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
df.to_csv('coarsen_trip_scores.csv',index=False)
print('Native reproduced; all grid/tolerance cases archived',flush=True)
