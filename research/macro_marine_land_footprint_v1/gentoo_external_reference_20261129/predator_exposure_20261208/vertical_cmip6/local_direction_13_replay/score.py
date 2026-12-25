import numpy as np, pandas as pd, zipfile, hashlib, json, io, base64, zlib, sys
from pathlib import Path
from scipy.spatial import cKDTree
from pyproj import Geod
P=Path(sys.argv[1] if len(sys.argv)>1 else '/mnt/data'); O=Path(__file__).parent
MASK='eJztVkEOgjAQXOKBZ/QpPA0SHwY3jz4BjQePkngoxlosHGR32yAVbEzsHEhnutNZApR2XUREREQolG75ErSJv4P2tzxWzvNab88FlfMEMY7lcN1yT8WFA1tEAytoNtMFKmEJdMGC0DZFRhMuSC1hmjXmxm5O0RogjyrF5BqqhQhfyHF4RDL+KvALpBaFlYvcEfhpmW0nI3MAlLcA5CMcFMipVBmJZRgFBJUasMu6AiDhmrYy+1hhSRG/DNepqg7dxByUH/qsG6zfOe6+0dwgGWf+G5vOKc0IY5uwnJik7IwJOT0Qgn/X+ASl3DUadSdcxvEHcnqNcN4XoZ9Rh2ep'
models={'FGOALS-g3':('aff70b0d9258c9d27548a7b375041e9849513163b02f4bb61e46fe661baabbcd',(.36041677583491027,.12553532295842099)), 'MPI-ESM1-2-LR':('75d14e4b674e7a28413453f02aa6b5812948ef5f1709bae40549e28e09523ca4',(.92882043200134778,.3439062437804839)), 'CIESM':(None,(.70182397265694574,.2275406163185256))}
models['CIESM']=('3e83df13a776f466b86b3de71aead1fc950992282c77c740d74c13115abe93a3',models['CIESM'][1])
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
 for line in z.read('SHA256SUMS').decode().splitlines():
  h,f=line.split(maxsplit=1); assert sha(z.read(f.removeprefix('./')))==h,(name,f);checks+=1
 return z
def npz(z,name):
 with np.load(io.BytesIO(z.read(name)),allow_pickle=False) as a:return dict(a)
common=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(MASK)),np.uint8))[:34135].astype(bool)
assert common.sum()==33711 and sha(common.tobytes())=='9f6c0b291ad4bfa823e172a940c9b3cf8b431ecc8a3b8c322935cd31d7087d13'
with read('original_surface_geometry.zip','8d92c9a1a63f979853906767124fc18663396afbc9de963fc0805f7cae7d20fc') as z: old=npz(z,'offshore_fields.npz')
D=[]
for name,h in [('adpe','f25dd2c3ecdaadd17fdcfe50f66d4436cad3b4c9b42701597ced5af6121aad4d'),('chpe','f13f573448e432b785b9b1bcd1acb7638b8996726437047b87a19ccc655f8b6e'),('gepe','1d4b26de9f86b41c604f6ace1d5362b856cf0af7413223bba2b561ca38ad3fc4')]:
 with read('signy-'+name+'.zip',h) as z:D.append(pd.read_csv(z.open('envelopes.csv')))
