import numpy as np
import pandas as pd
from model import design
from simulate import bank
from empirical import score
rng=np.random.default_rng(20261220)
k=np.arange(400)
p=pd.DataFrame(dict(dep=k%80,season=k%4,day=7*(k%23)+700*(k%4),mld=rng.normal(size=400)*10,radius=rng.normal(size=400),sin=rng.normal(size=400),cos=rng.normal(size=400),depth=0.))
x,y,w=design(p)
a=bank(p,x,w,'stratified')
p.depth=3*p.mld/10-p.radius+p.cos+p.season
r=score(p,a)
assert np.allclose([r['m_per_10m'],*r['interval'],*r['omit'].values()],3)
print('Known slope, bootstrap and season omissions passed')
