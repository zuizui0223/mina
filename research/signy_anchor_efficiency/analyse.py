"""Pair same-excursion costs with climate opportunity on common tile/model support."""
import sys, json, io, zipfile, base64, zlib
from pathlib import Path
import numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,'B')
from run import cfg,get_archive,dists,read_np
from trip_source import process,hashes,summary
from pathlib import Path

def costs():
    deps=sorted({k.split('_')[0] for k in hashes if k.endswith('_GPS.csv') and k.startswith(('SIA','SIC','SIG'))})
    assert len(deps)==161
    rows=[]
    with ProcessPoolExecutor(4) as pool:
        for i,(_,x,_) in enumerate(pool.map(process,deps)):
            rows.extend(x)
            if (i+1)%20==0:print('time replay',i+1,flush=True)
    t=pd.DataFrame(rows)
    key=['dep','trip','case','N']
    assert not t.duplicated(key).any()
    primary=t.query("case=='primary' and N=='10' and species=='SIC'")
    assert (len(primary),primary.dep.nunique(),primary.season.nunique())==(23,19,3)
    assert len(t.query("case=='primary' and N=='10' and species=='SIA'"))==1
    med=primary.groupby('dep')[['cycle','time_radius']].median().median()
    np.testing.assert_allclose(med,[172.40961490570527,9217.89482092285],rtol=1e-9)
    print('Verified original 23 excursions and exact time medians',flush=True)
    return t

