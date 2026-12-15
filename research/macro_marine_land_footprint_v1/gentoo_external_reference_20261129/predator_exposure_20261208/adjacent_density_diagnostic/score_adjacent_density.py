"""Frozen adjacent-hydrography diagnostic; no MLD or native-EOS attribution.

Use PYTHONPATH with GSW 3.6.23. Inputs are the hash-pinned archived fields,
v0.15 checkpoint tables, and the frozen design alongside this script.
"""
from pathlib import Path
import argparse, base64, hashlib, io, json, platform, zipfile, zlib
import numpy as np
import pandas as pd
import scipy
from scipy.spatial import cKDTree
import pyproj
from pyproj import Geod
import gsw

FROZEN_COMMIT='4c92ab1036c89f465c2d5666ef0544461222157b'
DESIGN_SHA='0de361eb21bdcf29260a98ec8b38abd02e2883488c62e12179a88cea7a135e36'
PRIOR_SCORER_SHA='9708312140801d427dfbe1c50ba7bfc53f3b48225c32f9c7d2f2231c5a3b1f26'
INVENTORY_SHA='7cde44d958bf402e0abd06b23e6a7b817d717330e145a83020536fbd0084a3d1'
ZERO=1e-8
UPS=35.16504/35.
SCENARIOS=['historical','ssp245','ssp585']
SCALES=[('annual_sd',.5),('annual_sd',1.),('annual_sd',2.),('absolute',1.)]
THERMO=['CT','pt0']
SAMPLING=['raw','native']
MASK='eJztVkEOgjAQXOKBZ/QpPA0SHwY3jz4BjQePkngoxlosHGR32yAVbEzsHEhnutNZApR2XUREREQolG75ErSJv4P2tzxWzvNab88FlfMEMY7lcN1yT8WFA1tEAytoNtMFKmEJdMGC0DZFRhMuSC1hmjXmxm5O0RogjyrF5BqqhQhfyHF4RDL+KvALpBaFlYvcEfhpmW0nI3MAlLcA5CMcFMipVBmJZRgFBJUasMu6AiDhmrYy+1hhSRG/DNepqg7dxByUH/qsG6zfOe6+0dwgGWf+G5vOKc0IY5uwnJik7IwJOT0Qgn/X+ASl3DUadSdcxvEHcnqNcN4XoZ9Rh2ep'
MODELS={
'FGOALS-g3':('b0b76c5265fa252f29118492221bdc4a2d09b7b8feba1bae91d6306fb33bf7d0',(.36041677583491027,.12553532295842099)),
'MPI-ESM1-2-LR':('7edbfd0423318ffd8d542e9649dd29b8d06f0626d79644cf7d72184a7d716648',(.92882043200134778,.3439062437804839)),
'CIESM':('38b6a10c3b44eccd48cd3fbf98f25b4cc976b0cdc4178edf66004236982f5da1',(.70182397265694574,.2275406163185256)),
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
}
LOCAL={'FGOALS-g3':'aff70b0d9258c9d27548a7b375041e9849513163b02f4bb61e46fe661baabbcd','MPI-ESM1-2-LR':'75d14e4b674e7a28413453f02aa6b5812948ef5f1709bae40549e28e09523ca4','CIESM':'3e83df13a776f466b86b3de71aead1fc950992282c77c740d74c13115abe93a3'}
ANCHORS={'BISC':(-64.8114,-63.7775),'GOPT':(-60.7309,-45.5863)}
TILES=[146398,147097,147099,147788,147789,147799,147800,148488,148500,149898,150601,151299,151999,154101,154801,154802,154803,155501,155502,156202,156203,156895,156896,156902,156903,157601,158301,158302,159697,159702,160398,160402,160403,161103,161104,161804,161805,167409]
SIGN_NAMES={-1:'neg',0:'zero',1:'pos'}


def sha(b): return hashlib.sha256(b).hexdigest()
def sign(a): return np.where(a>ZERO,1,np.where(a< -ZERO,-1,0))
def maximum(qa,k,v): qa[k]=max(qa.get(k,0.),float(np.max(np.abs(v))))
def npz(z,n):
    with np.load(io.BytesIO(z.read(n)),allow_pickle=False) as a: return dict(a)

def read_archive(path,digest,qa):
    assert sha(path.read_bytes())==digest,(path,'archive hash')
    qa['archive_sha256'][path.name]=digest
    z=zipfile.ZipFile(path); assert z.testzip() is None
    if 'SHA256SUMS' in z.namelist():
        for line in z.read('SHA256SUMS').decode().splitlines():
            h,f=line.split(maxsplit=1)
            assert sha(z.read(f.removeprefix('./')))==h,(path,f)
            qa['internal_member_checks']+=1
    return z

