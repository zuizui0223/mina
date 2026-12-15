"""Primary Figure 3 penguin reconstruction. No raw positions or individual IDs written."""
import sys,json,zipfile,io,hashlib,base64,zlib
from pathlib import Path
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np,pandas as pd
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist
from pyproj import Geod
from recover_tracks import g, BAS, fetch, digest
P=Path(__file__).resolve().parent
FIG2=P.parents[1]/'thermohaline_geometry'/'figure2_replay' # corrected below to common study root
FIG2=P.parents[1]/'thermohaline_geometry'/'figure2_replay'
# P.parents[0] is thermohaline_tracks; P.parents[1] is predator_exposure.
group=sys.argv[1]; assert group in ('bas','raatd')
root=Path(sys.argv[2]); source=Path(sys.argv[3]); out=Path(sys.argv[4]);out.mkdir(parents=True,exist_ok=True);source.mkdir(parents=True,exist_ok=True)
G=Geod(ellps='WGS84'); R=6371.0088
MASK='eJztVkEOgjAQXOKBZ/QpPA0SHwY3jz4BjQePkngoxlosHGR32yAVbEzsHEhnutNZApR2XUREREQolG75ErSJv4P2tzxWzvNab88FlfMEMY7lcN1yT8WFA1tEAytoNtMFKmEJdMGC0DZFRhMuSC1hmjXmxm5O0RogjyrF5BqqhQhfyHF4RDL+KvALpBaFlYvcEfhpmW0nI3MAlLcA5CMcFMipVBmJZRgFBJUasMu6AiDhmrYy+1hhSRG/DNepqg7dxByUH/qsG6zfOe6+0dwgGWf+G5vOKc0IY5uwnJik7IwJOT0Qgn/X+ASl3DUadSdcxvEHcnqNcN4XoZ9Rh2ep'
sha=lambda b:hashlib.sha256(b).hexdigest()
common=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(MASK)),np.uint8))[:34135].astype(bool)
assert common.sum()==33711 and sha(common.tobytes())=='9f6c0b291ad4bfa823e172a940c9b3cf8b431ecc8a3b8c322935cd31d7087d13'
def write(name,x):(out/name).write_text(json.dumps(x,indent=2)+'\n')
def member_map(path):
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None
  names=[n for n in z.namelist() if not n.endswith('/')];assert len(names)==len(set(names))
  return {n:sha(z.read(n)) for n in sorted(names)}
source_audit={'group':group,'raw_exports':False,'source_reader_sha256':digest(P.parents[2]/'ecological_connection/gps_sic_truncation.py')}
if group=='raatd':
 # recover_tracks.py already downloaded and checked both member pins.
 records,ra=g.read_raatd(source);source_audit.update(status='EXACT_ORIGINAL_MEMBER_BYTES',reader_audit=ra)
 assert len(records)==119
else:
 # Strictly separate released-version sensitivity from exact archive identity.
 # Two independent downloads of each same DOI, compare every uncompressed file.
 source_audit['status']='RELEASED_VERSION_MEMBER_STABILITY_ONLY';source_audit['files']=[]
 original=dict(g.EXPECTED)
 for sp,entry in BAS.items():
  u='https://ramadda.data.bas.ac.uk/repository/entry/show?entryid='+entry+'&output=zip.tree';a=source/(sp+'.zip');b=source/(sp+'_repeat.zip')
  fetch(u,a,180);fetch(u,b,180);am=member_map(a);bm=member_map(b);h=digest(a);h2=digest(b)
  rec=dict(species=sp,doi='10.5285/'+entry,original_archive_sha256=original[sp][1],current_archive_sha256=h,repeat_archive_sha256=h2,member_count=len(am),member_manifest_sha256=sha(json.dumps(am,sort_keys=True).encode()),stable_members=am==bm,old_archive_match=h==original[sp][1])
  source_audit['files'].append(rec);write('source_audit.json',source_audit)
  assert am==bm,'publisher member drift between repeat downloads'
  g.EXPECTED[sp]=(original[sp][0],h)
 # The original reader's archive identity guard is explicitly set to the NEW audited wrapper.
 # All parsing, date, stage, return, hourly, and outlier gates remain identical.
 records,ra=g.read_bas(source);source_audit.update(reader_audit=ra,eligible_histories=len(records))
 assert len(records)==77,('expected 77 source histories',len(records))
