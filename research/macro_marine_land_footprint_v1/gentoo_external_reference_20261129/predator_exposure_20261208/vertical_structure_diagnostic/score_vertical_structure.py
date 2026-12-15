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
# Additional exact local extraction pins from the earlier Figure 5 scorer.
LOCAL={
 'FGOALS-g3':'aff70b0d9258c9d27548a7b375041e9849513163b02f4bb61e46fe661baabbcd',
 'MPI-ESM1-2-LR':'75d14e4b674e7a28413453f02aa6b5812948ef5f1709bae40549e28e09523ca4',
 'CIESM':'3e83df13a776f466b86b3de71aead1fc950992282c77c740d74c13115abe93a3'}
# Read exact archived results for endpoint comparisons, not for fitting.
with read('mina_v08_figure4_replay.zip','eb3707b22cec35ba003f31632203a4b01bd1a10dad3a99c5cce6ba67c18a231f') as z4:
 prior4=pd.read_csv(z4.open('figure4_tile.csv')).query('radius==100').set_index(['model','tile','scenario'])
with read('signy_direction13_20261213.zip','a9a8481763b09a69fc3c604b2a6e7160bd356630bfe3ec07e29dbddb2c823042') as z5:
 prior5=pd.read_csv(z5.open('signy_direction13/physical.csv')).query('radius==100').set_index(['model','site','scenario','method','scale'])
assert len(prior4)==988 and len(prior5)==208
# The original scorer uses a historical query roster at the reference level and
# a common adjacent-layer candidate roster. Do not conflate the two.
SCALES=[('annual_sd',.5),('annual_sd',1.),('annual_sd',2.),('absolute',1.)]
STATES=['future','historical','Tfuture_Shistorical','Thistorical_Sfuture','T_only','S_only','flat']
CATS={(-1,-1):'cold_fresh',(-1,0):'cold_only',(-1,1):'cold_salty', (0,-1):'fresh_only',(0,1):'salty_only',(1,-1):'warm_fresh',(1,0):'warm_only',(1,1):'warm_salty'}
C=O/'checkpoints';C.mkdir(exist_ok=True)
all_anchor_geometry={site:G.inv(np.full(len(old['lat']),lo),np.full(len(old['lat']),la),old['lon'],old['lat'])[2]/1000 for site,(la,lo) in anchors.items()}

def load_fields(name,h,model):
 with read(name,h) as zz:
  a=npz(zz,'vertical_fields.npz');rec=json.loads(zz.read('receipt.json'))
 assert rec['status']=='EXTRACTED' and rec['model']==model and rec['original_native_replay']
 idx=a['raw_index'];assert len(set(idx))==len(idx) and common[idx].all()
 for k in ['sample_id','lat','lon']:np.testing.assert_array_equal(a[k],old[k][idx])
 z=a['depth_m'];j=int(np.argmin(abs(z-30)));assert abs(z[j]-30)<=10 and 0<j<len(z)-1
 u=z[j]-z[j-1];d=z[j+1]-z[j];assert max(u,d)/min(u,d)<=1.25 and abs(u-d)<=2
 wet=np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in exps]);wet &= wet[:,0,None]
 ni=a['native_index'];_,first,iv=np.unique(ni,return_index=True,return_inverse=True)
 for e in exps:np.testing.assert_array_equal(a[e],a[e][:,first[iv]])
 A={e:a[e][:,first,:] for e in exps};W=wet[first]
 return a,idx,z,j,wet,iv,A,W

def domain(obj,alld):
 a,idx,z,j,wet,iv,A,W=obj
 q0=np.flatnonzero((alld[idx]>2)&(alld[idx]<=100))
 np.testing.assert_array_equal(np.sort(idx[q0]),np.flatnonzero((alld>2)&(alld<=100)&common))
 q=q0[wet[q0,j]];ca=q[wet[q,j-1]&wet[q,j+1]]
 assert len(q)>=5 and len(q)>=.8*len(q0) and len(ca)>=5 and len(ca)>=.8*len(q0)
 qs,cnt=np.unique(iv[q],return_counts=True);cs=np.unique(iv[ca]);w=cnt/len(q);assert abs(w.sum()-1)<1e-12
 return qs,cs,w,len(q),len(ca),q,ca

