import numpy as np
from events import triples,classify
assert list(triples([45,44,43,44,45,44,43,44,45]))==[(0,2,4),(4,6,8)]
for trace in ([45]*30,[50,48,46,48,49],[43,41,39,41,43],[40,41,42,43,44,45,44,43,42,41,40],[45,44,43.1,44,45]):
    assert not list(triples(trace))
assert list(triples([42,41,40,41,42]))==[(0,2,4)]
z=np.array([3,20]+[45]*6+[44,43,42,42,43,44]+[45]*6+[20,3])
t=np.arange(len(z))
assert classify(t,z)=='event'
assert classify(t*2,z)=='cadence'
assert classify(t+(t>8),z)=='cadence'
assert classify(t,np.where(t==8,42,45))=='none'
assert classify(t,np.full(len(z),45))=='none'
assert classify(t[:10],z[:10])=='short'
print('Synthetic movement checks passed')
