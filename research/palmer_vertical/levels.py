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
# Midpoint of published survey bounds, BCO-DMO 949922 v1.
sites=sites[dist(-64.853839905,-64.02208706,sites.lat.values,sites.lon.values)<=100]
assert len(sites)==24
radii=[100]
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

    for month in range(2):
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

     # Split the weight across exactly equidistant nearest levels.
     nearest=hit & (abs(depth.astype(float)-depth[j])==offset[:,None]) & rec[:,None]
     weights=nearest/np.maximum(1,nearest.sum(axis=1,keepdims=True))
     np.testing.assert_allclose(weights.sum(),rec.sum())
     for k,weight in enumerate(weights.mean(axis=0)):
      if weight>0:
       rows.append([m,t.tile,e,month+1,depth[j],depth[k],weight])
out=pd.DataFrame(rows,columns='model tile scenario month reference target mass'.split())
out.to_csv('levels.csv',index=False)
for e,g in out.groupby('scenario'):
 print(e,g.model.nunique(),g.mass.sum()/(13*24*2),np.average(g.target,weights=g.mass))
 print(g.groupby(g.target//10).mass.sum()/g.mass.sum())
