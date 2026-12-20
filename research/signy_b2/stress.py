"""Follow-up stress test after seeing excess coverage in synthetic fixtures.
Stratified only. Fixed designs, independent new seed, 2000 response vectors.
One common slope. Cluster sizes are not increased by these simulations.
"""
import numpy as np
import pandas as pd
from simulate import bank,operator,N
from synthetic import fixture
from model import design

def stress(p):
    rng=np.random.default_rng(40401221)
    early=p.season.to_numpy()==0
    u=rng.normal(size=(len(p),N))
    k=pd.factorize(p.day//7,sort=True)[0]
    b=rng.normal(size=(k.max()+1,N))[k]
    yield 'sparse_noise',np.where(early,30.,10.)[:,None]*(.6*u+.8*b)
    # Between-season variation in the slope. Target is now the mean over
    # random slopes, distinct from the fixed-season common-slope target.
    effects=rng.normal(size=(4,N))*2
    yield 'random_slope_population',10*u+p.mld.to_numpy()[:,None]/10*effects[p.season.to_numpy()]

if __name__=='__main__':
    records=[]
    for seed in [193,817]:
        for spread in [False,True]:
            p=fixture(seed,spread)
            x,_,w=design(p)
            a=bank(p,x,w,'stratified')
            for name,e in stress(p):
                lo,hi=np.percentile(a@e,[2.5,97.5],axis=0,overwrite_input=True)
                covered=int(np.sum((lo<=0)&(hi>=0)))
                records.append(dict(layout=('overlap' if spread else 'single')+str(seed),
                    scenario=name,valid=len(a),covered=covered,miss=N-covered))
    pd.DataFrame(records).to_csv('stress.csv',index=False)

