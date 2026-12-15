import numpy as np, pandas as pd, zipfile, hashlib, json, io, base64, zlib, sys
from pathlib import Path
from scipy.spatial import cKDTree
from pyproj import Geod
P=Path(sys.argv[1] if len(sys.argv)>1 else '/mnt/data'); O=Path(__file__).parent
MASK='eJztVkEOgjAQXOKBZ/QpPA0SHwY3jz4BjQePkngoxlosHGR32yAVbEzsHEhnutNZApR2XUREREQolG75ErSJv4P2tzxWzvNab88FlfMEMY7lcN1yT8WFA1tEAytoNtMFKmEJdMGC0DZFRhMuSC1hmjXmxm5O0RogjyrF5BqqhQhfyHF4RDL+KvALpBaFlYvcEfhpmW0nI3MAlLcA5CMcFMipVBmJZRgFBJUasMu6AiDhmrYy+1hhSRG/DNepqg7dxByUH/qsG6zfOe6+0dwgGWf+G5vOKc0IY5uwnJik7IwJOT0Qgn/X+ASl3DUadSdcxvEHcnqNcN4XoZ9Rh2ep'
models={'FGOALS-g3':('b0b76c5265fa252f29118492221bdc4a2d09b7b8feba1bae91d6306fb33bf7d0',(.36041677583491027,.12553532295842099)), 'MPI-ESM1-2-LR':('7edbfd0423318ffd8d542e9649dd29b8d06f0626d79644cf7d72184a7d716648',(.92882043200134778,.3439062437804839)), 'CIESM':(None,(.70182397265694574,.2275406163185256))}
models['CIESM']=('38b6a10c3b44eccd48cd3fbf98f25b4cc976b0cdc4178edf66004236982f5da1',models['CIESM'][1])
models.update({
'BCC-CSM2-MR':('526ac7ef416b93147a773162b8d4c1fa178bcc7d93bd30e263253827304a3b41',(.60496860386159212,.1447729529691644)),
'CESM2':('c0bb49ba61201e8bb288a1da2e3b93c26d0b483e23239e3047770c0175f50e69',(.81128648009105309,.32608657149183617)),
'EC-Earth3':('1bfc3414410b2790a29729c1af20c6bce66c8f5b1d860574f080dea071abc645',(1.0716206612466883,.56913179109497924)),
'EC-Earth3-Veg-LR':('4e66c0c56d52739d2c19b92473b8a18e11a397ae67c049325207b5e164d04957',(.90207935241981985,.54547997454363306)),
'MRI-ESM2-0':('f6ebfc48a654a932093332a9decd64afe351bef0390eb976fd179c74bbd7f947',(.74371148358061467,.17849173914936811)),
'CanESM5':('3b00638aad56639c0e8e8e0f26af5169cf261a0e2efaa220121f031406128137',(.8528432602227574,.33420097515679864)),
'CanESM5-CanOE':('d69547f825fb59e6f9e90d10918fece7d4435e06021aa6dd036fa3b062893fca',(.8809400521310002,.3238770113450488)),
'CESM2-WACCM':('03a8439d49e705686e242c42f1879e724133f7ac3f098791f6174b95aad6a479',(.9069370201502858,.363509910521724)),
'CMCC-CM2-SR5':('177e918ef97b77e6b6c8617bf7e0c9d33c0ad291a1e53a34926914a09912fbe0',(.7378680777449962,.425016390140166)),
'HadGEM3-GC31-LL':('5fd68bf02e508c05115b44437529335bb3dd7e7b6d86118a8ec825e80a76717c',(1.0033935432558005,.5145387373408212)),
})
anchors={'BISC':(-64.8114,-63.7775),'GOPT':(-60.7309,-45.5863)}
sha=lambda x:hashlib.sha256(x).hexdigest(); checks=0; hashes={}
def read(name,digest):
 global checks
 path=P/name; assert digest and sha(path.read_bytes())==digest,(name,'archive'); hashes[name]=digest
 z=zipfile.ZipFile(path); assert z.testzip() is None
 for line in (z.read('SHA256SUMS').decode().splitlines() if 'SHA256SUMS' in z.namelist() else []):
  h,f=line.split(maxsplit=1); assert sha(z.read(f.removeprefix('./')))==h,(name,f);checks+=1
 return z
def npz(z,name):
 with np.load(io.BytesIO(z.read(name)),allow_pickle=False) as a:return dict(a)
