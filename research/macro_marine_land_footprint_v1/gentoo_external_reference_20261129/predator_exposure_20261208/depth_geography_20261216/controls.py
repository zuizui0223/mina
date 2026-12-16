"""Exact expected loss after uniform sampling of whole native columns."""
from math import comb
import numpy as np
from functools import lru_cache
@lru_cache(None)
def curve(n,k):
    out=np.array([comb(n-m,k)/comb(n,k) for m in range(n+1)])
    assert 0<k<=n and out[0]==1 and out[-1]==0
    return out
def control(base,e,X,Y,wet,first,iv,q,qs,d,cs,depth,tol,caps,hit):
    n,k=len(qs),len(cs)
    assert set(cs)<=set(qs)
    D=np.max(abs(X[:,:,None,None,:]-Y[:,first[qs]][:,None,:,:,:])/tol,axis=-1)
    good=(D<=1+1e-10)&wet[first[qs]][None,None,:,:]
    np.testing.assert_array_equal(good[:,:,np.isin(qs,cs)].any(axis=2),hit)
    counts=np.logical_or.accumulate(good,axis=-1).sum(axis=2)
    sample=curve(n,k)[counts]
    full=(counts==0).astype(float)
    near=(~np.logical_or.accumulate(hit,axis=-1)).astype(float)
    assert (near>=full).all() and (sample>=full).all()
    if k==n:np.testing.assert_array_equal(sample,near)
    ix=np.searchsorted(depth,caps,side='right')-1
    for r in (100,50):
        rows=q[d[q]<=r];w=np.bincount(np.searchsorted(qs,iv[rows]),minlength=n)/len(rows)
        stats=dict(**base,scenario=e,query_radius=r,N=n,K=k)
        for name,x in [('near',near),('full',full),('sample',sample)]:
            loss=x.mean(axis=0).T@w*100
            stats[name+'_100m']=loss[-1];stats[name+'_ADPE']=loss[ix].mean()
            stats[name+'_difference']=loss[ix].mean()-loss[-1]
        stats['interaction']=stats['near_difference']-stats['full_difference']
        stats['matched_count_interaction']=stats['near_difference']-stats['sample_difference']
        stats['count_component']=stats['sample_difference']-stats['full_difference']
        assert abs(stats['interaction']-stats['matched_count_interaction']-stats['count_component'])<1e-9
        yield stats
