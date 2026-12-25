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
# Frozen same-reference diagnostic in DESIGN.md.
prior4=pd.read_csv(P/'mina_v08_fig4/figure4_tile.csv')
prior4=prior4[prior4.radius.isin([100,1000])].set_index(['model','tile','radius','scenario'])
C=O/'checkpoints';C.mkdir(exist_ok=True)
selected=sys.argv[2:] or list(models)
for model in selected:
 h,sc=models[model]; rows=[]; bool_checks=0; checks_prior=[]; shallow_prior=[]
 name=('vertical-regional-' if model in ['FGOALS-g3','CIESM','MPI-ESM1-2-LR'] else 'vertical-local-')+model+'.zip'
 with read(name,h) as zz:
  a=npz(zz,'vertical_fields.npz'); rec=json.loads(zz.read('receipt.json'))
  prior=pd.read_csv(zz.open('depth_reference_tile.csv')) if 'depth_reference_tile.csv' in zz.namelist() else None
 assert rec['status']=='EXTRACTED' and rec['model']==model and rec['original_native_replay']
 idx=a['raw_index']; assert len(set(idx))==len(idx) and common[idx].all()
 for k in ['sample_id','lat','lon']:np.testing.assert_array_equal(a[k],old[k][idx])
 z=a['depth_m']; j=int(np.argmin(abs(z-30))); assert abs(z[j]-30)<=10 and 0<j<len(z)-1 and z.max()<=100
 wet=np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in exps]);wet &= wet[:,0,None]
 ni=a['native_index'];_,first,iv=np.unique(ni,return_index=True,return_inverse=True)
 for e in exps:np.testing.assert_array_equal(a[e],a[e][:,first[iv]])
 A={e:a[e][:,first,:] for e in exps};W=wet[first];tol=np.array(sc)
 for t in f.itertuples():
  alld=geometry[t.tile];dd=alld[idx];q0=np.flatnonzero((dd>2)&(dd<=100));q=q0[wet[q0,j]]
  np.testing.assert_array_equal(np.sort(idx[q0]),np.flatnonzero((alld>2)&(alld<=100)&common));qs,counts=np.unique(iv[q],return_counts=True);w=counts/len(q)
  assert len(q)>=5 and len(q)>=.8*len(q0)
  for radius in [100,1000]:
   c0=np.flatnonzero((dd>2)&(dd<=radius));np.testing.assert_array_equal(np.sort(idx[c0]),np.flatnonzero((alld>2)&(alld<=radius)&common))
   c=c0[wet[c0,j]];cs=np.unique(iv[c]);assert len(c)>=(5 if radius==100 else 20) and len(c)>=.8*len(c0)
   for ref in [0,j]:
    results={}
    for e in exps[1:]:
     matches=[];scalar=[]
     for month in range(3):
      x=A['historical'][month,qs,ref]; y=A[e][month,cs]
      dif=np.abs(x[:,None,:]-y[None,:,ref,:])/tol; scalar.append((dif<=1+1e-10).any(axis=1).all(axis=1))
      hit=[]
      for k in range(len(z)):
       yk=y[W[cs,k],k]; h0=(cKDTree(yk/tol).query(x/tol,p=np.inf)[0]<=1+1e-10) if len(yk) else np.zeros(len(x),bool)
       if t.tile in f.groupby('block').tile.min().values and month==0:
        # Independent check on original raw cells, retaining duplicate native values.
        xx=a['historical'][month,q,ref];yy=a[e][month,c[wet[c,k]],k]
        direct=(np.max(np.abs(xx[:,None,:]-yy[None,:,:])/tol,axis=-1)<=1+1e-10).any(axis=1)
        np.testing.assert_array_equal(h0[np.searchsorted(qs,iv[q])],direct);bool_checks+=len(xx)
       hit.append(h0)
      matches.append(np.stack(hit,axis=1))
     hit=np.stack(matches);scalar=np.stack(scalar);fixed=hit[:,:,ref];cap=hit.any(axis=2);down=hit[:,:,ref+1:].any(axis=2);up=hit[:,:,:ref].any(axis=2)
     assert (~fixed|scalar).all();results[e]=(scalar,fixed,cap,down,up)
    paired=results['ssp245'][0]&results['ssp585'][0];mass=lambda v:float(np.mean(v@w))
    for e,(scalar,fixed,cap,down,up) in results.items():
     r=dict(model=model,tile=t.tile,block=t.block,radius=radius,ref='shallow' if ref==0 else 'near30',depth_m=float(z[ref]),scenario=e,paired=mass(paired),fixed_loss=mass(~fixed),cap100_loss=mass(~cap),fixed_match=mass(fixed))
     for label,v in [('absent',~scalar),('split',scalar&~fixed)]:
      r[label]=mass(v);r[label+'_unrecovered']=mass(v&~cap);r[label+'_deep_only']=mass(v&down&~up);r[label+'_up_only']=mass(v&up&~down);r[label+'_both']=mass(v&up&down);r[label+'_recovered']=mass(v&cap)
      assert abs(r[label]-sum(r[label+'_'+x] for x in ['unrecovered','deep_only','up_only','both']))<1e-12
     r['paired_split']=mass(paired&~fixed);r['paired_split_deep_only']=mass(paired&~fixed&down&~up);r['paired_split_recovered']=mass(paired&~fixed&cap)
     assert abs(r['fixed_loss']-r['absent']-r['split'])<1e-12 and abs(r['cap100_loss']-r['absent_unrecovered']-r['split_unrecovered'])<1e-12
     if ref==j:
      oldr=prior4.loc[(model,t.tile,radius,e)]
      for key in ['fixed_loss','cap100_loss']:
       err=abs(r[key]-oldr[key]);assert err<1e-10;checks_prior.append(err)
     if ref==0 and radius==1000 and prior is not None:
      pp=prior.query('tile==@t.tile and primary and scenario==@e and method=="annual_sd" and scale==1');assert len(pp)==1
      for k,oldk in [('fixed_loss','shallow_same'),('cap100_loss','shallow_cap100')]:
       if oldk in pp.columns:
        err=abs(r[k]-float(pp.iloc[0][oldk]));assert err<1e-10,(model,t.tile,k,err);shallow_prior.append(err)
     rows.append(r)
 D=pd.DataFrame(rows);assert len(D)==38*2*2*2 and not D.duplicated(['model','tile','radius','ref','scenario']).any()
 D.to_csv(C/(model+'_tile.csv'),index=False)
 (C/(model+'_qa.json')).write_text(json.dumps(dict(model=model,archive_sha256=hashes,internal_member_checks=checks,independent_boolean_checks=bool_checks,fig4_overlap_count=len(checks_prior),fig4_max_error=max(checks_prior),shallow_archive_overlap_count=len(shallow_prior),shallow_archive_max_error=max(shallow_prior,default=None)),indent=2))
 print(model,'complete',flush=True)
