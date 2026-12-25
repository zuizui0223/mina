from pathlib import Path
import sys,zipfile,io,json,base64,zlib,hashlib
import numpy as np,pandas as pd
root=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import run as r
cfg=r.cfg
arc=Path(sys.argv[2])
assert r.sha(arc.read_bytes())=='b3ad34be87450cafa8d925af7d8833441c9f7ca06748992cfcec5c54200f2876'
z=zipfile.ZipFile(arc)
ts=pd.read_csv(r.R/'out/roster.csv')
r.mask=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(cfg['MASK'])),np.uint8))[:34135].astype(bool)
r.experiments=['historical','ssp245','ssp585']
r.caps={sp:np.minimum(t.cap_time.to_numpy(),100) for sp,t in r.tab('Signy_q95.csv').groupby('species')}
r.season_index={sp:g.reset_index(drop=True).groupby(['season','stage'],dropna=False).indices for sp,g in r.tab('Signy_q95.csv').groupby('species')}
r.seasons=[];r.support=[];r.scores=[];r.qa=dict(cap_checks=0,level_checks=0)
r.geo=r.read_np(z.read('original_surface_geometry.zip'),None,'offshore_fields.npz')
r.ds={str(t.tile):r.dists(t.lat,t.lon,r.geo['lat'],r.geo['lon']) for t in ts.itertuples()}
miss=pd.read_csv(r.R/'out/coverage_by_tile.csv').query('radius==100 and n_valid!=13')
audit=[]
for row in pd.read_csv(r.R/'acquisition/input_plan.csv').itertuples():
 m=row.model
 surf=r.read_np(z.read(row.surface_member),row.surface_sha256,'offshore_fields.npz')
 a,b=[x[0] for x in r.get_archive(z,m)]
 assert np.array_equal(a['depth_m'],b['depth_m'])
 for orig in (a,b):
  np.testing.assert_array_equal(surf['native_index'][orig['raw_index']],orig['native_index'])
 f={}
 for k in a:
  if k=='depth_m':f[k]=a[k];continue
  f[k]=np.concatenate([a[k],b[k]],axis=1 if k in r.experiments else 0)
 n,ix,rev=np.unique(f['native_index'],return_index=True,return_inverse=True)
 for e in r.experiments:np.testing.assert_array_equal(f[e],f[e][:,ix[rev]])
 for t in miss.itertuples():
  k=str(t.tile);d=r.ds[k]
  q=np.flatnonzero((d>2)&(d<=100)&r.mask)
  j=surf['native_index'][q]
  found=np.isin(j,n)
  direct=np.isin(q,f['raw_index'])
  audit.append(dict(tile=t.tile,model=m,frame=len(q),direct=direct.sum(),identical_native=found.sum(),native_missing=len(np.setdiff1d(j,n))))
  if not found.all():continue
  g=dict(raw_index=q,lat=surf['lat'][q],lon=surf['lon'][q],sample_id=surf['sample_id'][q],depth_m=a['depth_m'],native_index=j)
  for e in r.experiments:g[e]=f[e][:,ix[np.searchsorted(n,j)]]
  r.evaluate(g,[k],m,np.array(cfg['MODELS'][m][1]),True)
df=pd.DataFrame(audit);df.to_csv(root/'audit.csv',index=False)
print(df.assign(full=df.frame==df.identical_native,raw=df.frame==df.direct).groupby('tile')[['full','raw']].sum())
out=pd.DataFrame(r.scores)
if len(out):
 out['group']='expanded';out.to_csv(root/'scores.csv',index=False);print(out.groupby('site').model.nunique())
