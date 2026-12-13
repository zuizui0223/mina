"""Recompute the frozen NPDC restricted panel from raw tracks and pinned climate ZIPs.
No animal identifiers or raw positions written; output model and ensemble aggregates only.
"""
from petrel_support import *
from scipy.spatial.distance import cdist
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
M=pd.read_csv(ROOT/'mina_v08_fig2/input_manifest.csv').set_index('model')
S=pd.read_csv(ROOT/'mina_v08_fig2/figure2_scales.csv').set_index('model')
assert len(M)==len(S)==27
g=np.load(ROOT/'mina_v08_fig2/geometry.npz');qs=np.split(g['q'],g['q_ptr'][1:-1]); assert len(qs)==1346
cw=np.zeros(len(common))
for a in qs:cw[a]+=1/len(a)/len(qs)
def op(path,h):
 assert sha(path.read_bytes())==h,(str(path),'archive mismatch');z=zipfile.ZipFile(path)
 if 'SHA256SUMS' in z.namelist():
  for ln in z.read('SHA256SUMS').decode().splitlines():
   v,f=ln.split(maxsplit=1);assert sha(z.read(f.removeprefix('./')))==v,(path,f)
 return z
def load_npz(z,name):
 with np.load(io.BytesIO(z.read(name)),allow_pickle=False) as f:return dict(f)
def weights(d,c,ring):
 used=np.zeros((3,len(c)));avail=np.zeros_like(used); lookup={i:j for j,i in enumerate(c)};months={1:0,2:1,12:2};nseasons=d.season.nunique()
 for year,ds in d.groupby('season'):
  n=ds.birdID.nunique()
  for bird,dd in ds.groupby('birdID'):
   w=1/nseasons/n/len(dd)
   for (month,cell),ct in dd.groupby(['month','cell']).size().items():used[months[month],lookup[cell]]+=w*ct
   for (month,r),ct in dd.groupby(['month','ring']).size().items():
    mask=ring[c]==r;assert mask.sum()>=3;avail[months[month],mask]+=w*ct/mask.sum()
 np.testing.assert_allclose([used.sum(),avail.sum()],[1,1],atol=1e-12)
 np.testing.assert_allclose(used.sum(axis=1),avail.sum(axis=1),atol=1e-12)
 for r in np.unique(ring[c]):np.testing.assert_allclose(used[:,ring[c]==r].sum(axis=1),avail[:,ring[c]==r].sum(axis=1),atol=1e-12)
 return np.stack([used,avail])
D,CELLS,RING,OLD,AUDIT=support(); WEIGHTS=weights(D,CELLS,RING); COORD=xyz(OLD['lat'][CELLS],OLD['lon'][CELLS]);CHECK=O/'model_checkpoints';CHECK.mkdir(exist_ok=True)
def score(model):
 m=M.loc[model];p=ROOT/('original_surface_geometry.zip' if model=='FGOALS-g3' else f'surface-{model}.zip')
 with op(p,m.surface_sha256) as z:a=load_npz(z,'offshore_fields.npz');rec=json.loads(z.read('receipt.json'))
 with op(ROOT/f'annual-{model}.zip',m.annual_sha256) as z:b=load_npz(z,'annual_variance.npz')
 for k in ('sample_id','lat','lon'):np.testing.assert_array_equal(a[k],OLD[k])
 np.testing.assert_array_equal(b['sample_id'],OLD['sample_id']);assert a['valid'][common].all() and b['valid'][common].all()
 tol=np.sqrt(np.einsum('mca,c->a',b['variance'][:,common,:],cw[common])/3)
 np.testing.assert_allclose(tol,S.loc[model,['sic','sst','sss']].to_numpy(float),atol=1e-12,rtol=0)
 ni=a['native_index'][CELLS];_,first,iv=np.unique(ni,return_index=True,return_inverse=True)
 arr=[a[k][:,CELLS,:] for k in ('past','ssp245_2081-2100','ssp585_2081-2100')];names=['moderate','high'];counts=defaultdict(lambda:np.zeros(2));checks=0
 for month in range(3):
  w=WEIGHTS[:,month,:];wn=np.stack([np.bincount(iv,weights=ww,minlength=len(first)) for ww in w]);q=np.flatnonzero(wn.sum(axis=0)>0)
  x=arr[0][month,first[q]];y=[ar[month,first] for ar in arr[1:]]; assert np.isfinite(x).all() and np.isfinite(y).all()
  h=[np.abs(x[:,None,:]-yy[None,:,:])<=tol[None,None,:]*(1+1e-10) for yy in y]; ind=[hh.any(axis=1) for hh in h];ts=[v[:,1]&v[:,2] for v in ind];paired=ts[0]&ts[1]
  mass=lambda v:wn[:,q]@v
  counts['paired']+=mass(paired)
  for j,hh in enumerate(h):
   name=names[j];joint=hh.all(axis=2).any(axis=1);all3=ind[j].all(axis=1);jts=(hh[:,:,1]&hh[:,:,2]).any(axis=1);dis=paired&~jts
   for k,v in [('joint_loss',~joint),('joint_only',all3&~joint),('scalar_union',~all3),('sic_loss',~ind[j][:,0]),('sst_loss',~ind[j][:,1]),('sss_loss',~ind[j][:,2]),('disjoint_mass',dis)]:counts[name+'_'+k]+=mass(v)
   distv=np.zeros(len(q))
   for i in np.flatnonzero(dis):
    aa=COORD[hh[i,iv,1]];bb=COORD[hh[i,iv,2]];assert len(aa) and len(bb)
    if len(aa)>len(bb):aa,bb=bb,aa
    chord=float(cKDTree(bb).query(aa,k=1)[0].min());v=2*R*np.arcsin(min(1,chord/2));distv[i]=v
    if checks<30:
     ref=2*R*np.arcsin(min(1,cdist(aa,bb).min()/2));assert abs(v-ref)<1e-9;checks+=1
   counts[name+'_distance_mass']+=mass(distv)
 rows=[]
 for i,cohort in enumerate(['used','available']):
  row=dict(model=model,institution=rec['institution'],cohort=cohort,sphere_checks=checks if i==0 else 0)
  for k,v in counts.items():row[k]=float(v[i])
  for name in names:
   assert abs(row[name+'_joint_loss']-row[name+'_joint_only']-row[name+'_scalar_union'])<1e-12
   for metric in ['disjoint','distance']:row[name+'_'+metric]=row[name+'_'+metric+'_mass']/row['paired'] if row['paired']>0 else None
  rows.append(row)
 (CHECK/(model+'.json')).write_text(json.dumps(rows,indent=2));print(model,'done',flush=True)
 return rows
