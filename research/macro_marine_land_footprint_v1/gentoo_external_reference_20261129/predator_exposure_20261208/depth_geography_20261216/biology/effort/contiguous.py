import pandas as pd,numpy as np
x=pd.read_csv('effort/weights.csv.gz',float_precision='round_trip')
u=np.load('effort/series.npz')
blocks=[]
for dep,g in x.groupby('dep'):
 seq=u[dep];win=np.lib.stride_tricks.sliding_window_view(seq,381)
 lim=np.partition(win,-10,axis=1)[:,-10]
 assert lim[0]==np.sort(seq[:381])[-10] and lim[-1]==np.sort(seq[-381:])[-10]
 z=g.copy()
 z['match']=z.weight*(len(lim)-np.searchsorted(np.sort(lim),z.required,side='left'))/len(lim)
 blocks.append(z)
d=pd.concat(blocks);d['species']=d.dep.str[:3]
t=d.groupby(['species','dep','model','tile','status'])[['match','weight']].sum().groupby(['species','model','tile','status']).mean()
for k in ['species','model','tile']:
 g=t.groupby(['species','status']+([] if k=='species' else [k])).mean()
 a=(100*g.match/g.weight).unstack('status')
 print(k, a if k=='species' else (a.onlyH>a.shared).groupby('species').sum())
 a.to_csv('effort/contiguous_'+k+'.csv')
