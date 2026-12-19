"""Pre-access ceiling only. No dive-depth regression or ocean values."""
import hashlib
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
from pyproj import Geod

def nearest(lat, lon):
    # GLORYS12 nominal grid. Ascending latitude, then longitude breaks ties.
    off = np.arange(-1, 3)
    i = np.floor(lat*12).astype(int)[:,None] + np.repeat(off,4)
    j = np.floor(lon*12).astype(int)[:,None] + np.tile(off,4)
    dist = Geod(ellps='WGS84').inv(np.repeat(lon,16), np.repeat(lat,16),
                                 j.ravel()/12, i.ravel()/12)[2].reshape(-1,16)
    k = np.argmin(dist,axis=1)
    idx = np.arange(len(k)), k
    return i[idx]*5000+j[idx], dist[idx]<=6000

def pairs(day, cell):
    good = {k for k,n in Counter(zip(day,cell)).items() if n>=5}
    return {(int(t),int(c)) for t,c in good if (t-1,c) in good}

def summary(rows):
    keys = set().union(*[r[2] for r in rows])
    days = {t for t,c in keys}
    return dict(deployments=sum(bool(p) for _,_,p in rows),
                seasons=len({s for _,s,p in rows if p}),dates=len(days),
                cells=len({c for _,c in keys}),blocks=len({t//7 for t in days}),
                distinct_cell_pairs=len(keys),pairs=sum(len(p) for _,_,p in rows))

def main():
    assert pairs([0]*5+[1]*5+[2]*5,[1]*15)=={(1,1),(2,1)}
    assert not pairs([0]*5+[2]*5,[1]*10)
    assert not pairs([0]*5+[1]*4,[1]*9)
    assert not pairs([0]*5+[1]*5,[1]*5+[2]*5)
    assert nearest(np.array([-61.]),np.array([-46.]))[0][0]==-732*5000-552
    # Build from the same pressure and location selection as the archived A gate.
    root=Path('../research')
    src=(root/'signy_band/check.py').read_bytes()
    assert hashlib.sha256(src).hexdigest()=='0c34e4f2e874a782630a25aa819d138535231adf54b5d185ff28406923519af5'
    code=src.decode().split(' out=[]')[0]+"""
 j=q.index.get_indexer(d.index[ix],method='nearest',tolerance=pd.Timedelta(seconds=300))
 r=q.to_numpy()[j]
 use=valid&(j>=0)&(r>2)&(r<=50)
 ids=np.flatnonzero(use)
 sel=pd.Series(v[ix][use],index=ids).groupby(block[use]).idxmax().to_numpy(dtype=int)
 peak=v[ix[sel]]
"""+'\n'.join(line[2:] for line in src.decode().splitlines() if line.startswith(('   X=','   z=')))+"""
 fixes=a.loc[q.index[j[sel]]].to_numpy()
 days=d.index[ix[sel]].asi8//86400000000000
 year=a.index[0].year-int(a.index[0].month<7)
 return year,days,fixes, int(((z>=40)&(z<50)).sum())
"""
    Path('peak_reader.py').write_text(code)
    from peak_reader import hashes,process,ProcessPoolExecutor
    deps=sorted({k.split('_')[0] for k in hashes if k.endswith('_GPS.csv') and k.startswith('SIC')})
    base=pd.read_csv('band.csv').query("sec==300 and radius==50").set_index('species')
    assert base.loc['All','band']==111 and base.loc['All','n']==150
    with ProcessPoolExecutor(3) as pool:
        raw=[r for r in pool.map(process,deps) if r is not None]
    assert len(raw)==105 and sum(r[3]>=10 for r in raw)==81 and sum(r[3] for r in raw)==6245
    rows=[]
    for h,(s,days,xy,band) in enumerate(raw):
        cell,ok=nearest(*xy.T)
        rows.append((h,s,pairs(days[ok],cell[ok])))
    report={'no_spatial_filter':summary([(h,s,pairs(days,np.zeros_like(days))) for h,(s,days,xy,b) in enumerate(raw)]),
            'nominal_grid':summary(rows)}
    for year in sorted({r[1] for r in rows}):
        report[str(year)]=summary([r for r in rows if r[1]==year])
    tab=pd.DataFrame(report).T
    tab.loc['no_spatial_filter',['cells','distinct_cell_pairs','pairs']]=np.nan
    print('B_PRECHECK',flush=True)
    print(tab.to_csv(float_format='%.0f'))
    tab.to_csv('coverage.csv',float_format='%.0f')
    gates=dict(deployments=30,seasons=3,dates=30,cells=10,blocks=20,distinct_cell_pairs=20)
    failed=[k for k,n in gates.items() if report['nominal_grid'][k]<n]
    status='Provisional ceiling, no ocean mask or mlotst. Timestamp days as supplied. No slope. Failed necessary counts: '+str(failed)
    print(status)
    Path('decision.txt').write_text(status+'\n')
if __name__=='__main__':
    main()
