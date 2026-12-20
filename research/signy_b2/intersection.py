"""Exact probability of no retained 2011 intersection under stratification."""
from itertools import product
from collections import Counter
support=Counter(frozenset(draw) for draw in product(range(4),repeat=4))
for name,edges in {
 'diagonal':{(k,k) for k in range(4)},
 'two_stars':{(0,k) for k in (1,2,3)}|{(k,0) for k in (1,2,3)},
 'complete':set(product(range(4),repeat=2))
}.items():
    total=4**8
    miss=sum(i*j for u,i in support.items() for v,j in support.items()
             if not any(a in u and b in v for a,b in edges))
    print(name,miss,total,miss/total)