write('source_audit.json',source_audit)
def xyz(lat,lon):
 a,b=np.deg2rad(np.asarray(lat,float)),np.deg2rad(np.asarray(lon,float));return np.stack([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)],axis=-1)
def distance(anchor,lat,lon):
 return G.inv(np.full(len(lat),anchor[1]),np.full(len(lat),anchor[0]),np.asarray(lon,float),np.asarray(lat,float))[2]/1000
M=pd.read_csv(FIG2/'input_manifest.csv').set_index('model');assert len(M)==27
def op(name,h):
 p=root/name;assert digest(p)==h,(name,'zip pin');z=zipfile.ZipFile(p)
 if 'SHA256SUMS' in z.namelist():
  for line in z.read('SHA256SUMS').decode().splitlines():
   h,f=line.split(maxsplit=1);assert sha(z.read(f.removeprefix('./')))==h,(name,f)
 return z
def npz(z,name):
 with np.load(io.BytesIO(z.read(name)),allow_pickle=False) as a:return dict(a)
with op('original_surface_geometry.zip',M.loc['FGOALS-g3','surface_sha256']) as z:old=npz(z,'offshore_fields.npz')
coords=xyz(old['lat'],old['lon']);ids=np.flatnonzero(common);tree=cKDTree(coords[ids])
geometry={}
def get_geom(anchor):
 if anchor not in geometry:
  rr=distance(anchor,old['lat'],old['lon']);ring=np.minimum(np.floor(rr/100).astype(int),9)
  cells=np.flatnonzero(common&(rr>2)&(rr<=1000));geometry[anchor]=(rr,ring,cells)
 return geometry[anchor]
expected_counts={'Signy ADPE creche':7,'Signy ADPE guard':12,'Signy ADPE incubation':5,'Signy CHPE creche':3,'Signy CHPE guard':17,'Signy CHPE incubation':23,'Signy GEPE guard':3,'Signy GEPE incubation':4,'Hukuro ADPE unknown':12,'Pointe Geologie ADPE unknown':104}
retained=[];counts=Counter();source_counts=Counter();points=Counter()
for src,sp,site,stage,yr,dep,anchor,kind,d in records:
 label='Signy '+sp+' '+stage if group=='bas' else ('Hukuro ADPE unknown' if site.startswith('Hukuro') else 'Pointe Geologie ADPE unknown')
 assert label in expected_counts
 source_counts[label]+=1
 # Original local domain uses the fixed island coordinate for BAS and reported deployment anchors for RAATD.
 if group=='bas':anchor=(-60.725,-45.58833)
 anchor=tuple(float(v) for v in anchor);rr,rings,c=get_geom(anchor)
 d=d.copy();d['r0']=distance(anchor,d.lat,d.lon);d=d[(d.r0>2)&(d.r0<=1000)].copy()
 if not len(d):continue
 d['ring']=np.minimum(np.floor(d.r0/100).astype(int),9);d['calmonth']=d.t.dt.month
 dd,j=tree.query(xyz(d.lat,d.lon),k=4);js=ids[j];delta=G.inv(np.repeat(d.lon.to_numpy(),4),np.repeat(d.lat.to_numpy(),4),old['lon'][js].ravel(),old['lat'][js].ravel())[2].reshape(-1,4)/1000
 ix=np.argmin(delta,axis=1);d['cell']=js[np.arange(len(d)),ix];d['match_distance']=delta[np.arange(len(d)),ix]
 nring=np.bincount(rings[c],minlength=10);ok=(d.match_distance<=25)&(rr[d.cell]>2)&(rr[d.cell]<=1000)&(rings[d.cell]==d.ring)&(nring[d.ring]>=3)
 if ok.sum()<5 or ok.mean()<.8:continue
 d=d[ok].copy();retained.append((label,yr,anchor,d));counts[label]+=1;points[label]+=len(d)
