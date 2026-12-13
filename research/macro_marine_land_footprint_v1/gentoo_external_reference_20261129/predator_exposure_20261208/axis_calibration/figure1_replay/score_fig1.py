"""Replay three-axis surface loss partition at 1000 km, fixed original geometry."""
import numpy as np,pandas as pd,zipfile,io,hashlib,json,sys,base64,zlib
from pathlib import Path
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist
from pyproj import Geod
from numba import njit
P=Path(sys.argv[1]); O=Path(__file__).parent; R=6371.0088
MASK='eJztVkEOgjAQXOKBZ/QpPA0SHwY3jz4BjQePkngoxlosHGR32yAVbEzsHEhnutNZApR2XUREREQolG75ErSJv4P2tzxWzvNab88FlfMEMY7lcN1yT8WFA1tEAytoNtMFKmEJdMGC0DZFRhMuSC1hmjXmxm5O0RogjyrF5BqqhQhfyHF4RDL+KvALpBaFlYvcEfhpmW0nI3MAlLcA5CMcFMipVBmJZRgFBJUasMu6AiDhmrYy+1hhSRG/DNepqg7dxByUH/qsG6zfOe6+0dwgGWf+G5vOKc0IY5uwnJik7IwJOT0Qgn/X+ASl3DUadSdcxvEHcnqNcN4XoZ9Rh2ep'
sha=lambda x:hashlib.sha256(x).hexdigest(); checks=0
common=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(MASK)),np.uint8))[:34135].astype(bool)
assert common.sum()==33711 and sha(common.tobytes())=='9f6c0b291ad4bfa823e172a940c9b3cf8b431ecc8a3b8c322935cd31d7087d13'
M=pd.read_csv(O/'input_manifest.csv').set_index('model'); assert len(M)==27
C=O/'checkpoints';C.mkdir(exist_ok=True)
def op(name,h):
 global checks
 p=P/name; assert sha(p.read_bytes())==h,(name,'zip hash');z=zipfile.ZipFile(p);assert z.testzip() is None
 if 'SHA256SUMS' in z.namelist():
  for line in z.read('SHA256SUMS').decode().splitlines():
   v,f=line.split(maxsplit=1);assert sha(z.read(f.removeprefix('./')))==v,(name,f);checks+=1
 return z
def npz(z,n):
 with np.load(io.BytesIO(z.read(n)),allow_pickle=False) as a:return dict(a)
def xyz(lat,lon):
 a,b=np.deg2rad(lat.astype(float)),np.deg2rad(lon.astype(float));return np.stack([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)],axis=-1)
with op('original_surface_geometry.zip',M.loc['FGOALS-g3','surface_sha256']) as z:
 old=npz(z,'offshore_fields.npz'); tiles=pd.read_csv(z.open('tile_support.csv')).tile
with op('regional_frame.zip','13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060') as z:
 f=pd.read_csv(z.open('opportunity_tiles.csv')).query('band_km==5 and tile in @tiles').sort_values('tile')
assert len(f)==1362
if not (O/'geometry.npz').exists():
 G=Geod(ellps='WGS84'); coords=xyz(old['lat'],old['lon']); tree=cKDTree(coords); q_all=[]; c_all=[]; roster=[]; support=[]
 for t in f.itertuples():
  k=np.array(tree.query_ball_point(xyz(np.array(t.lat),np.array(t.lon)),2*np.sin(1020/(2*R))),int)
  d=G.inv(np.full(len(k),t.lon),np.full(len(k),t.lat),old['lon'][k],old['lat'][k])[2]/1000
  q0=k[(d>2)&(d<=100)]; c0=k[(d>2)&(d<=1000)];q=np.sort(q0[common[q0]]);c=np.sort(c0[common[c0]])
  ok=len(q)>=5 and len(c)>=20 and len(q)>=.8*len(q0) and len(c)>=.8*len(c0)
  support.append([t.tile,len(q0),len(c0),len(q),len(c),ok])
  if ok:roster.append(t.tile);q_all.append(q);c_all.append(c)
 assert len(roster)==1346,(len(roster),len(f))
 assert f[f.tile.isin(roster)].block.nunique()==55
 # Packed arrays without pickle. Exact WGS84 distances determine membership.
 np.savez_compressed(O/'geometry.npz',tile=roster,q=np.concatenate(q_all),c=np.concatenate(c_all),q_ptr=np.r_[0,np.cumsum([len(x) for x in q_all])],c_ptr=np.r_[0,np.cumsum([len(x) for x in c_all])]);pd.DataFrame(support,columns=['tile','raw_q','raw_c','common_q','common_c','eligible']).to_csv(O/'geometry_support.csv',index=False)
 print('geometry built',len(roster),flush=True)