def diagnostic(obj,alld,model,where,tile,block,sc):
 global bool_checks
 a,idx,z,j,wet,iv,A,W=obj
 qs,cs,w,nq,nc,q,ca=domain(obj,alld)
 jj=[j-1,j+1];out=[];overlap=[]
 for e in exps[1:]:
  for method,scale in SCALES:
   tol=np.array(sc if method=='annual_sd' else [.25,.1])*scale
   r=dict(model=model,region=where,tile=tile,block=block,scenario=e,method=method,scale=scale,ref_depth=float(z[j]),offset_up=float(z[j]-z[j-1]),offset_down=float(z[j+1]-z[j]),q_raw=nq,adjacent_raw=nc,q_native=len(qs),adjacent_native=len(cs))
   for month in range(3):
    x=A['historical'][month,qs,j];H=A['historical'][month,cs];F=A[e][month,cs]
    c=F[:,j,:];gf=F[:,jj,:]-c[:,None,:];gh=H[:,jj,:]-H[:,j,None,:]
    np.testing.assert_allclose(c[:,None,:]+gf,F[:,jj,:],atol=1e-12,rtol=0)
    zero=np.zeros_like(gf);TH=np.stack([gf[:,:,0],gh[:,:,1]],axis=-1);HT=np.stack([gh[:,:,0],gf[:,:,1]],axis=-1)
    T=np.stack([gf[:,:,0],zero[:,:,1]],axis=-1);S=np.stack([zero[:,:,0],gf[:,:,1]],axis=-1)
    arrays=dict(future=F[:,jj,:],historical=c[:,None,:]+gh,Tfuture_Shistorical=c[:,None,:]+TH,Thistorical_Sfuture=c[:,None,:]+HT,T_only=c[:,None,:]+T,S_only=c[:,None,:]+S,flat=np.repeat(c[:,None,:],2,axis=1))
    dd=np.max(abs((x[:,None,:]-c[None,:,:])/tol),axis=-1);fixed=dd.min(axis=1)<=1+1e-10;fail=~fixed
    mass=lambda v:float(w@np.asarray(v,float))/3
    add=lambda k,v:r.__setitem__(k,r.get(k,0.)+v)
    add('fixed_failure',mass(fail))
    decisions={};nearest_lower=None
    for state in STATES:
     y=arrays[state];norm=np.max(abs((x[:,None,None,:]-y[None,:,:,:])/tol),axis=-1)
     hits=(norm.min(axis=1)<=1+1e-10);up,down=hits[:,0],hits[:,1]
     lower=fail&down&~up;upper=fail&up&~down;both=fail&up&down;neither=fail&~up&~down
     assert np.array_equal(lower.astype(int)+upper+both+neither,fail.astype(int))
     if month==0 and (where!='regional' or tile in f.groupby('block').tile.min().values):
      # Independent tree and exact raw-centre (duplicate-preserving) checks.
      xx=a['historical'][month,q,j];yy=y[np.searchsorted(cs,iv[ca])]
      brute=(np.max(abs((xx[:,None,None,:]-yy[None,:,:,:])/tol),axis=-1)<=1+1e-10).any(axis=1)
      np.testing.assert_array_equal(hits[np.searchsorted(qs,iv[q])],brute)
      for k in range(2):np.testing.assert_array_equal(hits[:,k],cKDTree(y[:,k,:]/tol).query(x/tol,p=np.inf)[0]<=1+1e-10)
      bool_checks+=2*len(q)+2*len(qs)
     decisions[state]=(lower,upper,both,neither)
     for k,v in [('lower',lower),('upper',upper),('both',both),('neither',neither)]:add(state+'_'+k,mass(v))
     if state=='future':nearest_lower=norm[:,:,1].argmin(axis=1)
    assert not any(decisions['flat'][k].any() for k in range(3))
    fl,fu,fb,fn=decisions['future'];hl,hu,hb,hn=decisions['historical']
    for k,v in [('future_lower_historical_lower',fl&hl),('future_lower_historical_both',fl&hb),('future_lower_historical_upper',fl&hu),('future_lower_historical_neither',fl&hn),('historical_lower_future_upper',hl&fu),('historical_lower_future_both',hl&fb),('historical_lower_future_neither',hl&fn)]:add(k,mass(v))
    k=nearest_lower;res=c[k]-x;sg=np.where(res>tol*(1+1e-10),1,np.where(res< -tol*(1+1e-10),-1,0));assert not ((sg==0).all(axis=1)&fl).any()
    for cat,key in CATS.items():add('residual_'+key,mass(fl&(sg==cat).all(axis=1)))
    for var,v in [('T',0),('S',1)]:
     add('lower_ref_residual_'+var+'_mass',mass(fl*res[:,v]));add('lower_future_offset_'+var+'_mass',mass(fl*gf[k,1,v]));add('lower_historical_offset_'+var+'_mass',mass(fl*gh[k,1,v]))
     add('lower_future_corrects_'+var+'_mass',mass(fl & (abs(res[:,v])>tol[v]*(1+1e-10)) & (abs(res[:,v]+gf[k,1,v])<=tol[v]*(1+1e-10))))
   for state in STATES:
    r[state+'_D']=r[state+'_lower']-r[state+'_upper'];r[state+'_recovery']=r[state+'_lower']+r[state+'_upper']+r[state+'_both']
    assert abs(r['fixed_failure']-r[state+'_recovery']-r[state+'_neither'])<1e-12
   # Both factorisations telescope exactly to the designated contrast.
   D=lambda k:r[k+'_D']
   r['T_offset_change']=.5*((D('Tfuture_Shistorical')-D('historical'))+(D('future')-D('Thistorical_Sfuture')))
   r['S_offset_change']=.5*((D('Thistorical_Sfuture')-D('historical'))+(D('future')-D('Tfuture_Shistorical')))
   r['T_vertical_offset']=.5*(D('T_only')+D('future')-D('S_only'))
   r['S_vertical_offset']=.5*(D('S_only')+D('future')-D('T_only'))
   assert abs(r['T_offset_change']+r['S_offset_change']-D('future')+D('historical'))<1e-12
   assert abs(r['T_vertical_offset']+r['S_vertical_offset']-D('future'))<1e-12
   assert abs(sum(r['residual_'+key] for key in CATS.values())-r['future_lower'])<1e-12
   assert abs(sum(r['future_lower_historical_'+key] for key in ['lower','both','upper','neither'])-r['future_lower'])<1e-12
   prior=None
   if where=='regional' and method=='annual_sd' and scale==1:prior=prior4.loc[(model,tile,e)]
   if where!='regional':prior=prior5.loc[(model,where,e,method,scale)]
   if prior is not None:
    for k,oldk in [('future_lower','adj_lower_only'),('future_upper','adj_upper_only'),('future_D','adj_delta')]:
     err=abs(r[k]-prior[oldk]);assert err<1e-10,(model,where,tile,e,k,err);overlap.append(err)
   out.append(r)
 return out,overlap