want={k:v for k,v in expected_counts.items() if k.startswith('Signy')==(group=='bas')}
support=dict(source_eligible=len(records),source_panel_counts=dict(source_counts),retained_histories=len(retained),panel_counts=dict(counts),matched_points=dict(points),total_matched_points=sum(points.values()),unique_anchors=len({r[2] for r in retained}),expected_counts=want)
write('support.json',support);print(json.dumps(support,indent=2),flush=True)
assert dict(counts)==want,'cohort support does not replay original panel counts; stop climate scoring'
labels=sorted(want);PANEL={k:i for i,k in enumerate(labels)};W={}
# Equal deployment within breeding season, equal seasons; build separate domain-weight masses.
yr_counts=Counter((label,yr) for label,yr,_,_ in retained)
ns={l:len({r[1] for r in retained if r[0]==l}) for l in labels}
mi={1:0,2:1,12:2}
for label,yr,anchor,d in retained:
 rr,rings,c=get_geom(anchor);w=W.setdefault(anchor,np.zeros((len(labels)*2,3,len(c))))
 scale=1/ns[label]/yr_counts[label,yr]/len(d);i=PANEL[label]*2;look={k:j for j,k in enumerate(c)}
 for (mo,cell),n in d.groupby(['calmonth','cell']).size().items():w[i,mi[mo],look[cell]]+=n*scale
 for (mo,r),n in d.groupby(['calmonth','ring']).size().items():
  mask=rings[c]==r;assert mask.sum()>=3;w[i+1,mi[mo],mask]+=n*scale/mask.sum()
np.testing.assert_allclose(sum(w.sum(axis=(1,2)) for w in W.values()),1,atol=1e-12)
for w in W.values():np.testing.assert_allclose(w[::2].sum(axis=2),w[1::2].sum(axis=2),atol=1e-12)
gg=np.load(FIG2/'geometry.npz');qq=np.split(gg['q'],gg['q_ptr'][1:-1]);assert len(qq)==1346;cw=np.zeros(len(common))
for q in qq:cw[q]+=1/len(q)/len(qq)
def score(model):
 m=M.loc[model];name='original_surface_geometry.zip' if model=='FGOALS-g3' else f'surface-{model}.zip'
 with op(name,m.surface_sha256) as z:a=npz(z,'offshore_fields.npz');rec=json.loads(z.read('receipt.json'))
 with op(f'annual-{model}.zip',m.annual_sha256) as z:b=npz(z,'annual_variance.npz')
 for k in ('sample_id','lat','lon'):np.testing.assert_array_equal(a[k],old[k])
 np.testing.assert_array_equal(b['sample_id'],old['sample_id']);assert a['valid'][common].all() and b['valid'][common].all()
 tol=np.sqrt(np.einsum('mca,c->a',b['variance'][:,common,:],cw[common])/3);assert (tol>0).all()
 totals=defaultdict(lambda:np.zeros(2*len(labels)));checks=0
 for anchor,ww in W.items():
  _,_,c=get_geom(anchor);co=coords[c];ni=a['native_index'][c];_,first,iv=np.unique(ni,return_index=True,return_inverse=True)
  arr=[a[k][:,c,:] for k in ('past','ssp245_2081-2100','ssp585_2081-2100')]
  for month in range(3):
   wn=np.stack([np.bincount(iv,weights=v,minlength=len(first)) for v in ww[:,month,:]])
   q=np.flatnonzero(wn.sum(axis=0)>0)
   if not len(q):continue
   x=arr[0][month,first[q]];y=[ar[month,first] for ar in arr[1:]];assert np.isfinite(x).all() and np.isfinite(y).all()
   h=[np.abs(x[:,None,:]-yy[None,:,:])<=tol[None,None,:]*(1+1e-10) for yy in y];ind=[hh.any(axis=1) for hh in h];ts=[v[:,1]&v[:,2] for v in ind];paired=ts[0]&ts[1];mass=lambda v:wn[:,q]@v
   totals['paired']+=mass(paired)
   for j,hh in enumerate(h):
    k=['moderate','high'][j];joint=hh.all(axis=2).any(axis=1);all3=ind[j].all(axis=1);dis=paired&~(hh[:,:,1]&hh[:,:,2]).any(axis=1)
    for met,v in [('joint_loss',~joint),('joint_only',all3&~joint),('scalar_union',~all3),('disjoint_mass',dis)]:totals[k+'_'+met]+=mass(v)
    dv=np.zeros(len(q))
    for i in np.flatnonzero(dis):
     aa=co[hh[i,iv,1]];bb=co[hh[i,iv,2]];assert len(aa) and len(bb)
     if len(aa)>len(bb):aa,bb=bb,aa
     v=2*R*np.arcsin(min(1,float(cKDTree(bb).query(aa,k=1)[0].min())/2));dv[i]=v
     if checks<30:
      ref=2*R*np.arcsin(min(1,cdist(aa,bb).min()/2));assert abs(v-ref)<1e-9;checks+=1
    totals[k+'_distance_mass']+=mass(dv)
 rows=[]
 for label,i in PANEL.items():
  for offset,cohort in enumerate(['used','available']):
   r=dict(model=model,institution=rec['institution'],panel=label,cohort=cohort,sphere_checks=checks if i==offset==0 else 0)
   r.update({k:float(v[2*i+offset]) for k,v in totals.items()})
   for k in ['moderate','high']:
    assert abs(r[k+'_joint_loss']-r[k+'_joint_only']-r[k+'_scalar_union'])<1e-12
    for met in ['disjoint','distance']:r[k+'_'+met]=r[k+'_'+met+'_mass']/r['paired'] if r['paired']>0 else None
   rows.append(r)
 print(model,'complete',flush=True);return rows
