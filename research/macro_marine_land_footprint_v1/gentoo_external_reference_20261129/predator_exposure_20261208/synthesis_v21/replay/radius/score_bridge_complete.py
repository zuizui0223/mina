"""Frozen same-reference bridge extension; no new dynamics/animal inference.

All outcomes are unconditional weighted masses. Selected matching-cell
numerators require division by witness_mass only AFTER aggregation.
"""
from pathlib import Path
import argparse,base64,hashlib,io,json,platform,zipfile,zlib
import numpy as np
import pandas as pd
import scipy
from scipy.spatial import cKDTree
import pyproj
from pyproj import Geod
FROZEN_COMMIT="1ffc423eda14234a6aee3e2d25992bbcbdf5bd64"
DESIGN_SHA="ea4de03130b3d5b9f4683060984f754ffbb67437b8740ad7c95cac0522cbedfa"
PRIOR_TABLE_SHA="fc1c20b69a0d1317a473949439c3eed7a27a03a293fe373963f6b973ea962c57"
ORIGINAL_SCORER_SHA="736a74995a6045d7e01dc01dd4fce3f61138dc7d93090775ce280772b19b2fc8"
SCENARIOS=["historical","ssp245","ssp585"]
SCALES=[("annual_sd",.5),("annual_sd",1.),("annual_sd",2.),("absolute",1.)]
MATCH=1.+1e-10
ZERO=1e-8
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

IDS=['model','tile','block','radius','ref','depth_m','scenario','method','scale']
OLD_IDS=['model','tile','block','radius','ref','depth_m','scenario']
EVENT_COLUMNS=['model','tile','block','radius','ref','depth_m','scenario','method','scale','month_index','query_native_index','witness_native_index','query_raw_multiplicity','q_raw','query_weight','selected_depth_m','depth_offset_m','historical_T','historical_S','future_ref_T','future_ref_S','future_deep_T','future_deep_S','ref_residual_T','ref_residual_S','g_T','g_S','deep_residual_T','deep_residual_S','ref_chebyshev','deep_chebyshev','tolerance_T','tolerance_S','ref_T_class','ref_S_class','g_T_sign','g_S_sign']
CONTINUOUS={'witness_depth_mass':'selected_depth_m','witness_depth_offset_mass':'depth_offset_m','witness_ref_residual_T_mass':'ref_residual_T','witness_ref_residual_S_mass':'ref_residual_S','witness_g_T_mass':'g_T','witness_g_S_mass':'g_S','witness_deep_residual_T_mass':'deep_residual_T','witness_deep_residual_S_mass':'deep_residual_S','witness_ref_chebyshev_mass':'ref_chebyshev','witness_deep_chebyshev_mass':'deep_chebyshev'}
CAT_KEYS=[f'witness_{kind}_T{SIGN_NAMES[t]}_S{SIGN_NAMES[s]}_mass' for kind in ['ref','g'] for t in [-1,0,1] for s in [-1,0,1]]
FLAG_KEYS=['witness_too_warm_mass','witness_too_cold_mass','witness_too_fresh_mass','witness_too_salty_mass','witness_T_only_mass','witness_S_only_mass','witness_both_mismatch_mass']
WITNESS_KEYS=['witness_mass',*CONTINUOUS,*CAT_KEYS,*FLAG_KEYS]

def sha(b):return hashlib.sha256(b).hexdigest()
def maxerr(qa,k,v):qa[k]=max(qa.get(k,0.),float(np.max(abs(v))))
def sign(a):return np.where(a>ZERO,1,np.where(a< -ZERO,-1,0))
def npz(z,n):
    with np.load(io.BytesIO(z.read(n)),allow_pickle=False) as a:return dict(a)
def read_archive(path,digest,qa):
    assert sha(path.read_bytes())==digest,(path,'archive hash')
    qa['archive_sha256'][path.name]=digest
    z=zipfile.ZipFile(path);assert z.testzip() is None
    if 'SHA256SUMS' in z.namelist():
        for line in z.read('SHA256SUMS').decode().splitlines():
            h,f=line.split(maxsplit=1);assert sha(z.read(f.removeprefix('./')))==h,(path,f)
            qa['internal_member_checks']+=1
    return z

