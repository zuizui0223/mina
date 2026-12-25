"""Palmer transfer of the r8 native-grid environmental opportunity calculation."""
from pathlib import Path
import sys,json
import numpy as np,pandas as pd

def distance(lat,lon,a,b):
    a,b=np.radians([a,b]);lat,lon=np.radians(lat),np.radians(lon)
    return 6371.0088*2*np.arcsin(np.sqrt(np.clip(np.sin((lat-a)/2)**2+np.cos(lat)*np.cos(a)*np.sin((lon-b)/2)**2,0,1)))

def requirements(refs,Y,W,dep,th):
    # Exact original r8 matching and cumulative minimum matching depth.
    diff=np.max(np.abs(refs[:,:,None,None,:]-Y[:,None,:,:,:])/th,axis=-1)
    hit=(diff<=1+1e-10)&W[None,None,:,:]
    return np.minimum.accumulate(np.where(hit,dep,np.inf).min(axis=3).reshape(refs.shape[0]*refs.shape[1],Y.shape[1]),axis=1)

def merits(row,req,w,b,e):
    H=row.H_m
    hi=req[1][:,b-1]; moderate=req[0][:,b-1]
    miss=hi>H;other=moderate>H
    result=[]
    for status,sel in [('onlyH',miss&~other),('shared',miss&other)]:
        wt=w*sel;m=wt.sum()
        gd=(wt*(hi<=1.25*H)).sum()
        gr=(wt*(req[1][:,e-1]<=H)).sum()
        assert 0<=gd<=m+1e-10 and 0<=gr<=m+1e-10
        rec=dict(status=status,mass=m,gainD=gd,gainR=gr,
            D_pct=100*gd/m if m>0 else np.nan,R_pct=100*gr/m if m>0 else np.nan,
            D_eff=100*gd/(row.extra_depth_10_min/60),R_eff=100*gr/(row.extra_radius_min/60),
            D_eff_allcycles=100*gd/(row.extra_depth_all_min/60))
        rec['adv']=rec['D_eff']-rec['R_eff']
        rec['adv_allcycles']=rec['D_eff_allcycles']-rec['R_eff']
        rec['D_cond_eff']=rec['D_eff']/m if m>0 else np.nan
        rec['R_cond_eff']=rec['R_eff']/m if m>0 else np.nan
        rec['adv_cond']=rec['D_cond_eff']-rec['R_cond_eff']
        result.append(rec)
    return result

F=['mass','gainD','gainR','D_eff','R_eff','adv','D_eff_allcycles','adv_allcycles']
C=['D_pct','R_pct','D_cond_eff','R_cond_eff','adv_cond']
def summarize(s,seed=602035):
    out={'input_trips':len(s),'supported_trips':int(s.support.sum())}
    s=s[s.support].copy()
    out.update(deployments=int(s.deployment.nunique()),seasons=int(s.season.nunique()),loss_trips=int((s.mass>0).sum()),zero_loss_trips=int((s.mass==0).sum()),added_cells_trips=int((s.native_added>0).sum()))
    if s.empty:return out
    def calc(q,fields):
        if q.empty:return None
        u=q.groupby(['season','deployment'])[fields].median().reset_index()
        med=u[fields].median()
        r={'n_deployments':len(u),'median':med.to_dict()}
        if len(u)>=5:
            rng=np.random.default_rng(seed);bs=[]
            for _,g in u.groupby('season'):
                x=g[fields].to_numpy()
                bs.append(x[rng.integers(len(x),size=(9999,len(x)))])
            bm=np.median(np.concatenate(bs,axis=1),axis=1)
            r['ci95_conditional_on_sampled_seasons']={f:np.quantile(bm[:,i],[.025,.975]).tolist() for i,f in enumerate(fields)}
        return r
    out['unconditional']=calc(s,F)
    out['conditional']=calc(s[s.mass>0],C)
    for f in ['adv','adv_allcycles']:
        x=s.groupby('deployment')[f].median()
        out[f+'_directions']={'depth':int((x>1e-9).sum()),'radius':int((x< -1e-9).sum()),'tie':int((abs(x)<=1e-9).sum())}
    return out

def clean(x):
    if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
    if isinstance(x,list):return [clean(v) for v in x]
    if isinstance(x,(float,np.floating)):return float(x) if np.isfinite(x) else None
    if isinstance(x,np.integer):return int(x)
    return x

