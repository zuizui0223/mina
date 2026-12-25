"""Explore distance and diving limits. See DESIGN.md."""
import numpy as np,pandas as pd,sys,json,io,zipfile,hashlib,base64,zlib,ctypes as C,ctypes.util
from pathlib import Path
from scipy.spatial import cKDTree
R=Path(__file__).resolve().parent
I=R/'input'
cfg=json.loads((I/'constants.json').read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def check(a,b):np.testing.assert_allclose(a,b,atol=1e-10,rtol=0)
def tab(f):return pd.read_csv(I/f,float_precision='round_trip')
def dists(lat,lon,x,y):
    out=np.full(len(x),np.inf);sel=np.flatnonzero(abs(x-lat)<1.5)
    try:
        from pyproj import Geod
        out[sel]=Geod(ellps='WGS84').inv(np.full(len(sel),lon),np.full(len(sel),lat),y[sel],x[sel])[2]/1000
    except ImportError:
        lib=C.CDLL(C.util.find_library('proj'))
        geod=(C.c_double*256)();buf=C.c_double();f=C.c_double
        lib.geod_init.restype=lib.geod_inverse.restype=None
        lib.geod_init(geod,f(6378137),f(1/298.257223563))
        for i in sel:
            lib.geod_inverse(geod,f(lat),f(lon),f(x[i]),f(y[i]),C.byref(buf),None,None)
            out[i]=buf.value/1000
    return out

def read_np(b,digest,member,model=None):
    if digest:assert sha(b)==digest
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        assert z.testzip() is None
        if 'SHA256SUMS' in z.namelist():
            for line in z.read('SHA256SUMS').decode().splitlines():
                h,f=line.split(maxsplit=1);assert sha(z.read(f.removeprefix('./')))==h
        if model:
            rec=json.loads(z.read('receipt.json'));assert rec['status']=='EXTRACTED' and rec['model']==model and rec['original_native_replay']
        with np.load(io.BytesIO(z.read(member)),allow_pickle=False) as a:return dict(a)

def get_archive(z,m,full=None):
    local='vertical-local-'+m+'.zip'
    reg='vertical-regional-'+m+'.zip' if m in cfg['LOCAL'] else local
    data=read_np(z.read(reg),cfg['MODELS'][m][0],'vertical_fields.npz',m)
    if full:
        expanded=full/m/'vertical_pilot'
        rec=json.loads((expanded/'receipt.json').read_text())
        assert rec['status']=='EXTRACTED' and rec['original_native_replay'] and rec['model']==m and rec['selected_centers']==33711
        with np.load(expanded/'vertical_fields.npz',allow_pickle=False) as f:allpts=dict(f)
        assert (np.diff(allpts['raw_index'])>0).all()
        assert set(allpts['raw_index'])==set(np.flatnonzero(mask))
        j=np.searchsorted(allpts['raw_index'],data['raw_index'])
        for k in ['sample_id','lat','lon','native_index','raw_index']:np.testing.assert_array_equal(allpts[k][j],data[k])
        for k in experiments:np.testing.assert_array_equal(allpts[k][:,j],data[k])
        np.testing.assert_array_equal(allpts['depth_m'],data['depth_m'])
        data=allpts
    yield data,False
    yield read_np(z.read(local),cfg['LOCAL'][m],'vertical_fields.npz',m) if m in cfg['LOCAL'] else data,True

def evaluate(a,sitekey,model,tol,anch):
    idx=a['raw_index'];depth=a['depth_m'];j=np.argmin(abs(depth-30))
    assert depth.max()<=100 and np.all(np.diff(depth)>0) and abs(depth[j]-30)<=10
    assert len(set(idx))==len(idx) and mask[idx].all()
    for k in ['sample_id','lat','lon']:np.testing.assert_array_equal(a[k],geo[k][idx])
    wet=np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in experiments]);wet&=wet[:,0,None]
    nat,first,iv=np.unique(a['native_index'],return_index=True,return_inverse=True)
    for e in experiments:np.testing.assert_array_equal(a[e],a[e][:,first[iv]])
    for key in sitekey:
        D=ds[key];d=D[idx]; group='anchor' if anch else ('original38' if int(key) in cfg['TILES'] else 'additional')
        q0=np.flatnonzero((d>2)&(d<=100));q=q0[wet[q0,j]]
        qs,cnt=np.unique(iv[q],return_counts=True)
        n0=int(((D>2)&(D<=100)&mask).sum())
        ok=len(q0)==n0 and len(q)>=5 and len(q)>=n0*.8
        for rad in ([100] if anch else [100,50,25,*radii.values()]):
            c0=np.flatnonzero((d>2)&(d<=rad));c=c0[wet[c0,j]]
            cs=np.unique(iv[c]);nc=int(((D>2)&(D<=rad)&mask).sum())
            status=('archive_gap' if len(q0)!=n0 or len(c0)!=nc else 'reference_support' if not ok else
                    'target_support' if len(c)<max(.8*nc,5) else 'supported')
            base=dict(site=key,group=group,model=model,radius=rad)
            support.append(dict(**base,reference_m=depth[j],query_frame=n0,query_archived=len(q0),query_wet=len(q),query_native=len(qs),target_frame=nc,target_wet=len(c),target_native=len(cs),status=status))
            if status!='supported' or rad==25:continue
            w=cnt/len(q)
            X=a['historical'][:,first[qs],j,:]; W=wet[first[cs]]
            for e in experiments[1:]:
                Y=a[e][:,first[cs]]
                diff=np.max(np.abs(X[:,:,None,None,:]-Y[:,None,:,:,:])/tol,axis=-1)
                hit=((diff<=1+1e-10)&W[None,None,:,:]).any(axis=2)
                if rad==50 and int(key) in paired:
                    from controls import control
                    checks.extend(control(base,e,X,a[e],wet,first,iv,q,qs,d,cs,depth,tol,caps['ADPE'],hit))
                if rad==50 or (group=='additional' and rad==100):
                    for month in range(3):
                        for k in range(len(depth)):
                            y=Y[month,W[:,k],k]
                            chk=cKDTree(y/tol).query(X[month]/tol,p=np.inf)[0]<=1+1e-10 if len(y) else np.zeros(len(qs),bool)
                            np.testing.assert_array_equal(chk,hit[month,:,k])
                            qa['level_checks']+=len(qs)
                loss=((~np.logical_or.accumulate(hit,axis=2)).mean(axis=0).T@w)*100
                assert np.all(np.diff(loss)<1e-9)
                res=dict(**base,scenario=e,fixed_pct=100*((~hit[:,:,j]).mean(axis=0)@w),to50_pct=loss[depth<=50][-1],to100_pct=loss[-1])
                for sp,arr in caps.items():
                    ix=np.searchsorted(depth,arr,side='right')-1;assert ix.min()>=0
                    avg=loss[ix].mean()
                    if rad==100 and not anch:
                        for (yr,stage),ii in season_index[sp].items():
                            seasons.append(dict(**base,scenario=e,species=sp,year=yr,stage=stage,n=len(ii),difference=loss[ix[ii]].mean()-loss[-1]))
                    need=np.where(hit,depth,np.inf).min(axis=2)
                    alt=((arr[:,None,None]<need).mean(axis=(0,1))@w)*100
                    check(avg,alt);qa['cap_checks']+=1
                    res[sp+'_pct']=avg;res[sp+'_extra_pp']=avg-loss[-1]
                    assert avg>=loss[-1]-1e-9
                scores.append(res)