common=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(MASK)),np.uint8))[:34135].astype(bool)
assert common.sum()==33711 and sha(common.tobytes())=='9f6c0b291ad4bfa823e172a940c9b3cf8b431ecc8a3b8c322935cd31d7087d13'
with read('original_surface_geometry.zip','8d92c9a1a63f979853906767124fc18663396afbc9de963fc0805f7cae7d20fc') as z: old=npz(z,'offshore_fields.npz')
# Existing frozen 38-tile regional geometry and four radii; primary SD1 only.
TILES=[146398,147097,147099,147788,147789,147799,147800,148488,148500,149898,150601,151299,151999,154101,154801,154802,154803,155501,155502,156202,156203,156895,156896,156902,156903,157601,158301,158302,159697,159702,160398,160402,160403,161103,161104,161804,161805,167409]
with read('regional_frame.zip','13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060') as z:
 f=pd.read_csv(z.open('opportunity_tiles.csv')).query('band_km==5 and tile in @TILES').sort_values('tile')
assert len(f)==38 and f.block.nunique()==4
G=Geod(ellps='WGS84'); exps=['historical','ssp245','ssp585']; rows=[]; support=[]; comparisons=[]; bool_checks=0
geometry={}
for t in f.itertuples():
 dd=G.inv(np.full(len(old['lat']),t.lon),np.full(len(old['lat']),t.lat),old['lon'],old['lat'])[2]/1000
 geometry[t.tile]=dd
batch_model=sys.argv[2] if len(sys.argv)>2 else None
assert batch_model is None or batch_model in models
for model,(h,sc) in models.items():
 if batch_model is not None and model!=batch_model:continue
 name=('vertical-regional-' if model in ['FGOALS-g3','CIESM','MPI-ESM1-2-LR'] else 'vertical-local-')+model+'.zip'
 with read(name,h) as zz:
  a=npz(zz,'vertical_fields.npz'); rec=json.loads(zz.read('receipt.json'))
  prior=pd.read_csv(zz.open('depth_reference_tile.csv')) if 'depth_reference_tile.csv' in zz.namelist() else None
 assert rec['status']=='EXTRACTED' and rec['model']==model and rec['original_native_replay']
 idx=a['raw_index']; assert len(set(idx))==len(idx) and common[idx].all()
 for k in ['sample_id','lat','lon']: np.testing.assert_array_equal(a[k],old[k][idx])
 z=a['depth_m']; j=int(np.argmin(abs(z-30))); assert abs(z[j]-30)<=10 and j>0 and j+1<len(z)
 upoff=z[j]-z[j-1]; downoff=z[j+1]-z[j]; assert max(upoff,downoff)/min(upoff,downoff)<=1.25 and abs(upoff-downoff)<=2
 wet=np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in exps]); wet &= wet[:,0,None]
 ni=a['native_index']; _,first,iv=np.unique(ni,return_index=True,return_inverse=True)
 for e in exps: np.testing.assert_array_equal(a[e],a[e][:,first[iv]])
 A={e:a[e][:,first,:] for e in exps};W=wet[first];tol=np.array(sc)
 for t in f.itertuples():
  alld=geometry[t.tile];dd=alld[idx]; q0=np.flatnonzero((dd>2)&(dd<=100)); q=q0[wet[q0,j]]
  np.testing.assert_array_equal(np.sort(idx[q0]),np.flatnonzero((alld>2)&(alld<=100)&common))
  qs,counts=np.unique(iv[q],return_counts=True);w=counts/len(q)
  assert len(q)>=5 and len(q)>=.8*len(q0)
  for radius in [100,300,500,1000]:
   c0=np.flatnonzero((dd>2)&(dd<=radius));np.testing.assert_array_equal(np.sort(idx[c0]),np.flatnonzero((alld>2)&(alld<=radius)&common))
   c=c0[wet[c0,j]];cs=np.unique(iv[c]);gate=len(c)>=(5 if radius==100 else 20) and len(c)>=.8*len(c0);assert gate
   ca=c[wet[c,j-1]&wet[c,j+1]];cas=np.unique(iv[ca]); ag=len(ca)>=(5 if radius==100 else 20) and len(ca)>=.8*len(c0)
   if radius in [100,1000]:assert ag
   base=dict(model=model,tile=t.tile,block=t.block,radius=radius,ref_depth=z[j],offset_up=upoff,offset_down=downoff)
   support.append(dict(**base,q_raw=len(q),q_original=len(q0),target_raw=len(c),target_original=len(c0),q_native=len(qs),target_native=len(cs),adjacent_raw=len(ca),adjacent_native=len(cas),adjacent_eligible=ag))
   for e in exps[1:]:
    scores=[];adj_scores=[]
    for month in range(3):
     x=A['historical'][month,qs,j]; y=A[e][month,cs]
     def nearest(y):
      global bool_checks
      if not len(y):return np.full(len(x),np.inf)
      val=cKDTree(y/tol).query(x/tol,p=np.inf)[0]
      if t.tile in f.groupby('block').tile.min().values and radius in [100,1000] and month==0:
       direct=np.max(np.abs((x[:,None,:]-y[None,:,:])/tol),axis=-1).min(axis=1)
       np.testing.assert_allclose(val,direct,rtol=1e-10,atol=1e-10);bool_checks+=len(x)
      return val
     scores.append(np.stack([nearest(y[W[cs,k],k]) for k in range(len(z))],axis=1))
     if radius in [100,1000]:
      ay=A[e][month,cas];adj_scores.append(np.stack([nearest(ay[:,k]) for k in [j-1,j,j+1]],axis=1))
    hit=np.array(scores)<=1+1e-10;fixed=hit[:,:,j];cap=hit.any(axis=2);down=hit[:,:,j+1:].any(axis=2);up=hit[:,:,:j].any(axis=2)
    mass=lambda v:float(np.mean(v@w))
    row=dict(**base,scenario=e,fixed_loss=mass(~fixed),cap50_loss=mass(~hit[:,:,z<=50].any(axis=2)),cap100_loss=mass(~cap),deeper_only=mass(~fixed&down&~up),shallower_only=mass(~fixed&up&~down),both=mass(~fixed&up&down))
    assert abs(row['fixed_loss']-row['cap100_loss']-row['deeper_only']-row['shallower_only']-row['both'])<1e-10
    assert row['fixed_loss']+1e-10>=row['cap50_loss']>=row['cap100_loss']-1e-10
    if radius in [100,1000]:
     ah=np.array(adj_scores)<=1+1e-10;af=ah[:,:,1];al=~af&ah[:,:,2]&~ah[:,:,0];au=~af&ah[:,:,0]&~ah[:,:,2]
     row.update(adj_lower_only=mass(al),adj_upper_only=mass(au),adj_delta=mass(al)-mass(au))
    rows.append(row)
    if radius==1000 and prior is not None:
     pp=prior.query('tile==@t.tile and primary and scenario==@e and method=="annual_sd" and scale==1');assert len(pp)==1
     for col,col2 in [('fixed_loss','depth_same'),('cap50_loss','depth_cap50'),('cap100_loss','depth_cap100')]:
      error=abs(row[col]-float(pp.iloc[0][col2]));assert error<1e-10;comparisons.append(error)
 print(model,'done',flush=True)
