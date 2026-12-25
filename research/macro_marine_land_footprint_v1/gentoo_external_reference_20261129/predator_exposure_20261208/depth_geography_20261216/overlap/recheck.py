"""Independent calculation from raw sample rows of the three larger local arrays, without native cell collapsing."""
import sys,zipfile,io,json,hashlib,zlib,base64
from pathlib import Path
import numpy as np,pandas as pd
from scipy.spatial import cKDTree
p=Path(__file__).resolve().parent;B=Path(sys.argv[1]);sys.path.insert(0,str(B.resolve()))
from run import dists
cfg=json.loads((B/'input/constants.json').read_text())
cap=pd.read_csv(B/'input/Signy_q95.csv').query("species=='ADPE'").cap_time.clip(upper=100).to_numpy()
z=zipfile.ZipFile(sys.argv[2])
def get(n):
 with zipfile.ZipFile(io.BytesIO(z.read(n))) as f:return dict(np.load(io.BytesIO(f.read('offshore_fields.npz' if n.startswith('original') else 'vertical_fields.npz'))))
geo=get('original_surface_geometry.zip');mask=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(cfg['MASK'])),np.uint8))[:34135].astype(bool)
q=pd.read_csv(p/'paired.csv');err=[];rows=[]
for m in cfg['LOCAL']:
 a=get('vertical-local-'+m+'.zip');depth=a['depth_m'];j=np.argmin(abs(depth-30))
 wet=np.logical_and.reduce([np.isfinite(a[k]).all(axis=(0,3)) for k in ['historical','ssp245','ssp585']])
 for t in q[q.model==m].itertuples():
  d=dists(t.lat,t.lon,geo['lat'],geo['lon'])
  ids=np.flatnonzero((d>2)&(d<=100)&mask)
  ind=np.flatnonzero(np.isin(a['raw_index'],ids))
  if len(ind)!=len(ids):continue
  ix=ind[wet[ind,j]&wet[ind,0]]
  assert len(ix)>=max(5,.8*len(ids))
  for e in ['ssp245','ssp585']:
   loss=[]
   for month in range(3):
    tol=np.array(cfg['MODELS'][m][1]);X=a['historical'][month,ix,j]/tol
    valid=wet[ix];Y=a[e][month,ix][valid]/tol
    lev=depth[np.nonzero(valid)[1]]
    hits=cKDTree(Y).query_ball_point(X,r=1+1e-10,p=np.inf)
    first=np.array([lev[h].min() if h else np.inf for h in hits])
    loss.append([(first>100).mean(),(first[:,None]>cap).mean()])
   result=np.mean(loss,axis=0)*100
   expected=np.array([getattr(t,'to100_pct_'+e),getattr(t,'ADPE_pct_'+e)])
   err.extend(abs(result-expected))
   rows.append((t.tile,m,e,len(ids),len(ix),len(set(a['native_index'][ix])),*result))
out=pd.DataFrame(rows,columns=['tile','model','scenario','frame','wet','native','to100','ADPE'])
out.to_csv(p/'recheck.csv',index=False)
print(len(err),max(err),out.native.min(),len(out.tile.unique()))
assert max(err)<1e-9
assert len(out)==107*3*2 and len(err)==1284
assert q.query("lon>0").recorded_ADPE.eq(1).all()
print(q.query("lon>0").shape,q.query("lon>0").ADPE_extra_pp_delta.min())