def load_model(path,digest,model,old,common,qa):
    with read_archive(path,digest,qa) as z:
        a=npz(z,'vertical_fields.npz');r=json.loads(z.read('receipt.json'))
    assert r['status']=='EXTRACTED' and r['model']==model and r['original_native_replay']
    idx=a['raw_index'];assert len(set(idx))==len(idx) and common[idx].all()
    for k in ['sample_id','lat','lon']:np.testing.assert_array_equal(a[k],old[k][idx])
    depth=a['depth_m'];j=int(np.argmin(abs(depth-30)))
    assert abs(depth[j]-30)<=10 and 0<j<len(depth)-1 and depth.max()<=100
    assert np.all(np.diff(depth)>0)
    wet=np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in SCENARIOS]);wet &= wet[:,0,None]
    natives,first,iv=np.unique(a['native_index'],return_index=True,return_inverse=True)
    for e in SCENARIOS:np.testing.assert_array_equal(a[e],a[e][:,first[iv]])
    return dict(a=a,idx=idx,depth=depth,j=j,wet=wet,W=wet[first],natives=natives,iv=iv,A={e:a[e][:,first] for e in SCENARIOS})

def independent_checks(obj,qs,cs,q,c,ref,e,month,tol,hit,scalar,qa):
    a,wet,iv=obj['a'],obj['wet'],obj['iv'];x=obj['A']['historical'][month,qs,ref]
    xx=a['historical'][month,q,ref]
    yy=a[e][month,c,ref]
    direct_scalar=(np.abs(xx[:,None,:]-yy[None,:,:])/tol<=MATCH).any(axis=1).all(axis=1)
    np.testing.assert_array_equal(scalar[np.searchsorted(qs,iv[q])],direct_scalar)
    qa['independent_raw_scalar_checks']+=len(q)
    for k in range(len(obj['depth'])):
        yr=a[e][month,c[wet[c,k]],k]
        direct=(np.max(np.abs(xx[:,None,:]-yr[None,:,:])/tol,axis=-1)<=MATCH).any(axis=1)
        np.testing.assert_array_equal(hit[np.searchsorted(qs,iv[q]),k],direct)
        yn=obj['A'][e][month,cs[obj['W'][cs,k]],k]
        tree=cKDTree(yn/tol).query(x/tol,p=np.inf)[0]<=MATCH if len(yn) else np.zeros(len(x),bool)
        np.testing.assert_array_equal(hit[:,k],tree)
        qa['independent_raw_joint_checks']+=len(q)
        qa['independent_tree_joint_checks']+=len(qs)

def witnesses(obj,meta,month,x,y,norm,hit,split,down,up,qs,cs,counts,nq,tol,ref,qa):
    chosen=split&down&~up; events=[]
    for qi in np.flatnonzero(chosen):
        deeper_hits=np.flatnonzero(hit[qi,ref+1:]);assert len(deeper_hits)>0
        kd=int(ref+1+deeper_hits[0]);ci=int(norm[qi,:,kd].argmin())
        best=norm[qi,ci,kd]
        assert best<=MATCH and obj['W'][cs[ci],kd]
        # Native candidates are ascending by original native index; argmin takes the first tie.
        tie=np.flatnonzero(norm[qi,:,kd]==best)
        assert ci==int(tie[0])
        assert obj['natives'][cs[ci]]==obj['natives'][cs[tie]].min()
        assert not hit[qi,ref] and not hit[qi,ref+1:kd].any() and not hit[qi,:ref].any()
        h=x[qi];fr=y[ci,ref];fd=y[ci,kd];rr=fr-h;g=fd-fr;rd=fd-h
        np.testing.assert_allclose(rr+g,rd,atol=1e-12,rtol=0)
        maxerr(qa,'witness_algebra_max_error',rr+g-rd)
        assert np.max(abs(rd)/tol)<=MATCH and np.max(abs(rr)/tol)>MATCH
        clas=np.where(rr>tol*MATCH,1,np.where(rr< -tol*MATCH,-1,0))
        gs=sign(g);assert (clas!=0).any()
        r=dict(meta,month_index=month,query_native_index=int(obj['natives'][qs[qi]]),witness_native_index=int(obj['natives'][cs[ci]]),query_raw_multiplicity=int(counts[qi]),q_raw=nq,query_weight=float(counts[qi]/nq/3.),selected_depth_m=float(obj['depth'][kd]),depth_offset_m=float(obj['depth'][kd]-obj['depth'][ref]),historical_T=float(h[0]),historical_S=float(h[1]),future_ref_T=float(fr[0]),future_ref_S=float(fr[1]),future_deep_T=float(fd[0]),future_deep_S=float(fd[1]),ref_residual_T=float(rr[0]),ref_residual_S=float(rr[1]),g_T=float(g[0]),g_S=float(g[1]),deep_residual_T=float(rd[0]),deep_residual_S=float(rd[1]),ref_chebyshev=float(np.max(abs(rr)/tol)),deep_chebyshev=float(best),tolerance_T=float(tol[0]),tolerance_S=float(tol[1]),ref_T_class=int(clas[0]),ref_S_class=int(clas[1]),g_T_sign=int(gs[0]),g_S_sign=int(gs[1]))
        events.append(r);qa['witness_identity_checks']+=1
    return events

