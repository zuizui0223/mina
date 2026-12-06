"""Fixed historical forward compound physical diagnostic. No response data."""
import numpy as np
SCALE=np.array([.10,.25,.10],float)
MULT=(.5,1.,2.)
EPS=1e-10
BITS=np.array([i.bit_count() for i in range(64)],np.uint8)
WARM_FRESH=(1<<3)|(1<<4)
def mask(d,f):
    z=np.zeros(d.shape[:2],np.uint8)
    for a in range(3):
        z|=((d[:,:,a]<-f-EPS).astype(np.uint8)<<(2*a))
        z|=((d[:,:,a]> f+EPS).astype(np.uint8)<<(2*a+1))
    return z
def diagnose(local,wide,f):
    assert local.ndim==wide.ndim==3 and local.shape[0]==wide.shape[0] and local.shape[2]==wide.shape[2]==3
    assert np.isfinite(local).all() and np.isfinite(wide).all()
    m=mask(local,f);card=BITS[m];K=card.min(1)
    wmatch=(np.max(np.abs(wide),axis=2)<=f+EPS).any(1)
    lmatch=(np.max(np.abs(local),axis=2)<=f+EPS).any(1)
    assert np.array_equal(lmatch,K==0) and np.all(~lmatch|wmatch)
    # Independent component count and direct Boolean wide search.
    assert np.array_equal(K,(np.abs(local)>f+EPS).sum(2).min(1))
    assert np.array_equal(wmatch,(mask(wide,f)==0).any(1))
    minimal=card==K[:,None]
    low=np.where(minimal,m,255).min(1);high=np.where(minimal,m,0).max(1)
    unique=low==high
    comp=K>=2
    wf=(K==2)&unique&(low==WARM_FRESH)
    mean=lambda a:float(np.mean(a))
    out={f"min{k}":mean(K==k) for k in range(4)}
    out.update(local_availability=mean(lmatch),wide_availability=mean(wmatch),
      local_compound=mean(comp),compound_recovered=mean(comp&wmatch),
      compound_unmatched=mean(comp&~wmatch),single_unmatched=mean((K==1)&~wmatch),
      compound_unique_minimal=mean(comp&unique),compound_alternative_minimal=mean(comp&~unique),
      unique_warming_freshening=mean(wf),unique_warming_freshening_unmatched=mean(wf&~wmatch))
    close=lambda a,b:abs(a-b)<1e-12
    assert close(sum(out[f"min{k}"] for k in range(4)),1)
    assert close(out["min0"],out["local_availability"])
    assert close(out["min2"]+out["min3"],out["local_compound"])
    assert close(out["local_compound"],out["compound_recovered"]+out["compound_unmatched"])
    assert close(1-out["wide_availability"],out["single_unmatched"]+out["compound_unmatched"])
    assert close(out["local_compound"],out["compound_unique_minimal"]+out["compound_alternative_minimal"])
    assert out["unique_warming_freshening_unmatched"]<=out["compound_unmatched"]+1e-12
    assert out["unique_warming_freshening"]<=out["min2"]+1e-12
    return out
def series(fields,local,wide,years,site,region):
    """fields time x common candidate centres x absolute values in fixed units."""
    assert np.array_equal(np.asarray(years),np.arange(1995,2019))
    assert np.all(~local|wide) and local.sum()>=5 and wide.sum()>=20
    l=fields[:,local,:];w=fields[:,wide,:]
    ref=l[:10].mean(0);wref=w[:10].mean(0)
    # The fixed climatology searched against itself must match every query.
    zero=diagnose((ref[None,:,:]-ref[:,None,:])/SCALE,(wref[None,:,:]-ref[:,None,:])/SCALE,1.)
    assert zero["local_availability"]==zero["wide_availability"]==1 and zero["compound_unmatched"]==0
    rows=[]
    for i,y in enumerate(years):
        dlocal=(l[i][None,:,:]-ref[:,None,:])/SCALE
        dwide=(w[i][None,:,:]-ref[:,None,:])/SCALE
        previous=None
        for f in MULT:
            r=diagnose(dlocal,dwide,f)
            if previous is not None:
                assert r["local_availability"]>=previous["local_availability"]-1e-12
                assert r["wide_availability"]>=previous["wide_availability"]-1e-12
                assert r["compound_unmatched"]<=previous["compound_unmatched"]+1e-12
            previous=r
            rows.append(dict(region=region,site=site,year=int(y),multiplier=f,n_local=int(local.sum()),n_wide=int(wide.sum()),**r))
    return rows
def selftest():
    cases=0
    def d(x):return np.asarray(x,float)[None,:,:]
    a=diagnose(d([[1,-1,1]]),d([[1,-1,1]]),1.)
    assert a["min0"]==1;cases+=1
    a=diagnose(d([[0,2,-2]]),d([[0,2,-2],[0,0,0]]),1.)
    assert a["min2"]==a["unique_warming_freshening"]==a["compound_recovered"]==1 and a["compound_unmatched"]==0;cases+=1
    a=diagnose(d([[0,2,-2],[-2,2,0]]),d([[0,2,-2],[-2,2,0]]),1.)
    assert a["min2"]==a["compound_unmatched"]==a["compound_alternative_minimal"]==1 and a["unique_warming_freshening"]==0;cases+=1
    a=diagnose(d([[0,2,-2],[0,3,-3]]),d([[0,2,-2],[0,3,-3]]),1.)
    assert a["compound_unique_minimal"]==a["unique_warming_freshening_unmatched"]==1;cases+=1
    a=diagnose(d([[-2,0,0]]),d([[-2,0,0]]),1.)
    assert a["min1"]==a["single_unmatched"]==1 and a["compound_unmatched"]==0;cases+=1
    a=diagnose(d([[0,-2,2]]),d([[0,-2,2]]),1.)
    assert a["compound_unmatched"]==1 and a["unique_warming_freshening"]==0;cases+=1
    a=diagnose(d([[-2,2,-2]]),d([[-2,2,-2]]),1.)
    assert a["min3"]==a["compound_unmatched"]==1;cases+=1
    a=diagnose(d([[0,0,0]]),d([[0,0,0]]),1.)
    assert a["local_availability"]==a["wide_availability"]==1 and a["compound_unmatched"]==0;cases+=1
    return cases
