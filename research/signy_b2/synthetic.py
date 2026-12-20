"""Fully synthetic stress tests. Run beside simulate.py with ../signy_daily on PYTHONPATH."""
import numpy as np
import pandas as pd
from simulate import run,operator
from model import design,slope

def fixture(seed,spread):
    rng=np.random.default_rng(seed)
    groups=[]
    for s,(nd,nb,n) in enumerate([(4,4,16),(13,4,23),(19,8,94),(54,8,274)]):
        dep=np.r_[np.arange(nd),rng.integers(nd,size=n-nd)]
        block=dep%nb
        if spread:
            block[nd:]=(block[nd:]+rng.integers(2,size=n-nd))%nb
        day=(s*60+block)*7+rng.integers(7,size=n)
        # Unique deployment-cell-day records.
        cells=rng.integers(60,size=n)
        seen=set()
        for k in range(n):
            while (dep[k],day[k],cells[k]) in seen:
                cells[k]=(cells[k]+1)%60
            seen.add((dep[k],day[k],cells[k]))
        ocean=rng.normal(size=(nb*7,60))[day-s*420,cells]
        z=.7*ocean+.4*rng.normal(size=nb)[block]
        groups.append(pd.DataFrame(dict(dep=dep+s*100,day=day,season=s,depth=0.,
            cell=cells,mld=z*10,radius=z*.2+rng.normal(size=n),
            sin=rng.uniform(-1,1,n),cos=rng.uniform(-1,1,n))))
    return pd.concat(groups,ignore_index=True)

if __name__=='__main__':
    records=[]
    for seed in [193,817]:
        for spread in [False,True]:
            p=fixture(seed,spread)
            x,_,w=design(p)
            rng=np.random.default_rng(seed)
            for _ in range(20):
                y=rng.normal(size=len(p))
                wt=w*rng.integers(3,size=len(p))
                op=operator(x,wt)
                direct=slope(x,y,wt)
                if op is None:
                    assert direct is None
                else:
                    assert abs(op@y-direct)<1e-9
            assert operator(x,w*(p.season.to_numpy()!=0)) is None
            label=('overlap' if spread else 'single')+str(seed)
            print(label,flush=True)
            records+=run(p,label)
            pd.DataFrame(records).to_csv('synthetic.csv',index=False,float_format='%.6f')