def witness_masses(events):
    out={k:0. for k in WITNESS_KEYS}
    for ev in events:
        w=ev['query_weight'];out['witness_mass']+=w
        for k,field in CONTINUOUS.items():out[k]+=w*ev[field]
        t,s=ev['ref_T_class'],ev['ref_S_class'];gt,gs=ev['g_T_sign'],ev['g_S_sign']
        out[f'witness_ref_T{SIGN_NAMES[t]}_S{SIGN_NAMES[s]}_mass']+=w
        out[f'witness_g_T{SIGN_NAMES[gt]}_S{SIGN_NAMES[gs]}_mass']+=w
        for key,flag in [('witness_too_warm_mass',t==1),('witness_too_cold_mass',t==-1),('witness_too_fresh_mass',s==-1),('witness_too_salty_mass',s==1),('witness_T_only_mass',t!=0 and s==0),('witness_S_only_mass',t==0 and s!=0),('witness_both_mismatch_mass',t!=0 and s!=0)]:out[key]+=w*flag
    for kind in ['ref','g']:assert abs(sum(out[k] for k in CAT_KEYS if k.startswith('witness_'+kind+'_'))-out['witness_mass'])<1e-12
    assert out['witness_ref_Tzero_Szero_mass']==0.
    assert abs(out['witness_T_only_mass']+out['witness_S_only_mass']+out['witness_both_mismatch_mass']-out['witness_mass'])<1e-12
    for v in ['T','S']:assert abs(out[f'witness_ref_residual_{v}_mass']+out[f'witness_g_{v}_mass']-out[f'witness_deep_residual_{v}_mass'])<1e-12
    return out