def load_fields(path,digest,model,old,common,qa):
    with read_archive(path,digest,qa) as z:
        a=npz(z,'vertical_fields.npz'); receipt=json.loads(z.read('receipt.json'))
    assert receipt['status']=='EXTRACTED' and receipt['model']==model and receipt['original_native_replay']
    idx=a['raw_index']; assert len(set(idx))==len(idx) and common[idx].all()
    for k in ['sample_id','lat','lon']: np.testing.assert_array_equal(a[k],old[k][idx])
    depths=a['depth_m']; j=int(np.argmin(abs(depths-30)))
    assert abs(depths[j]-30)<=10 and 0<j<len(depths)-1
    up=depths[j]-depths[j-1]; down=depths[j+1]-depths[j]
    assert max(up,down)/min(up,down)<=1.25 and abs(up-down)<=2
    wet=np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in SCENARIOS]); wet &= wet[:,0,None]
    natives,first,iv=np.unique(a['native_index'],return_index=True,return_inverse=True)
    for e in SCENARIOS: np.testing.assert_array_equal(a[e],a[e][:,first[iv]])
    return dict(a=a,idx=idx,depths=depths,j=j,up=up,down=down,wet=wet,iv=iv,natives=natives,A={e:a[e][:,first] for e in SCENARIOS})

def domain(obj,alld,common):
    a,idx,j,wet,iv=(obj[k] for k in ['a','idx','j','wet','iv'])
    q0=np.flatnonzero((alld[idx]>2)&(alld[idx]<=100))
    np.testing.assert_array_equal(np.sort(idx[q0]),np.flatnonzero((alld>2)&(alld<=100)&common))
    q=q0[wet[q0,j]]; ca=q[wet[q,j-1]&wet[q,j+1]]
    assert len(q)>=5 and len(q)>=.8*len(q0) and len(ca)>=5 and len(ca)>=.8*len(q0)
    qs,qcnt=np.unique(iv[q],return_counts=True); cs,ccnt=np.unique(iv[ca],return_counts=True)
    qw={'raw':qcnt/len(q),'native':np.ones(len(qs))/len(qs)}
    cw={'raw':ccnt/len(ca),'native':np.ones(len(cs))/len(cs)}
    for w in [*qw.values(),*cw.values()]: assert abs(w.sum()-1)<1e-12
    return qs,cs,qw,cw,q,ca

def official_example():
    sa=np.array([34.7118,34.8915,35.0256,34.8472,34.7366,34.7324])
    ct=np.array([28.8099,28.4392,22.7862,10.2262,6.8272,4.3236])
    expected=np.array([21.797900819337656,22.052215404397316,23.892985307893923,26.667608665972011,27.107380455119710,27.409748977090885])
    actual=gsw.sigma0(sa,ct)
    np.testing.assert_allclose(actual,expected,atol=1e-10,rtol=0)
    return dict(source='https://www.teos-10.org/pubs/gsw/html/gsw_sigma0.html',max_error=float(abs(actual-expected).max()),n=6)

