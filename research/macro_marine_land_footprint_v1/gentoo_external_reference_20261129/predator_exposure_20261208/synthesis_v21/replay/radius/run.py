from score_bridge_complete import *
import sys,tempfile,os
os.chdir(Path(__file__).resolve().parent)
source=Path(sys.argv[1]).resolve()
assert sha(source.read_bytes())=='b3ad34be87450cafa8d925af7d8833441c9f7ca06748992cfcec5c54200f2876'
tmp=tempfile.TemporaryDirectory()
inputs=Path(tmp.name)
with zipfile.ZipFile(source) as z:
 for n in z.namelist():
  if n.startswith(('vertical-','regional_frame','original_surface_geometry')):z.extract(n,inputs)
def setup():
    shared=dict(archive_sha256={},internal_member_checks=0)
    common=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(MASK)),np.uint8))[:34135].astype(bool)
    assert common.sum()==33711 and sha(common.tobytes())=='9f6c0b291ad4bfa823e172a940c9b3cf8b431ecc8a3b8c322935cd31d7087d13'
    with read_archive(inputs/'original_surface_geometry.zip','8d92c9a1a63f979853906767124fc18663396afbc9de963fc0805f7cae7d20fc',shared) as z:old=npz(z,'offshore_fields.npz')
    with read_archive(inputs/'regional_frame.zip','13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060',shared) as z:frame=pd.read_csv(z.open('opportunity_tiles.csv')).query('band_km==5 and tile in @TILES').sort_values('tile')
    assert len(frame)==38 and frame.block.nunique()==4
    geod=Geod(ellps='WGS84');geometry={t.tile:geod.inv(np.full(len(old['lat']),t.lon),np.full(len(old['lat']),t.lat),old['lon'],old['lat'])[2]/1000 for t in frame.itertuples()}
    return shared,common,old,frame,geometry
shared,common,old,frame,geometry=setup()
rows=[]
for model in MODELS:
 name=('vertical-regional-' if model in LOCAL else 'vertical-local-')+model+'.zip'
 o=load_model(inputs/name,MODELS[model][0],model,old,common,shared)
 A,W,iv,j,z=[o[k] for k in ['A','W','iv','j','depth']]
 for tile in frame.itertuples():
  d=geometry[tile.tile][o['idx']]
  def ids(r):
   f=(d>2)&(d<=r)
   assert (f & o['wet'][:,j]).sum()>=.8*f.sum()
   return np.unique(iv[f & o['wet'][:,j]],return_counts=True)
  q,w=ids(100);k=len(q);w=w/w.sum()
  c=ids(1000)[0]
  masks=[]
  for r in (100,300,500,1000):
   m=np.isin(c,ids(r)[0]);n=int(m.sum())
   a=np.arange(n+1)
   h=np.zeros(n+1);h[k:]=np.r_[1,np.cumprod(np.arange(n-k,0,-1)/np.arange(n,k,-1))][::-1]
   masks.append((r,m,n,h))
  for e in SCENARIOS[1:]:
   dif=abs(A['historical'][:,q,0][:,:,None,None,:]-A[e][:,c][:,None])
   for method,scale in SCALES:
    tol=np.array(MODELS[model][1] if method=='annual_sd' else [.25,.1])*scale
    ok=dif/tol<=MATCH
    t=ok[:,:,:,0,0];s=ok[:,:,:,0,1];joint=ok.all(-1)&W[c]
    flags=np.stack([t&s,t,s,t|s])
    for cap in [50,100]:
     deep=joint[:,:,:,z<=cap].any(-1)
     mat=np.stack([flags,flags|deep])
     for r,m,n,h in masks:
      count=n-mat[...,m].sum(-1)
      for mode,prob in [('full',1.*(count==n)),('equal',h[count])]:
       fixed,loss=(prob@w).mean(-1)
       rec=fixed-loss
       a,b,c1,u=rec
       split=a-b-c1+u
       assert -1e-10<=split<=a+1e-10
       rows.append([model,tile.tile,tile.block,r,e,method,scale,cap,mode,n,k,fixed[0],loss[0],max(0,split),max(0,a-split)])
 print(model,flush=True)
df=pd.DataFrame(rows,columns='model tile block radius scenario method scale cap mode n k fixed loss split absent'.split())
df.to_csv('tile.csv.gz',index=False)