g=np.load(O/'geometry.npz'); tile=g['tile']; qlist=np.split(g['q'],g['q_ptr'][1:-1]);clist=np.split(g['c'],g['c_ptr'][1:-1]);assert len(tile)==1346
# Independent raw centre/month weight for annual variance: equal tile means.
weight=np.zeros(len(common));
for q in qlist:weight[q]+=1/len(q)/len(tile)
assert abs(weight.sum()-1)<1e-12
coords=xyz(old['lat'],old['lon']); reps=set(f[f.tile.isin(tile)].groupby('block').tile.min())

@njit(cache=True)
def minima(x,y,tol):
 out=np.empty((len(x),4))
 for i in range(len(x)):
  m0=m1=m2=mj=np.inf
  for j in range(len(y)):
   d0=abs(x[i,0]-y[j,0])/tol[0];d1=abs(x[i,1]-y[j,1])/tol[1];d2=abs(x[i,2]-y[j,2])/tol[2]
   m0=min(m0,d0);m1=min(m1,d1);m2=min(m2,d2);mj=min(mj,max(d0,d1,d2))
  out[i,0]=m0;out[i,1]=m1;out[i,2]=m2;out[i,3]=mj
 return out

def score(model):
 global checks
 checks=0; m=M.loc[model]; surf='original_surface_geometry.zip' if model=='FGOALS-g3' else f'surface-{model}.zip'
 with op(surf,m.surface_sha256) as z:a=npz(z,'offshore_fields.npz');rec=json.loads(z.read('receipt.json'))
 with op(f'annual-{model}.zip',m.annual_sha256) as z:b=npz(z,'annual_variance.npz');br=json.loads(z.read('receipt.json'))
 assert rec['model']==br['model']==model and rec['status']==br['status']=='EXECUTED'
 for k in ['sample_id','lat','lon']:np.testing.assert_array_equal(a[k],old[k])
 np.testing.assert_array_equal(a['sample_id'],b['sample_id']);assert a['valid'][common].all() and b['valid'][common].all()
 tol=np.sqrt(np.einsum('mca,c->a',b['variance'][:,common,:],weight[common])/3);assert np.all(tol>0)
 ni=a['native_index']; periods=[('historical_split','early','historical_split_2005-2014'),('ssp245_mid','past','ssp245_2041-2060'),('ssp585_mid','past','ssp585_2041-2060'),('ssp245_late','past','ssp245_2081-2100'),('ssp585_late','past','ssp585_2081-2100')]
 scales=[.5,1,2]; rows=[]; direct_checks=0
 for t,q,c in zip(tile,qlist,clist):
  _,qi,nq=np.unique(ni[q],return_index=True,return_counts=True); qr=q[qi];w=nq/len(q)
  _,ci,iv=np.unique(ni[c],return_index=True,return_inverse=True);cr=c[ci]
  for period,past,future in periods:
   data=[]
   for month in range(3):
    x=a[past][month,qr];y=a[future][month,cr]; assert np.isfinite(x).all() and np.isfinite(y).all()
    dm=minima(x,y,tol);mins=dm[:,:3];jm=dm[:,3]
    if t in reps and month==0:
     explicit=np.abs(x[:,None,:]-a[future][month,c][None,:,:])/tol
     np.testing.assert_allclose(explicit.min(axis=1),mins,rtol=0,atol=0);np.testing.assert_allclose(explicit.max(axis=2).min(axis=1),jm,rtol=0,atol=0);direct_checks+=len(x)*4
    data.append(np.c_[mins,jm])
   d=np.stack(data); mass=lambda v:float(np.mean(v@w))
   for scale in scales:
    fail=d>scale*(1+1e-10);u=fail[:,:,:3].any(axis=2);j=fail[:,:,3];assert (~u|j).all()
    row=dict(model=model,institution=rec['institution'],tile=int(t),period=period,scale=scale,sic_loss=mass(fail[:,:,0]),sst_loss=mass(fail[:,:,1]),sss_loss=mass(fail[:,:,2]),scalar_union=mass(u),joint_only=mass(j&~u),joint_loss=mass(j),joint_match=mass(~j))
    assert abs(row['scalar_union']+row['joint_only']-row['joint_loss'])<1e-12;rows.append(row)
 D=pd.DataFrame(rows);assert len(D)==1346*15
 D.to_csv(C/(model+'_tile.csv.gz'),index=False,compression={'method':'gzip','mtime':0});(C/(model+'_qa.json')).write_text(json.dumps(dict(model=model,tolerance=tol.tolist(),member_hash_checks=checks,direct_distance_minima_checks=direct_checks),indent=2));print(model,'done',tol,flush=True)
if len(sys.argv)>2 and sys.argv[2]!='geometry':
 for model in sys.argv[2:]:score(model)