def physical(ref,down,dz,thermo,meta,native_ids,qa,funnel_rows):
    tr,sr=ref[:,0],ref[:,1]; td,sd=down[:,0],down[:,1]
    real=[]; exact=[]
    for pair,s,t in [('rr',sr,tr),('rd',sr,td),('dr',sd,tr),('dd',sd,td)]:
        sal=UPS*s
        ct=t if thermo=='CT' else gsw.CT_from_pt(sal,t)
        rho=gsw.sigma0(sal,ct)
        temp0=gsw.t_from_CT(sal,ct,0.)
        ex=gsw.rho_t_exact(sal,temp0,0.)-1000.
        flag=gsw.infunnel(sal,ct,0.).astype(bool)
        assert np.isfinite(rho).all() and np.isfinite(ex).all()
        maximum(qa,'max_sigma0_exact_error',rho-ex)
        qa['density_input_evaluations']+=len(sal)
        qa['outside_funnel_evaluations']+=int((~flag).sum())
        qa['funnel_by_convention_pair'].setdefault(thermo+'_'+pair,{'n':0,'outside':0})
        qa['funnel_by_convention_pair'][thermo+'_'+pair]['n']+=len(sal)
        qa['funnel_by_convention_pair'][thermo+'_'+pair]['outside']+=int((~flag).sum())
        for ni,saa,cta,ff,err in zip(native_ids,sal,ct,flag,rho-ex):
            funnel_rows.append(dict(meta,thermo=thermo,pair=pair,native_index=int(ni),salinity_proxy=float(saa),CT=float(cta),in_funnel=bool(ff),sigma0_exact_error=float(err)))
        real.append(rho);exact.append(ex)
    rr,rd,dr,dd=real; er,et,es,ed=exact
    delta=dd-rr; thermal=.5*((rd-rr)+(dd-dr)); haline=.5*((dr-rr)+(dd-rd))
    edelta=ed-er; ethermal=.5*((et-er)+(ed-es)); ehaline=.5*((es-er)+(ed-et))
    np.testing.assert_allclose(thermal+haline,delta,atol=1e-12,rtol=0)
    np.testing.assert_allclose(ethermal+ehaline,edelta,atol=1e-12,rtol=0)
    maximum(qa,'max_density_contrast_exact_error',delta-edelta)
    maximum(qa,'max_thermal_exact_error',thermal-ethermal)
    maximum(qa,'max_haline_exact_error',haline-ehaline)
    for name,approx,ex in [('density',delta,edelta),('thermal',thermal,ethermal),('haline',haline,ehaline)]:
        qa[name+'_exact_sign_changes']+=int((sign(approx)!=sign(ex)).sum())
    qa['exact_haline_dominance_changes']+=int(((haline>thermal)!=(ehaline>ethermal)).sum())
    qa['density_contrast_evaluations']+=len(delta)
    dt=td-tr;ds=sd-sr;st,ss=sign(dt),sign(ds)
    out={'T_offset':dt,'S_offset':ds,'T_per_m':dt/dz,'S_per_m':ds/dz,'T_per10m':10*dt/dz,'S_per10m':10*ds/dz,'density_delta':delta,'density_per_m':delta/dz,'density_per10m':10*delta/dz,'thermal_delta':thermal,'haline_delta':haline,'thermal_per_m':thermal/dz,'haline_per_m':haline/dz,'thermal_per10m':10*thermal/dz,'haline_per10m':10*haline/dz,'density_positive':sign(delta)==1,'density_tied':sign(delta)==0,'density_negative':sign(delta)==-1,'haline_dominant':haline>thermal}
    for t in [-1,0,1]:
        for s in [-1,0,1]:out[f'sign_T{SIGN_NAMES[t]}_S{SIGN_NAMES[s]}']=(st==t)&(ss==s)
    assert np.equal(sum(out[k].astype(int) for k in out if k.startswith('sign_')),1).all()
    assert np.equal(out['density_positive'].astype(int)+out['density_tied']+out['density_negative'],1).all()
    return out

