"""Signy B only. Days are integer UTC days since 1970."""
import numpy as np
import pandas as pd
from pyproj import Geod

def match(lat,lon,ys,xs):
    # Select before applying the wet mask. Sorted coordinates break exact ties.
    def candidates(grid,v):
        assert np.allclose(np.diff(grid),1/12,atol=1e-5)
        assert min(v)>=grid[0] and max(v)<=grid[-1]
        return (np.searchsorted(grid,v)[:,None]+np.arange(-2,2)).clip(0,len(grid)-1)
    i=np.repeat(candidates(ys,lat),4,axis=1)
    j=np.tile(candidates(xs,lon),4)
    r=Geod(ellps='WGS84').inv(np.repeat(lon,16),np.repeat(lat,16),
                              xs[j].ravel(),ys[i].ravel())[2].reshape(-1,16)
    k=np.arange(len(lat)),np.argmin(r,axis=1)
    return i[k],j[k],r[k]<=6000

def changes(frame):
    a=frame.loc[np.isfinite(frame.mld)&(frame.mld>0)].copy()
    theta=2*np.pi*((a.sec%86400)/86400+a.lon/360)
    a['sin'],a['cos']=np.sin(theta),np.cos(theta)
    keys=['dep','season','cell']
    s=a.groupby(keys+['day'],as_index=False).agg(depth=('depth','median'),
        radius=('radius','median'),mld=('mld','first'),sin=('sin','mean'),
        cos=('cos','mean'),n=('depth','size'))
    s=s[s.n>=5].copy()
    diff=s.groupby(keys)[['day','depth','radius','mld','sin','cos']].diff()
    for k in ['depth','radius','mld','sin','cos']:
        s[k]=diff[k]
    return s.loc[diff.day==1].reset_index(drop=True)

def design(p):
    x=np.column_stack([p.mld/10,p.radius,p.sin,p.cos,pd.get_dummies(p.season,dtype=float)])
    w=1/p.groupby('dep').dep.transform('size').to_numpy()
    return x,p.depth.to_numpy(),w

def slope(x,y,w):
    a=np.sqrt(w)
    b,_,rank,_=np.linalg.lstsq(x*a[:,None],y*a,rcond=None)
    return float(b[0]) if rank==x.shape[1] else None

def estimate(p):
    counts=dict(deployments=p.dep.nunique(),seasons=p.season.nunique(),
                dates=p.day.nunique(),cells=p.cell.nunique(),blocks=(p.day//7).nunique(),
                changes2=len(p.loc[p.mld.abs()>=2,['cell','day']].drop_duplicates()))
    out=dict(status='insufficient coverage',pairs=len(p),**counts)
    if any(counts[k]<n for k,n in dict(deployments=30,seasons=3,dates=30,cells=10,blocks=20,changes2=20).items()):
        return out
    x,y,w=design(p)
    b=slope(x,y,w)
    if b is None:
        return dict(out,status='rank deficient')
    rng=np.random.Generator(np.random.PCG64(20261218))
    def multiplicity(idx):
        n=idx.max()+1
        return np.bincount(rng.integers(n,size=n),minlength=n)[idx]
    dep=pd.factorize(p.dep,sort=True)[0]
    block=pd.factorize(p.day//7,sort=True)[0]
    boot=[]
    for _ in range(9999):
        v=slope(x,y,w*multiplicity(dep)*multiplicity(block))
        if v is not None:
            boot.append(v)
    out['valid']=len(boot)
    if len(boot)<.95*9999:
        return dict(out,status='bootstrap rank failure')
    lo,hi=np.percentile(boot,[2.5,97.5])
    omit={str(k):slope(*design(p[p.season!=k])) for k in sorted(p.season.unique())}
    return dict(out,status='positive' if lo>0 else 'negative' if hi<0 else 'unresolved',
                m_per_10m=b,interval=[lo,hi],omit=omit)
