"""Signy B2 diagnostic only, 20 Dec 2026. Never pass empirical responses.
Fixed four seasons. Compare pooled and within-season crossed multinomial
draws with a positive-weight sensitivity (independent normalized exponentials).
9999 draws, percentile intervals. Reuse the linear slope operators over 2000
independent response simulations per scenario. No redraw of deficient samples.
"""
import numpy as np
import pandas as pd
from model import design,changes
B=9999
N=2000

def operator(x,w):
    a=np.sqrt(w)
    z=x*a[:,None]
    u,s,v=np.linalg.svd(z,full_matrices=False)
    if s[-1]<=s[0]*max(z.shape)*np.finfo(float).eps:
        return None
    return ((v[:,0]/s)@u.T)*a

def bank(p,x,w,mode):
    rng=np.random.default_rng(20261218)
    plans=[]
    for season in ([None] if mode=='pooled' else sorted(p.season.unique())):
        ix=np.flatnonzero(p.season.to_numpy()==season) if season is not None else np.arange(len(p))
        plans.append((ix,*[pd.factorize(z.iloc[ix],sort=True)[0] for z in (p.dep,p.day//7)]))
    def draw(idx):
        n=idx.max()+1
        if mode=='positive':
            a=rng.exponential(size=n)
            return (a/a.mean())[idx]
        return np.bincount(rng.integers(n,size=n),minlength=n)[idx]
    ops=[]
    lost=np.zeros(p.season.nunique(),int)
    season=pd.factorize(p.season,sort=True)[0]
    for _ in range(B):
        weights=w.copy()
        for ix,d,b in plans:
            weights[ix]*=draw(d)*draw(b)
        missing=np.bincount(season[weights>0],minlength=len(lost))==0
        lost+=missing
        if missing.any():
            continue
        op=operator(x,weights)
        if op is not None:
            ops.append(op)
    a=np.asarray(ops)
    assert np.max(np.abs(a@x-np.eye(x.shape[1])[0]))<1e-7
    print('RANK',mode,len(a),lost.tolist(),flush=True)
    return a

def errors(p):
    rng=np.random.default_rng(20401220)
    def normal(n):
        return rng.normal(size=(n,N))
    def shared(z):
        idx,u=pd.factorize(z,sort=True)
        return normal(len(u))[idx]
    iid=normal(len(p))
    dep=shared(p.dep)
    block=shared(p.day//7)
    yield 'iid',10*iid
    yield 'crossed',np.sqrt(50)*iid+5*dep+5*block
    yield 'block_heavy',np.sqrt(15)*iid+np.sqrt(10)*dep+np.sqrt(75)*block
    dates=pd.concat([p.day,p.day-1])
    noise=shared(pd.MultiIndex.from_arrays([np.tile(p.dep,2),np.tile(p.cell,2),dates]))
    delta=(noise[:len(p)]-noise[len(p):])/np.sqrt(2)
    # AR(1) block disturbances within season, with shared adjacent-day noise.
    ar=np.empty_like(iid)
    for _,q in p.groupby('season'):
        state=normal(1)
        for k in range(q.day.min()//7,q.day.max()//7+1):
            state=.7*state+np.sqrt(.51)*normal(1)
            ar[q.index[q.day//7==k]]=state
    yield 'serial',np.sqrt(50)*delta+5*dep+5*ar

def run(p,label):
    p=p.reset_index(drop=True)
    assert (p.depth==0).all()
    x,_,w=design(p)
    base=operator(x,w)
    rows=[]
    for mode in ('pooled','stratified','positive'):
        a=bank(p,x,w,mode)
        if label=='as_supplied' and mode=='pooled':
            assert len(a)==8770
        for scenario,e in errors(p):
            # Shift equivariance: identical coverage at beta=0 and +3.
            # Nonzero nuisance coefficients cancel since a@x is the unit row.
            lo,hi=np.percentile(a@e,[2.5,97.5],axis=0,overwrite_input=True)
            hit=(lo<=0)&(hi>=0)
            b=base@e
            rows.append(dict(layout=label,method=mode,scenario=scenario,valid=len(a),
                covered=int(hit.sum()),false_positive=int((~hit).sum()),
                positive_at_3=int((lo+3>0).sum()),bias=b.mean(),sd=b.std(ddof=1),
                width=np.median(hi-lo)))
    return rows

def supplied():
    import audit
    from run_b import read_rows,connect
    DAY=86400000000000
    rows=[(d,s,t,xy,np.zeros(len(t)),r) for d,s,t,xy,_,r in read_rows()]
    ys,xs,ocean,wet=audit.main([(s,t//DAY,xy,None) for _,s,t,xy,_,_ in rows])
    first=min(int(t.min())//DAY for _,_,t,*_ in rows if len(t))
    last=max(int(t.max())//DAY for _,_,t,*_ in rows if len(t))
    cube=np.full((last-first+1,len(ys),len(xs)),np.nan)
    for day,v in ocean.items():
        cube[day-first]=v.reshape(len(ys),len(xs))
    frame=pd.concat([connect(r,(ys,xs,first,cube)) for r in rows],ignore_index=True)
    p=changes(frame)
    expected={(rows[h][0],s,c,t) for h,s,pairs in wet for t,c in pairs}
    assert len(p)==len(expected) and set(zip(p.dep,p.season,p.cell,p.day))==expected
    assert len(p)==407
    return p

if __name__=='__main__':
    out=pd.DataFrame(run(supplied(),'as_supplied'))
    out.to_csv('calibration.csv',index=False,float_format='%.6f')
    print(out.to_csv(index=False,float_format='%.6f'))