with ThreadPoolExecutor(max_workers=3) as ex:D=pd.DataFrame([r for rows in ex.map(score,M.index) for r in rows])
assert len(D)==27*len(labels)*2;D.to_csv(out/'model.csv',index=False)
E=D.groupby(['panel','cohort']).mean(numeric_only=True)
for p in ['moderate','high']:
 for met in ['disjoint','distance']:E[p+'_'+met]=E[p+'_'+met+'_mass']/E.paired
E.to_csv(out/'ensemble.csv')
# Compare archived rounded endpoints, not optimize the replay to match them.
ref=P.parent/'figure3_render'/'figure3_source_table.md';reference={}
for line in ref.read_text().splitlines()[2:]:
 if not line.strip():continue
 label,*pairs=[x.strip() for x in line.strip().strip('|').split('|')];v=[float(z) for pair in pairs for z in pair.split('/')];reference[label]=v
errors=[];directions=[]
for l in labels:
 v=reference[l]
 for i,cohort in enumerate(['used','available']):
  a=E.loc[(l,cohort)];got=[100*a.paired,100*a.moderate_disjoint,100*a.high_disjoint,a.moderate_distance,a.high_distance]
  exp=[v[i],v[2+2*i],v[3+2*i],v[6+2*i],v[7+2*i]]
  errors+=list(np.abs(np.array(got)-exp));print(l,cohort,got,exp)
 a=D[(D.panel==l)&(D.cohort=='used')];delta=a.high_distance-a.moderate_distance
 directions.append(dict(panel=l,defined=int(delta.notna().sum()),positive=int((delta>1e-10).sum()),negative=int((delta< -1e-10).sum()),expected_defined=int(v[-1]),expected_positive=int(v[-2])))
passed=max(errors)<=.00501 and all(r['defined']==r['expected_defined'] and r['positive']==r['expected_positive'] and r['negative']==0 for r in directions)
qa=dict(status='NUMERIC_REPLAY_PASS' if passed else 'NUMERIC_REPLAY_MISMATCH',source_status=source_audit['status'],rounded_values=len(errors),max_rounded_receipt_error=float(max(errors)),directions=directions,sphere_checks=int(D.sphere_checks.sum()),support=support,source_audit=source_audit)
write('qa.json',qa);print(json.dumps(qa,indent=2))
if not passed:sys.exit(1)