d=pd.concat(D).query("site=='SI' and kind=='time_samples' and window_min==61 and quantile==0.95 and boundary_m==0").copy()
assert d.groupby('species').size().to_dict()=={'ADPE':47,'CHPE':118,'GEPE':11}
assert not d.duplicated(['species','anon']).any()
G=Geod(ellps='WGS84')
def dist(la,lo,lat,lon):return G.inv(np.full(len(lat),lo),np.full(len(lat),la),lon,lat)[2]/1000
exps=['historical','ssp245','ssp585']; physical=[]; species=[]; support=[]; levelrows=[]
for model,(h,sc) in models.items():
 if not h:continue
 with read('vertical-local-'+model+'.zip',h) as zz:
  a=npz(zz,'vertical_fields.npz'); rec=json.loads(zz.read('receipt.json'))
 assert rec['status']=='EXTRACTED' and rec['model']==model and rec['original_native_replay']
 idx=a['raw_index']; assert len(set(idx))==len(idx) and common[idx].all()
 for k in ['sample_id','lat','lon']:np.testing.assert_array_equal(a[k],old[k][idx])
 z=a['depth_m']; j=int(np.argmin(abs(z-30))); assert abs(z[j]-30)<=10
 wet=np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in exps]);wet &= wet[:,0,None]
 ni=a['native_index']; _,first,iv=np.unique(ni,return_index=True,return_inverse=True)
 for e in exps:np.testing.assert_array_equal(a[e],a[e][:,first[iv]])
 A={e:a[e][:,first,:] for e in exps};W=wet[first]
 for site,(la,lo) in anchors.items():
  all_dist=dist(la,lo,old['lat'],old['lon']); dd=all_dist[idx]
  q0=np.flatnonzero((dd>2)&(dd<=100)); qexp=np.flatnonzero((all_dist>2)&(all_dist<=100)&common)
  np.testing.assert_array_equal(np.sort(idx[q0]),qexp)
  q=q0[wet[q0,j]]; qs,counts=np.unique(iv[q],return_counts=True); w=counts/max(len(q),1)
  for radius in [100]:
   c0=np.flatnonzero((dd>2)&(dd<=radius)); cexp=np.flatnonzero((all_dist>2)&(all_dist<=radius)&common)
   np.testing.assert_array_equal(np.sort(idx[c0]),cexp)
   c=c0[wet[c0,j]];cs=np.unique(iv[c]); gate=len(q)>=5 and len(c)>=(5 if radius==100 else 20) and len(q)>=.8*len(q0) and len(c)>=.8*len(c0)
   adj=(j>0 and j+1<len(z) and max(z[j]-z[j-1],z[j+1]-z[j])/min(z[j]-z[j-1],z[j+1]-z[j])<=1.25 and abs((z[j]-z[j-1])-(z[j+1]-z[j]))<=2)
   ca=c[wet[c,j-1]&wet[c,j+1]] if adj else np.array([],int); cas=np.unique(iv[ca]); ag=bool(gate and adj and len(ca)>=(5 if radius==100 else 20) and len(ca)>=.8*len(c0))
   base=dict(model=model,site=site,radius=radius,ref_depth=z[j],offset_up=z[j]-z[j-1] if j>0 else np.nan,offset_down=z[j+1]-z[j] if j+1<len(z) else np.nan);support.append(dict(**base,q_raw=len(q),q_original=len(q0),target_raw=len(c),target_original=len(c0),q_native=len(qs),target_native=len(cs),eligible=gate,adjacent_raw=len(ca),adjacent_native=len(cas),adjacent_eligible=ag))
   if not gate:continue
   assert abs(w.sum()-1)<1e-12
   for e in exps[1:]:
    for method,tol,mults in [('annual_sd',np.array(sc),[.5,1,2]),('absolute',np.array([.25,.1]),[1])]:
     scores=[];adj_scores=[]
     for month in range(3):
      x=A['historical'][month,qs,j]; y=A[e][month,cs]
      def nearest(y):
       global checks
       if not len(y):return np.full(len(x),np.inf)
       val=cKDTree(y/tol).query(x/tol,p=np.inf)[0]
       direct=np.max(np.abs((x[:,None,:]-y[None,:,:])/tol),axis=-1).min(axis=1)
       np.testing.assert_allclose(val,direct,rtol=1e-10,atol=1e-10);checks+=len(x)
       return val
      scores.append(np.stack([nearest(y[W[cs,k],k]) for k in range(len(z))],axis=1))
      if ag:
       ay=A[e][month,cas];adj_scores.append(np.stack([nearest(ay[:,k]) for k in [j-1,j,j+1]],axis=1))
     for m in mults:
      b=dict(**base,scenario=e,method=method,scale=m)
      hit=np.array(scores)<=m*(1+1e-10); fixed=hit[:,:,j]; cap=hit.any(axis=2);down=hit[:,:,j+1:].any(axis=2);up=hit[:,:,:j].any(axis=2)
      mass=lambda v:float(np.mean(v@w))
      row=dict(**b,fixed_loss=mass(~fixed),cap100_loss=mass(~cap),deeper_only=mass(~fixed&down&~up),shallower_only=mass(~fixed&up&~down),both=mass(~fixed&up&down))
      only=~fixed&down&~up
      if only.any():
       delta=(z[j+1:]-z[j])[np.argmax(hit[:,:,j+1:],axis=2)]
       ww=np.broadcast_to(w,only.shape)[only]; vv=delta[only]; order=np.argsort(vv)
       row.update(deep_only_min_depth_shift_mean_m=float(np.average(vv,weights=ww)),deep_only_min_depth_shift_median_m=float(vv[order][np.searchsorted(np.cumsum(ww[order]),ww.sum()/2)]))
      else:row.update(deep_only_min_depth_shift_mean_m=np.nan,deep_only_min_depth_shift_median_m=np.nan)
      assert abs(row['fixed_loss']-row['cap100_loss']-row['deeper_only']-row['shallower_only']-row['both'])<1e-10
      if ag:
       ah=np.array(adj_scores)<=m*(1+1e-10);af=ah[:,:,1];al=~af&ah[:,:,2]&~ah[:,:,0];au=~af&ah[:,:,0]&~ah[:,:,2]
       row.update(adj_lower_only=mass(al),adj_upper_only=mass(au),adj_delta=mass(al)-mass(au))
      physical.append(row)
      loss=np.array([mass(~hit[:,:,:k+1].any(axis=2)) for k in range(len(z))]);assert (np.diff(loss)<=1e-12).all()
      for k,v in enumerate(loss):levelrows.append(dict(**b,cap_m=z[k],loss=v))
      for cohort,ddive in [('all',d),('2013_guard',d[(d.season==2013)&(d.stage.str.lower()=='guard')]),('2013_incubation',d[(d.season==2013)&(d.stage.str.lower()=='incubation')])]:
       for sp,gg in ddive.groupby('species'):
        caps=np.searchsorted(z,gg.cap100.to_numpy(),side='right')-1
        eligible=np.all(caps>=0)
        species.append(dict(**b,cohort=cohort,species=sp,deployments=len(gg),unsupported=int((caps<0).sum()),loss=float(loss[caps].mean()) if eligible else np.nan))
for fn,rows in [('physical.csv',physical),('species.csv',species),('support.csv',support),('cap_curve.csv',levelrows)]:pd.DataFrame(rows).to_csv(O/fn,index=False)
(O/'qa.json').write_text(json.dumps({'archive_sha256':hashes,'checks':checks,'models':list(k for k,(h,_) in models.items() if h),'rows':{'physical':len(physical),'species':len(species),'support':len(support),'cap_curve':len(levelrows)}},indent=2))
print(pd.DataFrame(support).query('radius==100').to_string(index=False));print(pd.DataFrame(physical).query("radius==100 and scenario=='ssp585' and method=='annual_sd' and scale==1").to_string(index=False));print(pd.DataFrame(species).query("radius==100 and scenario=='ssp585' and method=='annual_sd' and scale==1 and cohort=='all'").to_string(index=False));print('checks',checks)
