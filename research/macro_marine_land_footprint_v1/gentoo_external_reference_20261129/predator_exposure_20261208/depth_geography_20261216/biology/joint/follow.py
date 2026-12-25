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
allsites=set(pd.read_csv('joint/support.csv').query("subset=='main'").dep.value_counts().loc[lambda x:x==90].index)
for site in roster.itertuples():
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
  for e in experiments[1:]:
   Y=a[e][:,cells]
   diff=np.max(np.abs(X[:,:,None,None,:]-Y[:,None,:,:,:])/tol,axis=-1)
   hit=(diff<=1+1e-10)&wet[cells][None,None,:,:]
   minimum=np.minimum.accumulate(np.where(hit,depth,np.inf).min(axis=3).reshape(len(w),-1),axis=1)
   ref=minimum[:,-1]
   prev=old.loc[str(site.tile),model,e]
   orig=(100*w@(ref[:,None]>caps)).mean()
   check(orig,prev.ADPE_pct);check(100*w@(ref>100),prev.to100_pct)
   qa.append(abs(orig-prev.ADPE_pct))
   cache[model,e]=minimum,end,w,end25
 main=b.seconds==300
 room=(r<=80)&(h<=80)
 for key,sub in [('room',main&room),('room_clean',main&room&(b.flagged==0)),('below',main&(r<100)&(h<100)),('common',main&b.dep.isin(allsites)),('native2',main&native),('replicate',main),('main',b.seconds==300),('clean',(b.seconds==300)&(b.flagged==0)),('tight',b.seconds==120),('omit18',(b.seconds==300)&(b.year!=2018))]:
  for sp,group in b[sub].groupby('species'):
   ids=group.index[eligible[group.index]].to_numpy()
   if key in ['main','tight','clean','omit18']:continue
   for k in ids:support.append([site.tile,key,sp,b.dep[k]])
   if not len(ids):continue
   H=h[ids];S=np.sort(H)
   for (model,e),(need,end,w,end25) in cache.items():
    assert end[ids].min()>=0
    M=need[:,end[ids]];F=need[:,[-1]]
    loss=M>H;deep=M<=100;far=F<=H;both=F<=100
    def avg(v):return float(100*w@v.mean(axis=1))
    fields=[avg(loss),avg(loss&deep),avg(loss&far),avg(loss&deep&far),avg(loss&~deep&~far&both),avg(~both),avg(~far&both),avg(np.searchsorted(S,M,side='left')/len(S)*deep)]
    if key.startswith('room'):
     more=need[:,end25[ids]]
     fields.extend([avg(loss&(M<=H*1.25)),avg(loss&(more<=H)),avg((more<M)),avg(end25[ids][None,:]>end[ids][None,:]) if len(w)==1 else 100*np.mean(end25[ids]>end[ids])])
    else:fields.extend([np.nan]*4)
    assert abs(fields[0]-(fields[1]+fields[2]-fields[3]+fields[4]+fields[5]))<1e-8
    rows.append([site.tile,site.block,key,sp,len(ids),model,e,*fields])
pd.DataFrame(rows,columns='tile block subset species n model scenario loss depth range either need_both residual fixed100 shuffled plus_depth plus_range improved_need extra_native'.split()).to_csv('joint/extra.csv',index=False)
pd.DataFrame(support,columns='tile subset species dep'.split()).to_csv('joint/extra_support.csv',index=False)
print(len(qa),max(qa),len(rows))