def score_model(model,obj,frame,geometry,common,prior,oldmetrics,qa):
    rows=[];all_events=[];support=[]
    representative=set(frame.groupby('block').tile.min())
    a,idx,j,wet,iv,depth,A,W=[obj[k] for k in ['a','idx','j','wet','iv','depth','A','W']]
    for tile in frame.itertuples():
        alld=geometry[tile.tile];dd=alld[idx]
        q0=np.flatnonzero((dd>2)&(dd<=100));q=q0[wet[q0,j]]
        np.testing.assert_array_equal(np.sort(idx[q0]),np.flatnonzero((alld>2)&(alld<=100)&common))
        assert len(q)>=5 and len(q)>=.8*len(q0)
        qs,counts=np.unique(iv[q],return_counts=True);w=counts/len(q);assert abs(w.sum()-1)<1e-12
        previous_candidates=None
        for radius in [100,1000]:
            c0=np.flatnonzero((dd>2)&(dd<=radius));c=c0[wet[c0,j]];cs=np.unique(iv[c])
            np.testing.assert_array_equal(np.sort(idx[c0]),np.flatnonzero((alld>2)&(alld<=radius)&common))
            assert len(c)>=(5 if radius==100 else 20) and len(c)>=.8*len(c0)
            if previous_candidates is not None:assert np.isin(previous_candidates,c).all()
            previous_candidates=c
            support.append(dict(model=model,tile=tile.tile,block=tile.block,radius=radius,q_raw=len(q),q_native=len(qs),q_frame=len(q0),candidate_raw=len(c),candidate_native=len(cs),candidate_frame=len(c0),reference_wet_depth_m=float(depth[j]),shallow_depth_m=float(depth[0]),near30_depth_m=float(depth[j]),n_levels=len(depth),deepest_m=float(depth[-1])))
            for ref in [0,j]:
                for method,scale in SCALES:
                    tol=np.array(MODELS[model][1] if method=='annual_sd' else [.25,.1])*scale
                    results={};events={}
                    for e in SCENARIOS[1:]:
                        hits=[];scalars=[];selected=[]
                        meta=dict(model=model,tile=tile.tile,block=tile.block,radius=radius,ref='shallow' if ref==0 else 'near30',depth_m=float(depth[ref]),scenario=e,method=method,scale=scale)
                        for month in range(3):
                            x=A['historical'][month,qs,ref];y=A[e][month,cs]
                            dif=np.abs(x[:,None,None,:]-y[None,:,:,:])/tol
                            norm=np.max(dif,axis=-1);norm=np.where(W[cs][None,:,:],norm,np.inf)
                            hit=norm.min(axis=1)<=MATCH
                            scalar=(dif[:,:,ref,:]<=MATCH).any(axis=1).all(axis=1)
                            fixed=hit[:,ref];down=hit[:,ref+1:].any(axis=1);up=hit[:,:ref].any(axis=1)
                            assert (~fixed|scalar).all()
                            if tile.tile in representative and month==0:independent_checks(obj,qs,cs,q,c,ref,e,month,tol,hit,scalar,qa)
                            selected+=witnesses(obj,meta,month,x,y,norm,hit,scalar&~fixed,down,up,qs,cs,counts,len(q),tol,ref,qa)
                            hits.append(hit);scalars.append(scalar)
                        hit=np.stack(hits);scalar=np.stack(scalars);fixed=hit[:,:,ref];cap=hit.any(axis=2);down=hit[:,:,ref+1:].any(axis=2);up=hit[:,:,:ref].any(axis=2)
                        results[e]=(scalar,fixed,cap,down,up);events[e]=selected
                    paired=results['ssp245'][0]&results['ssp585'][0]
                    mass=lambda v:float(np.mean(v@w))
                    paired_values=[]
                    for e,(scalar,fixed,cap,down,up) in results.items():
                        r=dict(model=model,tile=tile.tile,block=tile.block,radius=radius,ref='shallow' if ref==0 else 'near30',depth_m=float(depth[ref]),scenario=e,method=method,scale=scale,paired=mass(paired),fixed_loss=mass(~fixed),cap100_loss=mass(~cap),fixed_match=mass(fixed))
                        for label,v in [('absent',~scalar),('split',scalar&~fixed)]:
                            r[label]=mass(v);r[label+'_unrecovered']=mass(v&~cap);r[label+'_deep_only']=mass(v&down&~up);r[label+'_up_only']=mass(v&up&~down);r[label+'_both']=mass(v&up&down);r[label+'_recovered']=mass(v&cap)
                            assert abs(r[label]-sum(r[label+'_'+k] for k in ['unrecovered','deep_only','up_only','both']))<1e-12
                        r['paired_split']=mass(paired&~fixed);r['paired_split_deep_only']=mass(paired&~fixed&down&~up);r['paired_split_recovered']=mass(paired&~fixed&cap)
                        assert abs(r['fixed_loss']-r['absent']-r['split'])<1e-12
                        assert abs(r['cap100_loss']-r['absent_unrecovered']-r['split_unrecovered'])<1e-12
                        assert abs(r['fixed_loss']+r['fixed_match']-1.)<1e-12
                        r.update(witness_masses(events[e]));assert abs(r['witness_mass']-r['split_deep_only'])<1e-12
                        paired_values.append(r['paired'])
                        if method=='annual_sd' and scale==1.:
                            prev=prior.loc[(model,tile.tile,radius,r['ref'],e)]
                            assert r['block']==prev['block'] and abs(r['depth_m']-prev['depth_m'])<1e-12
                            for k in oldmetrics:
                                error=abs(r[k]-prev[k]);assert error<1e-10,(model,tile.tile,radius,r['ref'],e,k,error)
                                qa['prior_endpoint_comparisons']+=1;maxerr(qa,'prior_max_error',error)
                        rows.append(r);all_events+=events[e]
                    assert paired_values[0]==paired_values[1]
    df=pd.DataFrame(rows)
    assert len(df)==1216 and not df.duplicated(['model','tile','radius','ref','scenario','method','scale']).any()
    a=df.query('method=="annual_sd"')
    for k in ['absent','fixed_loss','cap100_loss','paired']:
        pp=a.pivot(index=['tile','radius','ref','scenario'],columns='scale',values=k)[[.5,1.,2.]]
        change=np.diff(pp.to_numpy(),axis=1)
        assert (change>=-1e-12).all() if k=='paired' else (change<=1e-12).all(),(model,k,'tolerance nesting')
        qa['monotonicity_checks']+=change.size
    ev=pd.DataFrame(all_events,columns=EVENT_COLUMNS)
    sup=pd.DataFrame(support);assert len(sup)==76
    assert sup.groupby('tile')[['q_raw','q_native','q_frame']].nunique().eq(1).all().all()
    assert len(ev)==qa['witness_identity_checks']
    if len(ev):
        assert not ev.duplicated(['model','tile','radius','ref','scenario','method','scale','month_index','query_native_index']).any()
        eg=ev.groupby(['model','tile','radius','ref','scenario','method','scale']).query_weight.sum()
    else:eg=pd.Series(dtype=float)
    for r in df.itertuples():
        key=(model,r.tile,r.radius,r.ref,r.scenario,r.method,r.scale)
        err=abs(float(eg.get(key,0.))-r.split_deep_only);assert err<1e-12
        maxerr(qa,'event_weight_sum_max_error',err)
    qa['event_weight_sum_checks']=len(df)
    return df,ev,sup

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--inputs',type=Path,required=True);parser.add_argument('--output',type=Path,default=Path(__file__).parent);parser.add_argument('--models',nargs='*',default=list(MODELS));parser.add_argument('--prior',type=Path,default=Path(__file__).resolve().parents[2]/'deliverables/mina_v016_core_author_review/replay/bridge/bridge_tile.csv');args=parser.parse_args()
    assert sha((Path(__file__).parent/'DESIGN.md').read_bytes())==DESIGN_SHA
    assert sha(args.prior.read_bytes())==PRIOR_TABLE_SHA
    prior_df=pd.read_csv(args.prior);assert len(prior_df)==3952
    oldmetrics=[c for c in prior_df if c not in OLD_IDS];assert len(oldmetrics)==19
    prior=prior_df.set_index(['model','tile','radius','ref','scenario'])
    shared=dict(archive_sha256={},internal_member_checks=0)
    common=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(MASK)),np.uint8))[:34135].astype(bool)
    assert common.sum()==33711 and sha(common.tobytes())=='9f6c0b291ad4bfa823e172a940c9b3cf8b431ecc8a3b8c322935cd31d7087d13'
    with read_archive(args.inputs/'original_surface_geometry.zip','8d92c9a1a63f979853906767124fc18663396afbc9de963fc0805f7cae7d20fc',shared) as z:old=npz(z,'offshore_fields.npz')
    with read_archive(args.inputs/'regional_frame.zip','13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060',shared) as z:frame=pd.read_csv(z.open('opportunity_tiles.csv')).query('band_km==5 and tile in @TILES').sort_values('tile')
    assert len(frame)==38 and frame.block.nunique()==4
    geod=Geod(ellps='WGS84');geometry={t.tile:geod.inv(np.full(len(old['lat']),t.lon),np.full(len(old['lat']),t.lat),old['lon'],old['lat'])[2]/1000 for t in frame.itertuples()}
    output=args.output/'checkpoints';output.mkdir(parents=True,exist_ok=True)
    for model in args.models:
        qa=dict(model=model,frozen_design_commit=FROZEN_COMMIT,frozen_design_sha256=DESIGN_SHA,scorer_sha256=sha(Path(__file__).read_bytes()),original_scorer_sha256=ORIGINAL_SCORER_SHA,prior_table_sha256=PRIOR_TABLE_SHA,archive_sha256=shared['archive_sha256'].copy(),internal_member_checks=shared['internal_member_checks'],old_endpoint_columns=oldmetrics,witness_mass_columns=WITNESS_KEYS,versions=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__,pyproj=pyproj.__version__),prior_endpoint_comparisons=0,prior_max_error=0.,independent_raw_scalar_checks=0,independent_raw_joint_checks=0,independent_tree_joint_checks=0,witness_identity_checks=0,witness_algebra_max_error=0.,event_weight_sum_max_error=0.,monotonicity_checks=0)
        name=('vertical-regional-' if model in LOCAL else 'vertical-local-')+model+'.zip'
        obj=load_model(args.inputs/name,MODELS[model][0],model,old,common,qa)
        df,ev,sup=score_model(model,obj,frame,geometry,common,prior,oldmetrics,qa)
        assert qa['prior_endpoint_comparisons']==304*19
        df.to_csv(output/f'{model}_tile.csv',index=False)
        ev.to_csv(output/f'{model}_witness.csv.gz',index=False,compression={'method':'gzip','mtime':0})
        sup.to_csv(output/f'{model}_support.csv',index=False)
        qa['output_rows']=dict(tile=len(df),witness=len(ev),support=len(sup))
        qa['output_sha256']={p.name:sha(p.read_bytes()) for p in output.glob(model+'_*') if not p.name.endswith('_qa.json')}
        (output/f'{model}_qa.json').write_text(json.dumps(qa,indent=2)+'\n')
        print(json.dumps({k:qa[k] for k in ['model','output_rows','prior_endpoint_comparisons','prior_max_error','independent_raw_scalar_checks','independent_raw_joint_checks','independent_tree_joint_checks','witness_algebra_max_error']}),flush=True)
if __name__=='__main__':main()
