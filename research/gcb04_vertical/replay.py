import zipfile,io,json,hashlib,zlib,base64
from pathlib import Path
import numpy as np,pandas as pd
from scipy.spatial import cKDTree
from pyproj import Geod
cfg=json.load(open('constants.json'))
def get(n):
 with zipfile.ZipFile(n) as f:return dict(np.load(io.BytesIO(f.read('offshore_fields.npz' if n.startswith('original') else 'vertical_fields.npz'))))
geo=get('original_surface_geometry.zip');mask=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(cfg['MASK'])),np.uint8))[:34135].astype(bool)
def dist(lat,lon,x,y):
 return Geod(ellps='WGS84').inv(np.full(len(x),lon),np.full(len(x),lat),y,x)[2]/1000
sites=pd.read_csv('tiles.csv',float_precision='round_trip')
assert sorted(sites.tile)==sorted(cfg['TILES']) and len(sites)==38
radii=[100,300,500,1000]
scenarios=['ssp245','ssp585']
rows=[]
for m,(digest,tolerance) in cfg['MODELS'].items():
 print(m,flush=True)
 name='vertical-'+('regional-' if m in cfg['LOCAL'] else 'local-')+m+'.zip'
 assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest
 a=get(name)
 depth=a['depth_m'];j=np.argmin(abs(depth-30))
 idx=a['raw_index']
 assert mask[idx].all() and len(set(idx))==len(idx)
 wet=np.logical_and.reduce([np.isfinite(a[k]).all(axis=(0,3)) for k in ['historical']+scenarios])
 wet &= wet[:,0,None]
 tol=np.array(tolerance)
 for t in sites.itertuples():
  D=dist(t.lat,t.lon,geo['lat'],geo['lon'])
  d=D[idx]
  query=np.flatnonzero((d>2)&(d<=100)&wet[:,j])
  for r in radii:
   region=(d>2)&(d<=r)
   assert region.sum()==((D>2)&(D<=r)&mask).sum()
   cand=np.flatnonzero(region&wet[:,j])
   _,first=np.unique(a['native_index'][cand],return_index=True)
   c=cand[first]
   for e in scenarios:
    parts=[]
    for month in range(3):
     x=a['historical'][month,query,j]
     y=a[e][month,c]
     hit=np.zeros((len(x),len(depth)),bool)
     for k in range(len(depth)):
      take=wet[c,k]
      if take.any():
       tree=cKDTree(y[take,k]/tol)
       hit[:,k]=tree.query(x/tol,p=np.inf)[0]<=1+1e-10
     # Common denominator for the full-depth recovery partition.
     fail=~hit[:,j]
     rec=fail&hit.any(axis=1)
     below=hit[:,j+1:].any(axis=1)
     above=hit[:,:j].any(axis=1)
     offset=np.where(hit,abs(depth.astype(float)-depth[j]),np.inf).min(axis=1)
     vals=[fail,~hit[:,depth<=50].any(axis=1),~hit.any(axis=1),fail&below&~above,fail&above&~below,fail&above&below]
     if r in (100,1000):
      # Hold the horizontal candidate set fixed across the three levels.
      z=y[wet[c,j-1]&wet[c,j+1]]
      diff=np.max(abs((x[:,None,None,:]-z[None,:,j-1:j+2,:])/tol),axis=-1)
      up,fix,down=(diff.min(axis=1)<=1+1e-10).T
      lo=~fix&down&~up;hi=~fix&up&~down
      sel=diff[:,:,2].argmin(axis=1)
      delta=z[sel,j+1]-z[sel,j]
      cold=lo&(delta[:,0]<0)&(delta[:,1]>0)
     else:
      lo=hi=cold=np.full(len(x),np.nan)
     parts.append(np.stack([*vals,lo,hi,np.where(rec,offset,0),cold],axis=1).mean(axis=0))
    rows.append([m,t.tile,r,e,*np.mean(parts,axis=0)])
keys=['model','tile','radius','scenario']
cols='fixed_loss cap50_loss cap100_loss deeper_only shallower_only both adj_lower_only adj_upper_only offset_mass cooler_saltier_mass'.split()
out=pd.DataFrame(rows,columns=keys+cols)
out['adj_delta']=out.adj_lower_only-out.adj_upper_only
out.to_csv('recomputed.csv',index=False)
