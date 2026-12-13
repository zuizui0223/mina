"""Replay primary SD1, 1000-km archived thermohaline geometry, no new estimand."""
import numpy as np,pandas as pd,zipfile,io,hashlib,json,sys,base64,zlib
from pathlib import Path
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist
from pyproj import Geod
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

def score(model):
 global checks
 checks=0; m=M.loc[model]; surf='original_surface_geometry.zip' if model=='FGOALS-g3' else f'surface-{model}.zip'
 with op(surf,m.surface_sha256) as z:a=npz(z,'offshore_fields.npz');rec=json.loads(z.read('receipt.json'))
 with op(f'annual-{model}.zip',m.annual_sha256) as z:b=npz(z,'annual_variance.npz');br=json.loads(z.read('receipt.json'))
 assert rec['model']==br['model']==model and rec['status']==br['status']=='EXECUTED'
 for k in ['sample_id','lat','lon']:np.testing.assert_array_equal(a[k],old[k])
 np.testing.assert_array_equal(a['sample_id'],b['sample_id']);assert a['valid'][common].all() and b['valid'][common].all()
 tol=np.sqrt(np.einsum('mca,c->a',b['variance'][:,common,:],weight[common])/3);assert np.all(tol>0)
 ni=a['native_index']; arrays=[a[k] for k in ['past','ssp245_2081-2100','ssp585_2081-2100']];
 rows=[]; direct_checks=0; sphere_checks=0
 for t,q,c in zip(tile,qlist,clist):
  _,qi,nq=np.unique(ni[q],return_index=True,return_counts=True); qr=q[qi];w=nq/len(q)
  _,ci,iv=np.unique(ni[c],return_index=True,return_inverse=True);cr=c[ci]; cc=coords[c]; data=[]
  for month in range(3):
   x=arrays[0][month,qr]; y0=arrays[1][month,cr]; y1=arrays[2][month,cr]; ys=[y0,y1]; assert np.isfinite(x).all() and np.isfinite(ys).all()
   # same target native cell tests, exact raw-centre multiplicity for queries
   matches=[np.abs(x[:,None,:]-y[None,:,:])<=tol[None,None,:]*(1+1e-10) for y in ys]
   mass=lambda v:float(w@v)
   d={}; indiv=[]; dis=[]
   for j,h in enumerate(matches):
    pre=['mod','high'][j]; I=h.any(axis=1); all3=I.all(axis=1); joint=h.all(axis=2).any(axis=1); ts=I[:,1]&I[:,2]; jts=(h[:,:,1]&h[:,:,2]).any(axis=1); disj=ts&~jts; indiv.append(ts); dis.append(disj)
    d.update({pre+'_ts_union':mass(~ts),pre+'_ts_disjoint':mass(disj),pre+'_ts_joint':mass(jts),pre+'_union3':mass(~all3),pre+'_joint_only3':mass(all3&~joint),pre+'_joint_loss3':mass(~joint)})
    flags=[]
    for name,i,k in [('ice_temp',0,1),('ice_salt',0,2),('temp_salt',1,2)]:
     fl=all3&~(h[:,:,i]&h[:,:,k]).any(axis=1);flags.append(fl);d[pre+'_'+name]=mass(fl)
    d[pre+'_empty_pair']=mass(np.logical_or.reduce(flags));d[pre+'_triple_only']=d[pre+'_joint_only3']-d[pre+'_empty_pair']
    if t in reps and month==0:
     explicit=(np.abs((x[:,None,:]-arrays[j+1][month,c][None,:,:])/tol)<=1+1e-10)
     np.testing.assert_array_equal(explicit,h[:,iv,:]);direct_checks+=explicit.size
   paired=indiv[0]&indiv[1];d['paired']=mass(paired)
   for j,h in enumerate(matches):
    pre=['mod','high'][j];d[pre+'_paired_disjoint_mass']=mass(paired&dis[j]);dist=np.zeros(len(qr))
    # Minimum great-circle distance between RAW sampled centers, not native-cell representatives.
    for k in np.flatnonzero(paired&dis[j]):
     aa=cc[h[k,iv,1]];bb=cc[h[k,iv,2]];assert len(aa) and len(bb)
     if len(aa)>len(bb):aa,bb=bb,aa
     chord=float(cKDTree(bb).query(aa,k=1)[0].min());dist[k]=2*R*np.arcsin(min(1,chord/2))
     if t in reps and month==0 and sphere_checks<200:
      check=2*R*np.arcsin(min(1,cdist(aa,bb).min()/2));assert abs(check-dist[k])<1e-9;sphere_checks+=1
    d[pre+'_paired_distance_mass']=mass(dist)
   # Original two-factor swaps: all-query TS disjoint, both axes scalar available.
   def ts_disjoint(T,S):return mass(T.any(axis=1)&S.any(axis=1)&~(T&S).any(axis=1))
   d['T_high_S_mod']=ts_disjoint(matches[1][:,:,1],matches[0][:,:,2]);d['T_mod_S_high']=ts_disjoint(matches[0][:,:,1],matches[1][:,:,2])
   dy=(y1-y0).mean(axis=0);hybrids=[y0+dy,y1-dy]
   for name,y in zip(['mean_only','residual_only'],hybrids):
    h=np.abs(x[:,None,1:]-y[None,:,1:])<=tol[None,None,1:]*(1+1e-10);d[name]=ts_disjoint(h[:,:,0],h[:,:,1])
   data.append(d)
  row={k:float(np.mean([d[k] for d in data])) for k in data[0]};row['tile']=int(t);rows.append(row)
 D=pd.DataFrame(rows);D.insert(0,'model',model);D.insert(1,'institution',rec['institution']);assert len(D)==1346
 D.to_csv(C/(model+'_tile.csv'),index=False);(C/(model+'_qa.json')).write_text(json.dumps(dict(model=model,tolerance=tol.tolist(),member_hash_checks=checks,direct_boolean_checks=direct_checks,sphere_checks=sphere_checks),indent=2));print(model,'done',tol,flush=True)
if len(sys.argv)>2 and sys.argv[2]!='geometry':
 for model in sys.argv[2:]:score(model)