def score_one(model,obj,alld,region,tile,block,common,prior,qa,background_rows,selected_rows,support_rows,funnel_rows,independent):
    qs,cs,qw,cw,q,ca=domain(obj,alld,common)
    j=obj['j']; A=obj['A'];a=obj['a'];iv=obj['iv'];dz=obj['down']
    base=dict(model=model,region=region,tile=tile,block=block,q_raw=len(q),candidate_raw=len(ca),q_native=len(qs),candidate_native=len(cs),ref_depth=float(obj['depths'][j]),offset_up=float(obj['up']),offset_down=float(dz))
    support_rows.append(base.copy())
    back={};selected={}
    for e in SCENARIOS:
        for sampling in SAMPLING:
            for thermo in THERMO:back[e,sampling,thermo]=dict(base,scenario=e,sampling=sampling,thermo=thermo)
    for e in SCENARIOS[1:]:
        for method,scale in SCALES:
            for sampling in SAMPLING:
                for thermo in THERMO:selected[e,method,scale,sampling,thermo]=dict(base,scenario=e,method=method,scale=scale,sampling=sampling,thermo=thermo)
    def add(row,key,val):row[key]=row.get(key,0.)+float(val)/3.
    for month in range(3):
        metrics={}
        for e in SCENARIOS:
            for thermo in THERMO:
                meta=dict(model=model,region=region,tile=tile,scenario=e,month_index=month)
                mm=physical(A[e][month,cs,j],A[e][month,cs,j+1],dz,thermo,meta,obj['natives'][cs],qa,funnel_rows)
                metrics[e,thermo]=mm
                for sampling in SAMPLING:
                    row=back[e,sampling,thermo]
                    for name,v in mm.items():add(row,name,cw[sampling]@v)
        x=A['historical'][month,qs,j]
        for e in SCENARIOS[1:]:
            c=A[e][month,cs,j]; y=A[e][month,cs][:,[j-1,j+1],:]
            for method,scale in SCALES:
                tol=np.array(MODELS[model][1] if method=='annual_sd' else [.25,.1])*scale
                fixed=np.max(abs((x[:,None,:]-c[None,:,:])/tol),axis=-1).min(axis=1)<=1+1e-10
                norm=np.max(abs((x[:,None,None,:]-y[None,:,:,:])/tol),axis=-1)
                hits=norm.min(axis=1)<=1+1e-10;up,down=hits[:,0],hits[:,1]
                fail=~fixed;lower=fail&down&~up;upper=fail&up&~down;both=fail&up&down;neither=fail&~up&~down
                assert np.array_equal(lower.astype(int)+upper+both+neither,fail.astype(int))
                nearest=norm[:,:,1].argmin(axis=1)
                if independent and month==0:
                    xx=a['historical'][month,q,j]; yy=y[np.searchsorted(cs,iv[ca])]
                    brute=(np.max(abs((xx[:,None,None,:]-yy[None,:,:,:])/tol),axis=-1)<=1+1e-10).any(axis=1)
                    np.testing.assert_array_equal(hits[np.searchsorted(qs,iv[q])],brute)
                    for level in range(2):np.testing.assert_array_equal(hits[:,level],cKDTree(y[:,level,:]/tol).query(x/tol,p=np.inf)[0]<=1+1e-10)
                    rawfixed=(np.max(abs((xx[:,None,:]-c[np.searchsorted(cs,iv[ca])][None,:,:])/tol),axis=-1)<=1+1e-10).any(axis=1)
                    np.testing.assert_array_equal(fixed[np.searchsorted(qs,iv[q])],rawfixed)
                    qa['independent_boolean_checks']+=3*len(q)+2*len(qs)
                for sampling in SAMPLING:
                    w=qw[sampling]
                    for thermo in THERMO:
                        row=selected[e,method,scale,sampling,thermo]
                        for name,v in [('fixed_failure',fail),('lower_mass',lower),('upper_mass',upper),('both_mass',both),('neither_mass',neither),('directional',lower.astype(int)-upper.astype(int))]:add(row,name,w@v)
                        for name,v in metrics[e,thermo].items():add(row,name+'_mass',w@(lower*v[nearest]))
    for row in back.values():
        assert abs(sum(v for k,v in row.items() if k.startswith('sign_'))-1.)<1e-12
        assert abs(row['density_positive']+row['density_tied']+row['density_negative']-1.)<1e-12
        assert abs(row['thermal_delta']+row['haline_delta']-row['density_delta'])<1e-12
        background_rows.append(row)
    for key,row in selected.items():
        assert abs(sum(v for k,v in row.items() if k.startswith('sign_'))-row['lower_mass'])<1e-12
        assert abs(row['density_positive_mass']+row['density_tied_mass']+row['density_negative_mass']-row['lower_mass'])<1e-12
        assert abs(row['thermal_delta_mass']+row['haline_delta_mass']-row['density_delta_mass'])<1e-12
        assert abs(row['lower_mass']+row['upper_mass']+row['both_mass']+row['neither_mass']-row['fixed_failure'])<1e-12
        if row['sampling']=='raw' and row['thermo']=='CT':
            old=prior.loc[(region,tile,row['scenario'],row['method'],row['scale'])]
            for new,prev in [('fixed_failure','fixed_failure'),('lower_mass','future_lower'),('upper_mass','future_upper'),('both_mass','future_both'),('neither_mass','future_neither'),('directional','future_D')]:
                error=abs(row[new]-float(old[prev]));assert error<1e-10,(model,region,tile,key,new,error)
                qa['prior_endpoint_comparisons']+=1;maximum(qa,'prior_max_error',error)
            for new,prev in [('q_raw','q_raw'),('candidate_raw','adjacent_raw'),('q_native','q_native'),('candidate_native','adjacent_native')]:assert row[new]==old[prev]
        selected_rows.append(row)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--inputs',type=Path,required=True);ap.add_argument('--prior',type=Path,required=True);ap.add_argument('--output',type=Path,default=Path(__file__).parent);ap.add_argument('--models',nargs='*',default=list(MODELS));args=ap.parse_args()
    assert gsw.__version__=='3.6.23';assert sha((Path(__file__).parent/'DESIGN.md').read_bytes())==DESIGN_SHA
    assert sha((args.prior/'score_vertical_structure.py').read_bytes())==PRIOR_SCORER_SHA
    priorhash={}
    for line in (args.prior/'SHA256SUMS').read_text().splitlines():
        h,f=line.split(maxsplit=1);assert sha((args.prior/f).read_bytes())==h,('prior',f);priorhash[f]=h
    example=official_example();common=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(MASK)),np.uint8))[:34135].astype(bool)
    assert common.sum()==33711 and sha(common.tobytes())=='9f6c0b291ad4bfa823e172a940c9b3cf8b431ecc8a3b8c322935cd31d7087d13'
    shared=dict(archive_sha256={},internal_member_checks=0)
    with read_archive(args.inputs/'original_surface_geometry.zip','8d92c9a1a63f979853906767124fc18663396afbc9de963fc0805f7cae7d20fc',shared) as z:old=npz(z,'offshore_fields.npz')
    with read_archive(args.inputs/'regional_frame.zip','13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060',shared) as z:f=pd.read_csv(z.open('opportunity_tiles.csv')).query('band_km==5 and tile in @TILES').sort_values('tile')
    with read_archive(args.inputs/'vertical_inventory_original.zip',INVENTORY_SHA,shared) as z:inventory=json.loads(z.read('inventory.json'))
    stores=[r for r in inventory['stores'] if r['source_id'] in MODELS]
    assert len(stores)==78 and set((r['variable_id'],r['units']) for r in stores)=={('thetao','degC'),('so','0.001')}
    assert all(r['status']=='verified_metadata' for r in stores)
    assert len(f)==38 and f.block.nunique()==4
    geod=Geod(ellps='WGS84')
    distance=lambda la,lo:geod.inv(np.full(len(old['lat']),lo),np.full(len(old['lat']),la),old['lon'],old['lat'])[2]/1000
    geo={t.tile:distance(t.lat,t.lon) for t in f.itertuples()};geo.update({k:distance(*v) for k,v in ANCHORS.items()})
    representative=set(f.groupby('block').tile.min())
    out=args.output/'checkpoints';out.mkdir(parents=True,exist_ok=True)
    for model in args.models:
        qa=dict(model=model,archive_sha256=shared['archive_sha256'].copy(),internal_member_checks=shared['internal_member_checks'],frozen_design_commit=FROZEN_COMMIT,frozen_design_sha256=DESIGN_SHA,scorer_sha256=sha(Path(__file__).read_bytes()),prior_checkpoint_sha256=priorhash['checkpoints/'+model+'_tile.csv'],official_gsw_example=example,versions=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__,pyproj=pyproj.__version__,gsw=gsw.__version__),prior_endpoint_comparisons=0,prior_max_error=0.,independent_boolean_checks=0,density_input_evaluations=0,outside_funnel_evaluations=0,density_contrast_evaluations=0,density_exact_sign_changes=0,thermal_exact_sign_changes=0,haline_exact_sign_changes=0,exact_haline_dominance_changes=0,funnel_by_convention_pair={})
        back=[];selected=[];support=[];funnel=[]
        prior=pd.read_csv(args.prior/'checkpoints'/f'{model}_tile.csv').set_index(['region','tile','scenario','method','scale'])
        name=('vertical-regional-' if model in LOCAL else 'vertical-local-')+model+'.zip'
        obj=load_fields(args.inputs/name,MODELS[model][0],model,old,common,qa)
        for t in f.itertuples():score_one(model,obj,geo[t.tile],'regional',t.tile,t.block,common,prior,qa,back,selected,support,funnel,t.tile in representative)
        local=load_fields(args.inputs/f'vertical-local-{model}.zip',LOCAL[model],model,old,common,qa) if model in LOCAL else obj
        for site in ANCHORS:score_one(model,local,geo[site],site,-1,site,common,prior,qa,back,selected,support,funnel,True)
        assert len(back)==480 and len(selected)==1280 and len(support)==40
        assert qa['prior_endpoint_comparisons']==1920
        frames={'background':pd.DataFrame(back),'selected':pd.DataFrame(selected),'support':pd.DataFrame(support),'density_inputs':pd.DataFrame(funnel)}
        for typ,d in frames.items():
            if typ=='density_inputs':d.to_csv(out/f'{model}_{typ}.csv.gz',index=False,compression={'method':'gzip','mtime':0})
            else:d.to_csv(out/f'{model}_{typ}.csv',index=False)
        qa['output_rows']={typ:len(d) for typ,d in frames.items()}
        qa['outputs_sha256']={p.name:sha(p.read_bytes()) for p in out.glob(model+'_*') if not p.name.endswith('_qa.json')}
        (out/f'{model}_qa.json').write_text(json.dumps(qa,indent=2)+'\n')
        print(json.dumps({k:qa[k] for k in ['model','output_rows','prior_endpoint_comparisons','prior_max_error','max_density_contrast_exact_error','density_exact_sign_changes','outside_funnel_evaluations']}),flush=True)

if __name__=='__main__':main()