def main():
    src=Path(sys.argv[1]);inputs=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(exist_ok=True,parents=True)
    t=pd.read_csv(inputs/'trip_inputs.csv')
    assert (len(t),t.deployment.nunique(),t.trip.nunique())==(22,19,22)
    assert t.groupby('species').size().to_dict()=={'ADPE':13,'GEPE':9}
    assert (t[['R_km','H_m','extra_depth_10_min','extra_depth_all_min','extra_radius_min']]>0).all().all()
    assert (t[['R_km','H_m']]<=80).all().all()
    centres=json.loads((inputs/'colony_centres.json').read_text())
    exps=['historical','rcp45','rcp85']
    with np.load(src,allow_pickle=False) as a:
        lat,lon,area=[a[x].ravel() for x in ['lat','lon','area']]
        dep=a['depth'];j=int(np.argmin(abs(dep-30)))
        assert abs(dep[j]-30)<=5 and dep.max()>=90 and np.all(np.diff(dep)>0)
        data={e:np.stack([a[e+'_'+v].reshape(20,3,len(dep),-1) for v in ['TEMP','SALT']],axis=-1) for e in exps}
    wet=np.logical_and.reduce([np.isfinite(x).all(axis=(0,1,4)) for x in data.values()])
    info={};sites={};rows=[]
    for island,centre in centres.items():
        d=distance(lat,lon,centre['lat'],centre['lon'])
        site=np.flatnonzero((d>2)&(d<=100)&wet[j]&np.isfinite(area)&(area>0))
        site=site[np.argsort(d[site])]
        assert len(site)>50,(island,len(site))
        X=data['historical'][:,:,j,site,:]
        tol=np.quantile(np.abs(X-X.mean(axis=0)).reshape(-1,2),.9,axis=0)
        assert (tol>0).all()
        q=t[t.island==island].copy()
        q['native_base']=np.searchsorted(d[site],q.R_km,side='right')
        q['native_extended']=np.searchsorted(d[site],q.R_km*1.25,side='right')
        q['native_added']=q.native_extended-q.native_base
        info[island]={'reference_cells':len(site),'local_q90':tol.tolist(),'cells_within_10_20km':[int((d[site]<=r).sum()) for r in [10,20]],
            'trip_count':len(q),'support':{str(n):int((q.native_base>=n).sum()) for n in [2,5,10]},'added_cells_trips':int((q.native_added>0).sum())}
        w=np.tile(area[site]/area[site].sum()/3,3)
        assert abs(w.sum()-1)<1e-9
        clim={e:np.mean(x[:,:,:,site,:],axis=0).transpose(0,2,1,3) for e,x in data.items()}
        sites[island]=(q,site,tol,w,clim)
    common=np.median([s[2] for s in sites.values()],axis=0)
    for island,(q,site,tol,w,clim) in sites.items():
        refs=clim['historical'][:,:,j,:];nmax=int(q.native_extended.max())
        W=wet[:,site[:nmax]].T
        for name,th in [('local_q90',tol),('local_half',tol*.5),('local_1p5',tol*1.5),('common_q90',common),('common_half',common*.5)]:
            req=[requirements(refs,clim[e][:,:nmax],W,dep,th) for e in exps[1:]] if nmax>0 else []
            for row in q.itertuples(index=False):
                b,e=int(row.native_base),int(row.native_extended)
                base={**row._asdict(),'tolerance':name}
                if b<2:
                    recs=[dict(status=z,mass=np.nan,gainD=np.nan,gainR=np.nan,**{k:np.nan for k in ['D_pct','R_pct','D_eff','R_eff','adv','D_eff_allcycles','adv_allcycles','D_cond_eff','R_cond_eff','adv_cond']}) for z in ['onlyH','shared']]
                else:recs=merits(row,req,w,b,e)
                rows.extend([{**base,**r} for r in recs])
    df=pd.DataFrame(rows)
    assert len(df)==22*5*2 and not df.duplicated(['trip','tolerance','status']).any()
    df.to_csv(out/'palmer_trip_recovery.csv',index=False)
    result={'geometry':info,'common_tolerance':common.tolist(),'depths_m':dep.tolist(),'reference_depth_m':float(dep[j]),'scores':{}}
    for (tol,st),z in df.groupby(['tolerance','status']):
        aa={}
        for n in [2,5,10]:
            z=z.copy();z['support']=z.native_base>=n
            g={s:summarize(x) for s,x in z.groupby('species')}
            g['by_colony']={f'{species}_{site}':summarize(x) for (species,site),x in z.groupby(['species','island'])}
            g['leave_season']={str(y):{s:summarize(x) for s,x in z[z.season!=y].groupby('species')} for y in sorted(z.season.unique())}
            aa[str(n)]=g
        result['scores'].setdefault(tol,{})[st]=aa
    (out/'palmer_recovery_summary.json').write_text(json.dumps(clean(result),indent=2,allow_nan=False)+'\n')
    print(json.dumps(clean({'geometry':info,'common_tolerance':common.tolist(),'primary':result['scores']['local_q90']['onlyH']['5']}),indent=2))
if __name__=='__main__':main()
