from pathlib import Path
import sys
sys.path.insert(0,'B')
from run import *
arc=Path(sys.argv[1])
assert sha(arc.read_bytes())=='b3ad34be87450cafa8d925af7d8833441c9f7ca06748992cfcec5c54200f2876'
z=zipfile.ZipFile(arc)
geo=read_np(z.read('original_surface_geometry.zip'),'8d92c9a1a63f979853906767124fc18663396afbc9de963fc0805f7cae7d20fc','offshore_fields.npz')
mask=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(cfg['MASK'])),np.uint8))[:34135].astype(bool)
tiles=pd.read_csv('B/out/depth_emissions_by_tile.csv').query("species=='ADPE'").tile
roster=pd.read_csv('B/out/roster.csv').query('tile in @tiles')
assert len(roster)==90
old=pd.read_csv('B/out/scores_model.csv').query('radius==100').set_index(['site','model','scenario'])
caps=np.minimum(tab('Signy_q95.csv').query("species=='ADPE'").cap_time.to_numpy(),100)
b=pd.concat([pd.read_csv('bio/'+s+'_tracks.csv') for s in 'acg'],ignore_index=True)
assert len(b)==300 and not b.duplicated(['dep','seconds']).any()
r=b.rmax.clip(upper=100).values;h=b.q95.clip(upper=100).values
experiments=['historical','ssp245','ssp585']
models=list(cfg['MODELS'])
data=[next(get_archive(z,m))[0] for m in models]
rows=[];support=[];qa=[]
from math import comb
from functools import lru_cache
@lru_cache(None)
def prob(N,k):
 N,k=int(N),int(k)
 return np.array([1-comb(N-i,k)/comb(N,k) for i in range(N+1)])
sub=pd.read_csv('joint/extra_support.csv').query("subset=='room'")
for site in roster.itertuples():
 ids=np.flatnonzero((b.seconds==300)&b.dep.isin(sub.loc[sub.tile==site.tile,'dep']))
 assert len(ids)==(sub.tile==site.tile).sum()
 D=dists(site.lat,site.lon,geo['lat'],geo['lon'])
 raw=np.sort(D[(D>2)&(D<=100)&mask])
 n=np.searchsorted(raw,r,side='right')
 eligible=np.ones(len(b),bool);native=eligible.copy();cache={}
 for model,a in zip(models,data):
  depth=a['depth_m'];j=np.argmin(abs(depth-30));tol=np.array(cfg['MODELS'][model][1])
  d=D[a['raw_index']]
  wet=np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in experiments]);wet&=wet[:,0,None]
  cand=np.flatnonzero((d>2)&(d<=100))
  np.testing.assert_allclose(np.sort(d[cand]),raw)
  q=cand[wet[cand,j]];q=q[np.argsort(d[q])]
  cover=np.searchsorted(d[q],r,side='right')
  eligible&=(cover>=5)&(cover>=.8*n)
  _,i,cnt=np.unique(a['native_index'][q],return_index=True,return_counts=True)
  order=np.argsort(i);cells=q[i[order]];w=np.tile(cnt[order]/len(q)/3,3)
  end=np.searchsorted(d[cells],r,side='right')-1
  native&=end>=1
  end25=np.searchsorted(d[cells],1.25*r,side='right')-1
  X=a['historical'][:,cells,j]
  pairs=[]
  for e in experiments[1:]:
   Y=a[e][:,cells]
   diff=np.max(np.abs(X[:,:,None,None,:]-Y[:,None,:,:,:])/tol,axis=-1)
   hit=(diff<=1+1e-10)&wet[cells][None,None,:,:]
   # Integral images with an empty first row/column for half-open rectangle sums
   def prefix(v):
    return np.pad(v.cumsum(axis=-2).cumsum(axis=-1),[(0,0)]*(v.ndim-2)+[(1,0),(1,0)])
   avail=prefix(wet[cells])
   matches=prefix(hit.reshape(len(w),len(cells),len(depth)))
   x0=end[ids]+1;y0=np.searchsorted(depth,h[ids],side='right')
   n0=avail[x0,y0];base=matches[:,x0,y0]
   for pct in [25]:
    f=1+pct/100
    x1=np.searchsorted(d[cells],r[ids]*f,side='right')
    y1=np.searchsorted(depth,h[ids]*f,side='right')
    nd=avail[x0,y1]-n0;nr=avail[x1,y0]-n0
    k=np.minimum(nd,nr)
    D1=matches[:,x0,y1]-base;R1=matches[:,x1,y0]-base
    W=100*w[:,None]*(base==0)
    def score(N,V):
     assert np.all((V>=0)&(V<=N))
     full=(W*(V>0)).sum(axis=0)
     one=(W*V).sum(axis=0)/np.maximum(1,N)*(k>0)
     paired=full.copy()
     paired[k==0]=0
     for i in np.flatnonzero((k>0)&(k<N)&(full>0)):
      paired[i]=W[:,i]@prob(N[i],k[i])[V[:,i]]
     assert np.all((one<=paired+1e-8)&(paired<=full+1e-8))
     Veq=(V>0).astype(float)
     Veq[:,k==0]=0
     for i in np.flatnonzero((k>0)&(k<N)&(full>0)):
      Veq[:,i]=prob(N[i],k[i])[V[:,i]]
     np.testing.assert_allclose((W*Veq).sum(axis=0),paired,atol=1e-9)
     return (V>0).astype(float),Veq
    vals=score(nd,D1)+score(nr,R1)
    pairs.append((base==0,vals))
  (missM,vM),(missH,vH)=pairs
  for status,sel in [('shared',missM&missH),('onlyM',missM&~missH),('onlyH',missH&~missM)]:
   weights=100*w[:,None]*sel
   tot=weights.sum(axis=0)
   gains=[(weights*V*miss).sum(axis=0) for miss,vs in pairs for V in vs]
   rows.extend((site.tile,site.block,model,status,b.dep.iat[j],tot[i],*[u[i] for u in gains]) for i,j in enumerate(ids))
 assert eligible[ids].all()
pd.DataFrame(rows,columns='tile block model status dep mass MD ME MR MF HD HE HR HF'.split()).to_csv('equal/common.csv.gz',index=False)
