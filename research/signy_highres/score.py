"""Predefined high-resolution Signy comparison; historical calibration only."""
import sys,json
from pathlib import Path
import numpy as np,pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'signy_paired_efficiency'))
from analyse import costs,paired,compact,cfg
from source import distance

def clean(x):
    if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
    if isinstance(x,list):return [clean(v) for v in x]
    if isinstance(x,(float,np.floating)):return float(x) if np.isfinite(x) else None
    if isinstance(x,np.integer):return int(x)
    return x

def main():
    t=costs().query("case=='primary' and N=='10' and species=='SIC'").copy().reset_index(drop=True)
    t['geometry']=np.arange(len(t))
    a=np.load('highres_fields.npz')
    d=distance(a['lat'],a['lon']).ravel();area=a['area'].ravel()
    dep=a['depth'];j=np.argmin(abs(dep-30))
    assert abs(dep[j]-30)<=5 and dep.max()>=90
    exps=['historical','rcp45','rcp85']
    data={e:np.stack([a[e+'_'+v].reshape(20,3,len(dep),-1) for v in ['TEMP','SALT']],axis=-1) for e in exps}
    wet=np.logical_and.reduce([np.isfinite(x).all(axis=(0,1,4)) for x in data.values()])
    site=np.flatnonzero((d>2)&(d<=100)&wet[j]&np.isfinite(area)&(area>0))
    site=site[np.argsort(d[site])]
    assert len(site)>50
    X=data['historical'][:,:,j,site,:]
    clim={e:np.mean(x[:,:,:,site,:],axis=0).transpose(0,2,1,3) for e,x in data.items()}
    # historical reference local interannual absolute anomalies; no future data in tolerance.
    anomalies=np.abs(X-X.mean(axis=0))
    tol=np.quantile(anomalies.reshape(-1,2),.9,axis=0)
    assert (tol>0).all()
    refs=clim['historical'][:,:,j,:]
    w=np.tile(area[site]/area[site].sum()/3,3)
    assert abs(w.sum()-1)<1e-10
    t['native_base']=np.searchsorted(d[site],t.radius,side='right')
    t['native_extended']=np.searchsorted(d[site],1.25*t.radius,side='right')
    t['native_added']=t.native_extended-t.native_base
    print('NATIVE_SUPPORT',t[['native_base','native_extended','native_added']].describe().to_string(),flush=True)
    # Five genuinely native wet columns rather than five resampled columns; 2 & 10 sensitivity.
    nmax=int(t.native_extended.max()); C=site[:nmax]
    W=wet[:,C].T
    out={'resolution':{'reference_cells':len(site),'depths_m':dep.tolist(),'reference_depth_m':float(dep[j]),'tol_local_q90':tol.tolist(),'nominal_10_20km_wet':[int((d[site]<=r).sum()) for r in [10,20]],'native_base_min_median_max':[int(t.native_base.min()),float(t.native_base.median()),int(t.native_base.max())],'native_extended_min_median_max':[int(t.native_extended.min()),float(t.native_extended.median()),int(t.native_extended.max())],'trips_adding_cells':int((t.native_added>0).sum()),'n_trips':len(t),'eligible_by_min_cells':{str(n):int((t.native_base>=n).sum()) for n in [2,5,10]}},'scores':{}}
    for name,th in [('local_q90',tol),('local_half',tol*.5),('local_1p5',tol*1.5),('original_CESM2',np.array(cfg['MODELS']['CESM2'][1]))]:
        req=[]
        for e in exps[1:]:
            Y=clim[e][:,:nmax]
            diff=np.max(np.abs(refs[:,:,None,None,:]-Y[:,None,:,:,:])/th,axis=-1)
            hit=(diff<=1+1e-10)&W[None,None,:,:]
            need=np.minimum.accumulate(np.where(hit,dep,np.inf).min(axis=3).reshape(len(w),nmax),axis=1)
            req.append(need)
        rows=[]
        for row in t.itertuples():
            b,e=row.native_base,row.native_extended
            if b<2:continue
            H=row.depth
            hi=req[1][:,b-1];moderate=req[0][:,b-1]
            miss=hi>H;other=moderate>H
            for status,sel in [('onlyH',miss&~other),('shared',miss&other)]:
                wt=w*sel;m=wt.sum()
                gd=(wt*(hi<=1.25*H)).sum()
                gr=(wt*(req[1][:,e-1]<=H)).sum()
                assert gd<=m+1e-10 and gr<=m+1e-10
                rows.append((row.geometry,'GOPT','CESM-HR-003',status,m,gd,gr,b))
        g=pd.DataFrame(rows,columns='geometry tile model status mass D R native_base'.split())
        out['scores'][name]={str(n):compact(paired(t,g[g.native_base>=n])) for n in [2,5,10]}
        mainp=paired(t,g[g.native_base>=5])
        out['scores'][name]['leave_season']={str(s):compact(mainp[mainp.season!=s]) for s in sorted(mainp.season.unique())}
    out=clean(out)
    Path('highres_results.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'resolution':out['resolution'],'primary':out['scores']['local_q90']['5']},indent=2,allow_nan=False),flush=True)
if __name__=='__main__':main()