def climate(t):
    models=list(cfg['MODELS'])
    experiments=['historical','ssp245','ssp585']
    z=zipfile.ZipFile('climate.zip')
    geo=read_np(z.read('original_surface_geometry.zip'),None,'offshore_fields.npz')
    def table(name,member):
        with zipfile.ZipFile(io.BytesIO(z.read(name+'.zip'))) as a:return pd.read_csv(a.open(member+'.csv'))
    tiles=table('regional_frame','opportunity_tiles').query('band_km==5 and recorded_modern==1')
    frame=tiles.merge(table('original_surface_geometry','tile_support').query('eligible==True')[['tile']],on='tile',validate='1:1')
    assert len(frame)==108
    frame=pd.DataFrame([dict(tile="GOPT",lat=cfg["ANCHORS"]["GOPT"][0],lon=cfg["ANCHORS"]["GOPT"][1])])
    mask=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(cfg['MASK'])),np.uint8))[:34135].astype(bool)
    assert mask.sum()==33711
    fields=[]
    for model in models:
        if model in cfg['LOCAL'] and ('vertical-local-'+model+'.zip') not in z.namelist():
            a=next(get_archive(z,model))[0]
            print('Using verified regional archive for anchor; require exact 100 km coverage:',model,flush=True)
        else:a=list(get_archive(z,model))[-1][0]
        depth=a['depth_m']; j=np.argmin(abs(depth-30))
        assert np.all(np.diff(depth)>0) and depth.max()<=100 and abs(depth[j]-30)<=10
        wet=np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in experiments])
        wet&=wet[:,0,None]
        idx=a['raw_index']
        assert mask[idx].all() and len(np.unique(idx))==len(idx)
        fields.append((a,wet,j))
    # Each geometry computed once, including changes in timing sensitivity.
    geom=t[['radius','depth']].drop_duplicates().reset_index(drop=True)
    geom['geometry']=np.arange(len(geom))
    rr=geom.radius.to_numpy();hh=geom.depth.to_numpy()
    assert ((rr>0)&(rr<=80)&(hh>0)&(hh<=80)).all()
    ntiles=0;rows=[]
    for site in frame.itertuples():
        D=dists(site.lat,site.lon,geo['lat'],geo['lon'])
        raw=np.sort(D[(D>2)&(D<=100)&mask])
        nb=np.searchsorted(raw,rr,side='right')
        ne=np.searchsorted(raw,rr*1.25,side='right')
        common=np.ones(len(geom),bool)
        strict=common.copy()
        coarse=common.copy()
        cache=[]
        for (a,wet,j) in fields:
            d=D[a['raw_index']]
            cand=np.flatnonzero((d>2)&(d<=100))
            if len(cand)!=len(raw):
                print('anchor archive incomplete',len(cand),len(raw),flush=True);break
            np.testing.assert_allclose(np.sort(d[cand]),raw)
            q=cand[wet[cand,j]];q=q[np.argsort(d[q])]
            if len(q)<max(5,.8*len(raw)):
                print('anchor wet coverage insufficient',len(q),len(raw),flush=True);break
            _,i,cnt=np.unique(a['native_index'][q],return_index=True,return_counts=True)
            order=np.argsort(i);cells=q[i[order]]
            w=np.tile(cnt[order]/len(q)/3,3)
            assert abs(w.sum()-1)<1e-9
            cb=np.searchsorted(d[q],rr,side='right');ce=np.searchsorted(d[q],rr*1.25,side='right')
            ib=np.searchsorted(d[cells],rr,side='right')-1;ie=np.searchsorted(d[cells],rr*1.25,side='right')-1
            support=(cb>=5)&(cb>=.8*nb)&(ce>=5)&(ce>=.8*ne)
            coarse&=support&(ib>=0)&(ie>=0)
            common&=support&(ib>=1)&(ie>=1)
            strict&=support&(ib>=2)&(ie>=2)
            cache.append((cells,w,ib,ie))
        else:
            ntiles+=1
            ids=np.flatnonzero(coarse)
            if not len(ids):continue
            for model,(a,wet,j),(cells,w,ib,ie) in zip(models,fields,cache):
                depth=a['depth_m'];tol=np.array(cfg['MODELS'][model][1])
                X=a['historical'][:,cells,j]
                pairs=[]
                for e in experiments[1:]:
                    Y=a[e][:,cells]
                    diff=np.max(np.abs(X[:,:,None,None,:]-Y[:,None,:,:,:])/tol,axis=-1)
                    hit=(diff<=1+1e-10)&wet[cells][None,None,:,:]
                    need=np.minimum.accumulate(np.where(hit,depth,np.inf).min(axis=3).reshape(len(w),-1),axis=1)
                    pairs.append(need)
                H=hh[ids]
                req=pairs[1][:,ib[ids]]
                miss=req>H;other=pairs[0][:,ib[ids]]>H
                d_gain=req<=1.25*H
                r_gain=pairs[1][:,ie[ids]]<=H
                for status,sel in [('onlyH',miss&~other),('shared',miss&other)]:
                    wt=w[:,None]*sel
                    m=wt.sum(axis=0)
                    gd=(wt*d_gain).sum(axis=0)
                    gr=(wt*r_gain).sum(axis=0)
                    assert (gd<=m+1e-10).all() and (gr<=m+1e-10).all()
                    rows.extend((int(g),site.tile,model,status,float(m[k]),float(gd[k]),float(gr[k]),bool(common[g]),bool(strict[g])) for k,g in enumerate(ids))
            if ntiles%10==0:print('regional tiles',ntiles,'pairs',len(rows),flush=True)
    assert ntiles in (0,1),ntiles
    df=pd.DataFrame(rows,columns='geometry tile model status mass D R primary strict'.split())
    if len(df):
        assert not df.duplicated(['geometry','tile','model','status']).any()
        assert (df.groupby(['geometry','tile']).size()==26).all()
    print('Gourlay Point 100 km archive gate',ntiles,'of 1; supported geometry-tile pairs',len(df)//26,flush=True)
    return t.merge(geom,on=['radius','depth'],validate='many_to_one'),df

def paired(t,g):
    # Uniform weight for each tile & model inside a trip; then equal trips within deployment.
    gains=g.groupby(['geometry','status']).agg(mass=('mass','mean'),D=('D','mean'),R=('R','mean'),tiles=('tile','nunique')).reset_index()
    # Explicit status rows even when no supported region.
    z=t.merge(pd.DataFrame({'status':['onlyH','shared']}),how='cross').merge(gains,on=['geometry','status'],how='left',validate='many_to_one')
    z['support']=z.tiles.notna()
    z['positive_cost']=z.cycle.gt(0)&z.time_radius.gt(0)&np.isfinite(z.cycle+z.time_radius)
    z['mass_positive']=z.mass.gt(0)
    z['D_pct']=100*z.D/z.mass.where(z.mass_positive)
    z['R_pct']=100*z.R/z.mass.where(z.mass_positive)
    # conditional and unconditional % points per additional hour, defined only with positive costs
    Dtime=z.cycle.where(z.cycle>0)/3600
    Rtime=z.time_radius.where(z.time_radius>0)/3600
    Ptime=z.time_radius_path.where(z.time_radius_path>0)/3600
    z['D_eff']=z.D_pct/Dtime;z['R_eff']=z.R_pct/Rtime
    z['difference']=z.D_eff-z.R_eff
    z['difference_path']=z.D_eff-z.R_pct/Ptime
    z['D_all_eff']=100*z.D/Dtime;z['R_all_eff']=100*z.R/Rtime
    z['difference_all']=z.D_all_eff-z.R_all_eff
    return z

def compact(x):
    fields=['D_pct','R_pct','D_eff','R_eff','difference','difference_path','D_all_eff','R_all_eff','difference_all','tiles']
    out=[]
    groups=['case','species','N','status']
    for key,z in x.groupby(groups):
        q=z[z.support&z.positive_cost]
        v=q[q.mass_positive]
        rec=dict(zip(groups,key))
        rec.update(input_trips=len(z),supported_trips=int(z.support.sum()),cost_supported_trips=len(q),
                   conditional_trips=len(v),deployments=int(v.dep.nunique()),seasons=int(v.season.nunique()),
                   no_mass=int((~q.mass_positive).sum()),zero_D=int((v.D==0).sum()),zero_R=int((v.R==0).sum()))
        dep=v.groupby('dep').difference.median()
        rec.update(wins=int((dep>1e-9).sum()),ties=int((abs(dep)<=1e-9).sum()),losses=int((dep< -1e-9).sum()))
        if len(v):
            a=summary(v,fields[:6]+['tiles'],groups)[0]
            rec.update({k:w for k,w in a.items() if k not in groups})
        if len(q):
            a=summary(q,fields[6:9],groups)[0]
            rec.update({k:w for k,w in a.items() if k not in groups and k not in ['rows','deployments','seasons']})
        out.append(rec)
    return out

def main():
    t,g=climate(costs())
    p=paired(t,g[g.primary])
    coarse=paired(t,g)
    out={'all':compact(p),'strict':compact(paired(t,g[g.strict])),'coarse':compact(coarse)}
    # Same common support (not re-screened) for model deletions
    b=t.query("case=='primary' and species=='SIC' and N=='10'")
    lm={}
    for model in cfg['MODELS']:
        d=paired(b,g[(g.model!=model)&g.primary])
        lm[model]=compact(d)
    out['leave_model']=lm
    out['leave_model_coarse']={m:compact(paired(b,g[g.model!=m])) for m in cfg['MODELS']}
    p0=p.query("case=='primary' and species=='SIC' and N=='10'")
    out['leave_season']={str(s):compact(p0[p0.season!=s]) for s in sorted(p0.season.unique())}
    c0=coarse.query("case=='primary' and species=='SIC' and N=='10'")
    out['leave_season_coarse']={str(s):compact(c0[c0.season!=s]) for s in sorted(c0.season.unique())}
    def clean(x):
        if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
        if isinstance(x,list):return [clean(v) for v in x]
        if isinstance(x,(float,np.floating)) and not np.isfinite(x):return None
        if isinstance(x,np.integer):return int(x)
        return x
    out=clean(out)
    Path('anchor_results.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    print('ANCHOR_PRIMARY')
    print(json.dumps({k:[v for v in out[k] if v['case']=='primary' and v['species']=='SIC'] for k in ['all','strict','coarse']},indent=2,allow_nan=False))
if __name__=='__main__':main()
