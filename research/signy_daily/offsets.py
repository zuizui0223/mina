"""2026-12-20. Design sensitivity only. No selection or inference.
Add h hours to both clocks for all deployments. This preserves the peak-fix
match. +3 would convert UTC-03:00 to UTC. No clock basis is presumed.
Also examine all 16 combinations of 0 and +3 applied by season (2011,
2013, 2015, 2018 in order). These are sensitivity scenarios only.
The ocean audit runs on the union of scenarios, never pool their counts.
"""
from itertools import product
import numpy as np
import pandas as pd
import audit
from run_b import read_rows,connect
from model import changes,design

DAY=86400000000000
HOUR=DAY//24
hours=range(-12,13)

def rank_check(p):
    x,y,w=design(p)
    assert np.all(y==0)
    def full(weights):
        return int(np.linalg.lstsq(x*np.sqrt(weights)[:,None],y,rcond=None)[2]==x.shape[1])
    dep=pd.factorize(p.dep,sort=True)[0]
    block=pd.factorize(p.day//7,sort=True)[0]
    season,labels=pd.factorize(p.season,sort=True)
    rng=np.random.Generator(np.random.PCG64(20261218))
    def draw(idx):
        n=idx.max()+1
        return np.bincount(rng.integers(n,size=n),minlength=n)[idx]
    complete=valid=0
    missing=np.zeros(len(labels),dtype=int)
    for _ in range(9999):
        weights=w*draw(dep)*draw(block)
        absent=np.bincount(season[weights>0],minlength=len(labels))==0
        missing+=absent
        if not absent.any():
            complete+=1
            valid+=full(weights)
    return dict(rank_ok=full(w),complete=complete,valid=valid,
                **{'miss_'+str(s):int(n) for s,n in zip(labels,missing)})

def main():
    rows=[(d,s,t,xy,np.zeros(len(t)),r) for d,s,t,xy,_,r in read_rows()]
    raw=[(s,(t+h*HOUR)//DAY,xy,None) for h in hours for d,s,t,xy,_,r in rows]
    ys,xs,ocean,wet=audit.main(raw)
    first=min(int(t.min())//DAY for _,_,t,*_ in rows if len(t))-1
    last=max(int(t.max())//DAY for _,_,t,*_ in rows if len(t))+1
    cube=np.full((last-first+1,len(ys),len(xs)),np.nan)
    for day,v in ocean.items():
        cube[day-first]=v.reshape(len(ys),len(xs))
    results=[]
    frames={}
    for i,h in enumerate(hours):
        frame=pd.concat([connect((d,s,t+h*HOUR,xy,z,r),(ys,xs,first,cube))
                         for d,s,t,xy,z,r in rows],ignore_index=True)
        p=changes(frame)
        expected={(rows[k%len(rows)][0],s,c,t) for k,s,ps in wet
                  if k//len(rows)==i for t,c in ps}
        assert len(p)==len(expected) and set(zip(p.dep,p.season,p.cell,p.day))==expected
        frames[h]=p
    seasons=[2011,2013,2015,2018]
    for shifts in product([0,3],repeat=4):
        if len(set(shifts))==1:
            continue
        frames["/".join(map(str,shifts))]=pd.concat([frames[h].loc[frames[h].season==s] for s,h in zip(seasons,shifts)],ignore_index=True)
    for h,p in frames.items():
        counts=dict(deps=p.dep.nunique(),seasons=p.season.nunique(),dates=p.day.nunique(),
                    cells=p.cell.nunique(),blocks=(p.day//7).nunique(),
                    changes2=len(p.loc[p.mld.abs()>=2,['cell','day']].drop_duplicates()))
        ok=all(counts[k]>=v for k,v in dict(deps=30,seasons=3,dates=30,cells=10,blocks=20,changes2=20).items())
        early=p[p.season==2011]
        out=dict(hours=h,pairs=len(p),deps11=early.dep.nunique(),blocks11=(early.day//7).nunique(),**counts,coverage=ok,**rank_check(p))
        out['eligible']=bool(ok and out['rank_ok'] and out['valid']>=9500)
        if h==0:
            assert (len(p),counts['changes2'],out['complete'],out['miss_2011'])==(407,253,8770,1054)
        results.append(out)
    df=pd.DataFrame(results)
    df.to_csv('offsets.csv',index=False)
    print('OFFSET_TABLE')
    print(df.to_csv(index=False))
    print('Eligible scenarios only, no clock validation or outcome scoring:',df.loc[df.eligible,'hours'].tolist())

if __name__=='__main__':
    main()