if batch_model is not None:
 out=O/'checkpoints';out.mkdir(exist_ok=True)
 pd.DataFrame(rows).to_csv(out/(batch_model+'_tile.csv'),index=False);pd.DataFrame(support).to_csv(out/(batch_model+'_support.csv'),index=False)
 (out/(batch_model+'_qa.json')).write_text(json.dumps(dict(archive_sha256=hashes,internal_member_checks=checks,independent_distance_checks=bool_checks,prior_stage2_tile_comparisons=len(comparisons),prior_stage2_tile_max_error=max(comparisons,default=0))))
 sys.exit(0)
D=pd.DataFrame(rows);S=pd.DataFrame(support);assert len(D)==13*38*4*2 and len(S)==13*38*4
D.to_csv(O/'figure4_tile.csv',index=False);S.to_csv(O/'figure4_support.csv',index=False)
cols=['fixed_loss','cap50_loss','cap100_loss','deeper_only','shallower_only','both','adj_lower_only','adj_upper_only','adj_delta']
M=D.groupby(['model','scenario','radius'],as_index=False)[cols].mean();M.to_csv(O/'figure4_model.csv',index=False)
E=M.groupby(['scenario','radius'],as_index=False)[cols].mean();E.to_csv(O/'figure4_ensemble.csv',index=False)
# Compare independent published aggregate receipt at four decimal percent rounding.
published={'ssp245':[[44.8119,20.5168,14.2024],[10.1323,.9006,.6843],[2.0468,0,0],[.6155,0,0]],'ssp585':[[71.1727,46.3007,29.5267],[40.8862,7.5701,4.0027],[26.4354,.4753,.1488],[4.6266,.1573,0]]}
err=[]
for e,vals in published.items():
 actual=E.query('scenario==@e').sort_values('radius')[cols[:3]].to_numpy()*100
 err.extend(abs(actual-np.array(vals)).ravel())
assert max(err)<=0.000051,max(err)
for e,u,l in [('ssp585',.030897,11.137519),('ssp245',.117186,18.292377)]:
 x=E.query('scenario==@e and radius==100').iloc[0];assert abs(x.adj_upper_only*100-u)<.000001 and abs(x.adj_lower_only*100-l)<.000001
qa=dict(archive_sha256=hashes,internal_member_checks=checks,independent_distance_checks=bool_checks,prior_stage2_tile_comparisons=len(comparisons),prior_stage2_tile_max_error=max(comparisons),published_aggregate_max_error_pp=float(max(err)),rows=len(D),support_rows=len(S),model_rows=len(M),ensemble_rows=len(E))
(O/'qa.json').write_text(json.dumps(qa,indent=2));print(E.to_string(index=False));print(qa)
