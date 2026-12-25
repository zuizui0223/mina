from itertools import combinations,product
from math import comb
import numpy as np
rng=np.random.default_rng(20261215)
N=0
for n in range(1,11):
 for k in range(1,n+1):
  a=np.arange(n+1)
  h=np.zeros(n+1);h[k:]=np.r_[1,np.cumprod(np.arange(n-k,0,-1)/np.arange(n,k,-1))][::-1]
  assert np.allclose(h,[comb(i,k)/comb(n,k) for i in a])
  ix=np.array(list(combinations(range(n),k)))
  for j in range(50):
   t,s,d=rng.uniform(size=(3,n))<rng.uniform(size=(3,1))
   f=np.stack([t&s,t,s,t|s])
   A,B,C,U=h[n-f.sum(1)]-h[n-(f|d).sum(1)]
   direct=(~(t&s)[ix].any(1)&d[ix].any(1))
   split=direct&t[ix].any(1)&s[ix].any(1)
   assert abs(split.mean()-(A-B-C+U))<1e-12 and abs(direct.mean()-A)<1e-12
   N+=1
print(N,'enumeration comparisons passed')