def aggregate():
 rows=[r for model in M.index for r in json.loads((CHECK/(model+'.json')).read_text())];df=pd.DataFrame(rows);assert len(df)==54
 E=df.groupby('cohort').mean(numeric_only=True)
 for period in ['moderate','high']:
  for metric in ['disjoint','distance']:E[period+'_'+metric]=E[period+'_'+metric+'_mass']/E.paired
 expected={'used':[63.51,3.18,15.57,2.62,19.68], 'available':[60.46,3.99,19.27,3.18,25.08]}
 vals=[]
 for cohort in ['used','available']:
  a=E.loc[cohort];v=[100*a.paired,100*a.moderate_disjoint,100*a.high_disjoint,a.moderate_distance,a.high_distance];err=np.abs(np.array(v)-expected[cohort]);vals+=err.tolist();print(cohort,v,'error',err)
 D=df.query("cohort=='used'"); delta=D.high_distance-D.moderate_distance; print('defined',delta.notna().sum(),'positive',(delta>1e-10).sum(),'negative',(delta< -1e-10).sum())
 print(E[['paired','moderate_disjoint','high_disjoint','moderate_distance','high_distance']]);print('prior 3-axis',E[['high_joint_loss','high_joint_only','high_sic_loss','high_sst_loss','high_sss_loss']]*100)
 df.to_csv(O/'petrel_model.csv',index=False);E.to_csv(O/'petrel_ensemble.csv');qa=dict(support=AUDIT,archive_models=len(M),sphere_checks=int(df.sphere_checks.sum()),max_rounded_receipt_error=float(max(vals)),replayed_rounded_values=10,defined_distance_models=int(delta.notna().sum()),positive_distance_models=int((delta>1e-10).sum()),negative_distance_models=int((delta< -1e-10).sum()),status='REPLAY_PASS' if max(vals)<=.00501 and delta.notna().sum()==21 and (delta>1e-10).sum()==17 and (delta< -1e-10).sum()==0 else 'REPLAY_MISMATCH')
 (O/'petrel_qa.json').write_text(json.dumps(qa,indent=2));print(qa)
 return qa
if __name__=='__main__':
 names=list(M.index);todo=[m for m in names if not (CHECK/(m+'.json')).exists()]
 if len(sys.argv)>2:todo=[m for m in todo if m in sys.argv[2:]]
 if todo:
  with ProcessPoolExecutor(max_workers=4) as ex:list(ex.map(score,todo))
 if all((CHECK/(m+'.json')).exists() for m in names):aggregate()
