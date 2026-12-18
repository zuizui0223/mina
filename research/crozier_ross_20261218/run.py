import sys,zipfile,io,json,hashlib,zlib,base64
from pathlib import Path
import numpy as np,pandas as pd
from scipy.spatial import cKDTree
from pyproj import Geod
for line in Path('inputs.sha256').read_text().splitlines():
 h,f=line.split()
 assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
cfg=json.load(open('constants.json'))
archive=Path(sys.argv[1])
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='b3ad34be87450cafa8d925af7d8833441c9f7ca06748992cfcec5c54200f2876'
z=zipfile.ZipFile(archive)
def get(n):
 with zipfile.ZipFile(io.BytesIO(z.read(n))) as f:return dict(np.load(io.BytesIO(f.read('offshore_fields.npz' if n.startswith('original') else 'vertical_fields.npz'))))
geo=get('original_surface_geometry.zip');mask=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(cfg['MASK'])),np.uint8))[:34135].astype(bool)
def dist(lat,lon,x,y):
 return Geod(ellps='WGS84').inv(np.full(len(x),lon),np.full(len(x),lat),y,x)[2]/1000
cro=pd.read_csv('crozier_anonymous_caps.csv')
sig=pd.read_csv('Signy_q95.csv').query("species=='ADPE'")
caps={'Signy_time95':sig.cap_time,'Signy_dive95':sig.cap_dive,'Signy_dive95_QC':sig[sig.cap_time<=200].cap_dive}
for (kind,q),g in cro.groupby(['kind','quantile']):
 assert len(g)==g.anon.nunique()==39 and g.n.min()>=20
 assert g.n.sum()==(20322 if kind=='crozier_all' else 15219)
 caps[kind+str(round(100*q))]=g.cap
caps={k:np.minimum(v.to_numpy(),100) for k,v in caps.items()}
ref=pd.read_csv('paired.csv').query('lon>0')
assert len(ref)==48 and ref.tile.nunique()==16 and ref.block.nunique()==3
sites=ref.drop_duplicates('tile')
audit=[];rows=[];errors=[]
for m in cfg['LOCAL']:
 a=get('vertical-local-'+m+'.zip')
 depth=a['depth_m'];j=np.argmin(abs(depth-30))
 tol=np.array(cfg['MODELS'][m][1])
 wet=np.logical_and.reduce([np.isfinite(a[k]).all(axis=(0,3)) for k in ['historical','ssp245','ssp585']])
 anchors=[('Ross100',t.tile,t.block,t.lat,t.lon,100) for t in sites.itertuples()]
 anchors += [('Cape'+str(r),0,'Cape',-77.4592,169.2571,r) for r in [100,125,150,200]]
 for area,tile,block,lat,lon,r in anchors:
  d=dist(lat,lon,geo['lat'],geo['lon'])
  ids=np.flatnonzero((d>2)&(d<=r)&mask)
  ind=np.flatnonzero(np.isin(a['raw_index'],ids))
  ix=ind[wet[ind,j]&wet[ind,0]]
  native=len(np.unique(a['native_index'][ix]))
  ok=len(ind)==len(ids) and len(ix)>=max(5,.8*len(ids))
  audit.append([area,tile,m,len(ids),len(ind),len(ix),native,d[a['raw_index'][ix]].min(initial=np.inf),ok])
  if not ok:continue
  for e in ['ssp245','ssp585']:
   needs=[]
   for month in range(3):
    X=a['historical'][month,ix,j]/tol
    valid=wet[ix];Y=a[e][month,ix][valid]/tol
    lev=depth[np.nonzero(valid)[1]]
    hits=cKDTree(Y).query_ball_point(X,r=1+1e-10,p=np.inf)
    first=np.array([lev[h].min() if h else np.inf for h in hits])
    if month==0:
     direct=np.where((np.abs(X[:,None,:]-Y).max(axis=2)<=1+1e-10),lev,np.inf).min(axis=1)
     np.testing.assert_array_equal(first,direct)
    needs.extend(first)
   u=np.array(needs)
   residual=100*(u>100).mean()
   for key,c in caps.items():
    miss=100*(u[:,None]>c).mean(axis=0)
    if tile and key=='Signy_time95':
     t=ref[(ref.tile==tile)&(ref.model==m)].iloc[0]
     errors.extend([abs(residual-t['to100_pct_'+e]),abs(miss.mean()-t['ADPE_pct_'+e])])
    rows.append([area,tile,block,m,e,key,len(c),np.median(c),miss.mean(),residual,miss.mean()-residual])
assert len(errors)==192 and max(errors)<1e-8
print('Signy audit',len(errors),max(errors))
a=pd.DataFrame(audit,columns='area tile model frame archived wet native nearest_km passed'.split())
a.to_csv('coverage.csv',index=False)
print(a.query('tile==0').to_string(index=False))
df=pd.DataFrame(rows,columns='area tile block model scenario group n median_m loss residual gain'.split())
df=df[df.groupby('area').model.transform('nunique')==3]
assert (df.gain>=-1e-9).all()
df.to_csv('scores.csv',index=False)
idx=['area','group','tile','block','model']
w=df.set_index(idx+['scenario'])[['loss','residual','gain']].unstack()
w.columns=['_'.join(k) for k in w.columns]
w['delta']=w.gain_ssp585-w.gain_ssp245
w=w.reset_index()
assert w.delta.notna().all()
y=w.groupby(['area','group'])[list(w.columns[5:])].mean()
y['positive']=w.delta.gt(1e-9).groupby([w.area,w.group]).sum()
y['block_delta']=w.groupby(['area','group','block']).delta.mean().groupby(level=[0,1]).mean()
y.to_csv('summary.csv')
v=w.groupby(['area','group','model']).delta.mean()
v.to_csv('models.csv')
print(y.reset_index().query("area=='Ross100' or group=='crozier_all95'").round(3).to_string(index=False))
print(v.loc['Ross100','crozier_all95'])