def verify(df):
    tab4=tab('figure4_tile.csv').query('radius==100').copy()
    tab4['site']=tab4.tile.astype(str);tab4['radius']=tab4.radius.astype(float)
    c=df[df.group=='original38'].merge(tab4,on=['model','site','radius','scenario'],validate='one_to_one')
    assert len(c)==38*13*2
    err=[]
    for a,b in [('fixed_pct','fixed_loss'),('to50_pct','cap50_loss'),('to100_pct','cap100_loss')]:
        check(c[a],100*c[b]);err+=list(abs(c[a]-100*c[b]))
    qa.update(fig4_values=len(err),max_error_pp=max(err))
    r=df[df.group=='anchor'].groupby(['site','scenario']).mean(numeric_only=True)
    err=[]
    for s in tab('TableS14.csv').itertuples():
        for exp,prev in [('ssp245',s.moderate_pct),('ssp585',s.high_pct)]:
            new=r.loc[(s.site,exp),s.species+'_pct']
            check(new,prev);err.append(abs(new-prev))
    qa.update(tableS14_values=len(err),tableS14_max_pp=max(err))

if __name__=='__main__':
    if not __debug__:raise RuntimeError("Assertions must be enabled")
    arc=Path(sys.argv[1]);full=Path(sys.argv[2]) if len(sys.argv)>2 else None
    out=R/('out' if not full else 'expanded');out.mkdir(exist_ok=True)
    assert sha(arc.read_bytes())=='b3ad34be87450cafa8d925af7d8833441c9f7ca06748992cfcec5c54200f2876'
    for f,h in cfg['inputs'].items():assert sha((I/f).read_bytes())==h
    assert sha((I/'Signy_GPS_species_footprints.csv').read_bytes())=='458e8956bf8e23a983226e73c565caf1a6d4932e4f90e98c86b4b83284b4d20b'
    z=zipfile.ZipFile(arc)
    geo=read_np(z.read('original_surface_geometry.zip'),'8d92c9a1a63f979853906767124fc18663396afbc9de963fc0805f7cae7d20fc','offshore_fields.npz')
    mask=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(cfg['MASK'])),np.uint8))[:34135].astype(bool)
    assert mask.sum()==33711
    ts=tab('S1_coastal_tiles.csv').query('recorded_modern==1 and eligible==True')
    assert len(ts)==ts.tile.nunique()==108 and set(cfg['TILES'])<=set(ts.tile)
    f=z.read('regional_frame.zip');assert sha(f)=='13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060'
    with zipfile.ZipFile(io.BytesIO(f)) as zz:
        reg=pd.read_csv(zz.open('opportunity_tiles.csv')).query('band_km==5')
    frame=ts[['tile','lat','lon','block']].merge(reg[['tile','recorded_ADPE','recorded_CHPE','recorded_GEPE']],on='tile',validate='one_to_one')
    assert len(frame)==108
    frame.to_csv(out/'roster.csv',index=False)
    places={str(t.tile):(t.lat,t.lon) for t in ts.itertuples()}
    ds={k:dists(lat,lon,geo['lat'],geo['lon']) for k,(lat,lon) in {**places,**cfg['ANCHORS']}.items()}
    caps={sp:np.minimum(t.cap_time.to_numpy(),100) for sp,t in tab('Signy_q95.csv').groupby('species')}
    assert {k:len(v) for k,v in caps.items()}==dict(ADPE=47,CHPE=118,GEPE=11)
    radii=tab('Signy_GPS_species_footprints.csv').set_index('species').median_max_km.to_dict()
    season_index={sp:g.reset_index(drop=True).groupby(['season','stage'],dropna=False).indices for sp,g in tab('Signy_q95.csv').groupby('species')}
    seasons=[]
    paired={int(t) for t,D in ds.items() if t not in cfg["ANCHORS"] and (((D>2)&(D<=50)&mask).sum()>=5)}
    checks=[]
    experiments=['historical','ssp245','ssp585'];support=[];scores=[];qa=dict(cap_checks=0,level_checks=0)
    for m,(digest,tol) in cfg['MODELS'].items():
        for a,anch in get_archive(z,m,full):
            evaluate(a,cfg['ANCHORS'] if anch else places,m,np.array(tol),anch)
        print(m,len(scores),flush=True)
    sup=pd.DataFrame(support);df=pd.DataFrame(scores)
    assert len(sup)==13*(108*6+2)
    sup.to_csv(out/'coverage_model.csv',index=False)
    verify(df)
    df.to_csv(out/'scores_model.csv',index=False)
    pd.DataFrame(checks).to_csv(out/'controls_model.csv',index=False)
    (out/'verification.json').write_text(json.dumps(qa,indent=2)+'\n')
    pd.DataFrame(seasons).to_csv(out/'cohorts_model.csv',index=False)
    print(qa)
