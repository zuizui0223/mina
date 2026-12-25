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
sub=pd.read_csv('joint/extra_support.csv').query("subset=='room'")
peaks=pd.read_csv("reach/peaks.csv").set_index("dep")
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
   need=np.minimum.accumulate(np.where(hit,depth,np.inf).min(axis=3).reshape(len(w),-1),axis=1)
   pairs.append(need)
  H=h[ids]
  required=pairs[1][:,end[ids]]
  miss=required>H;other=pairs[0][:,end[ids]]>H
  v={}
  for pct in [25,50,75,100,999]:
   f=np.inf if pct==999 else 1+pct/100
   ix=np.searchsorted(d[cells],np.minimum(100,r[ids]*f),side='right')-1
   ext=pairs[1][:,ix]
   ceiling=np.minimum(100,H*f)
   if pct==999:assert np.all(ceiling==100) and np.all(ix==len(cells)-1)
   v['D'+str(pct)]=required<=ceiling
   v['R'+str(pct)]=ext<=H
   v['B'+str(pct)]=ext<=ceiling
  for k in ['d1_300','d10_300','d20_300','d10_120']:
   cap=peaks.loc[b.dep.iloc[ids],k].to_numpy()
   v[k]=required<=cap
   v[k+'_25']=v[k]&v['D25']
  for status,sel in [('shared',miss&other),('onlyH',miss&~other)]:
   weights=100*w[:,None]*sel
   vals=[weights.sum(axis=0)]+[(weights*u).sum(axis=0) for u in v.values()]
   rows.extend((site.tile,site.block,model,status,b.dep.iat[j],*[u[i] for u in vals]) for i,j in enumerate(ids))
 assert eligible[ids].all()
pd.DataFrame(rows,columns=['tile','block','model','status','dep','mass',*v.keys()]).to_csv('reach/gains.csv.gz',index=False)