selected=sys.argv[2:] or list(models)
for model in selected:
 h,sc=models[model];rows=[];errors=[];bool_checks=0;checks_before=checks
 name=('vertical-regional-' if model in LOCAL else 'vertical-local-')+model+'.zip'
 regional=load_fields(name,h,model)
 for t in f.itertuples():
  vals,err=diagnostic(regional,geometry[t.tile],model,'regional',t.tile,t.block,sc);rows+=vals;errors+=err
 local=load_fields('vertical-local-'+model+'.zip',LOCAL[model],model) if model in LOCAL else regional
 for site,alld in all_anchor_geometry.items():
  vals,err=diagnostic(local,alld,model,site,-1,site,sc);rows+=vals;errors+=err
 D=pd.DataFrame(rows);assert len(D)==40*8 and not D.duplicated(['region','tile','scenario','method','scale']).any()
 D.to_csv(C/(model+'_tile.csv'),index=False)
 (C/(model+'_qa.json')).write_text(json.dumps(dict(model=model,archive_sha256=hashes,internal_member_checks=checks-checks_before,independent_boolean_checks=bool_checks,prior_endpoint_comparisons=len(errors),prior_max_error=max(errors)),indent=2))
 print(model,'complete',len(D),'prior checks',len(errors),'max',max(errors),flush=True)
