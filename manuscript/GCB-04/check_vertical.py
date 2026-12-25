import sys
sys.path.insert(0,'B')
from run import *
z=zipfile.ZipFile('mina_v011_climate_replay_inputs.zip')
geo=read_np(z.read('original_surface_geometry.zip'),'8d92c9a1a63f979853906767124fc18663396afbc9de963fc0805f7cae7d20fc','offshore_fields.npz')
x=tab('figure4_tile.csv').query("scenario=='ssp585' and radius==100")
loc=pd.read_csv('B/out/roster.csv').set_index('tile')
wt=[]
for m,g in x.groupby('model'):
 a=next(get_archive(z,m))[0];zv=a['depth_m'];j=np.argmin(abs(zv-30))
 wet=np.logical_and.reduce([np.isfinite(a[k]).all(axis=(0,3)) for k in ['historical','ssp245','ssp585']]);wet&=wet[:,0,None]
 for t in g.itertuples():
  l=loc.loc[t.tile];d=dists(l.lat,l.lon,geo['lat'],geo['lon'])[a['raw_index']]
  ix=np.where((d>2)&(d<=100)&wet[:,j])[0]
  X=a['historical'][:,ix,j];Y=a['ssp585'][:,ix]
  h=((np.max(np.abs(X[:,:,None,None,:]-Y[:,None,:,:,:])/np.array(cfg['MODELS'][m][1]),axis=-1)<=1+1e-10)&wet[ix][None,None,:,:]).any(axis=2)
  recovered=~h[:,:,j]&h.any(axis=2)
  assert abs(recovered.mean()-(t.fixed_loss-t.cap100_loss))<1e-9
  off=np.where(h,abs(zv-zv[j]),np.inf).min(axis=2)
  wt.append((np.where(recovered,off,0).mean(),recovered.mean()))
print(len(wt),np.sum(wt,axis=0)[0]/np.sum(wt,axis=0)[1],100*x.deeper_only.mean()/np.mean(x.fixed_loss-x.cap100_loss))
