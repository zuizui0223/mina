"""Within-band kinematics only. No prey-consumption calibration."""
import numpy as np

def triples(z):
    z=np.asarray(z)
    start=0
    for k in range(4,len(z)):
        for i in range(max(start,k-20),k-3):
            w=z[i:k+1]
            if not ((w>=40)&(w<50)).all():continue
            for j in range(i+2,k-1):
                if min(z[i],z[k])-z[j]<2:continue
                if np.all(np.diff(z[i:j+1])<=0) and np.all(np.diff(z[j:k+1])>=0):
                    yield i,j,k
                    start=k
                    break
            if start==k:break

def classify(t,z):
    dt=np.diff(t)
    if np.median(dt)>1 or dt.max()>1.5:return 'cadence'
    sec=np.floor(t).astype('int64')
    if (np.diff(sec)>1).any():return 'missing'
    if (np.diff(sec)==0).any():
        z=np.array([np.median(g) for g in np.split(z,np.flatnonzero(np.diff(sec))+1)])
    x=np.median(np.lib.stride_tricks.sliding_window_view(z,3),axis=1)
    peak=np.argmax(x)
    low=np.flatnonzero(x<.8*x[peak])
    i=max([-1,*low[low<peak]])+1
    j=min([len(x),*low[low>peak]])
    if j-i<11:return 'short'
    return 'event' if next(triples(x[i:j]),None) else 'none'
