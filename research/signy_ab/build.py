"""Reuse the exact B1a event selection. Fail if source code changes."""
from pathlib import Path
import hashlib
here=Path(__file__).resolve().parent
src=(here.parent/'signy_band/check.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='0c34e4f2e874a782630a25aa819d138535231adf54b5d185ff28406923519af5'
code=src.decode().split(' out=[]')[0]+"""
 j=q.index.get_indexer(d.index[ix],method='nearest',tolerance=pd.Timedelta(seconds=300))
 r=q.to_numpy()[j]
 use=valid&(j>=0)&(r>2)&(r<=50)
 ids=np.flatnonzero(use)
 selected=pd.Series(v[ix][use],index=ids).groupby(block[use]).idxmax().to_numpy(dtype=int)
 peak=v
"""+'\n'.join(line[2:] for line in src.decode().splitlines() if line.startswith(('   X=','   z=')))+"""
 from events import classify
 import csv
 from collections import Counter
 approval={row['deployment']:row for row in csv.DictReader((Path('verified.csv')).open())}
 year=a.index[0].year-int(a.index[0].month<7)
 cnt=Counter()
 left,right=lo[good],hi[good]
 for h in selected:
  if not 40<=z[ix[h]]<50:continue
  cnt['band']+=1
  sl=slice(left[h],right[h]+1)
  dt=np.diff(t[sl])
  if np.median(dt)>1 or dt.max()>1.5:cnt['cadence']+=1;continue
  info=approval.get(dep)
  if not info or not (0<float(info['resolution_dbar'])<=.5 and info['source'] and info['utc_verified']=='yes' and info['instrument']):
   cnt['unverified']+=1;continue
  cnt[classify(t[sl],z[sl])]+=1
 return dict(year=year,**{key:cnt[key] for key in ('band','cadence','unverified','missing','short','none','event')})

if __name__=='__main__':
 deps=sorted({k.split('_')[0] for k in hashes if k.endswith('_GPS.csv') and k.startswith('SIC')})
 with ProcessPoolExecutor(3) as pool:
  df=pd.DataFrame([row for row in pool.map(process,deps) if row is not None])
 assert len(df)==105 and (df.band>=10).sum()==81
 assert (df.band==df.drop(columns=['year','band']).sum(axis=1)).all()
 df['n']=1
 df['timely10']=(df.band-df.cadence>=10).astype(int)
 df['eligible']=(df['none']+df.event>=10).astype(int)
 df['positive']=df.eligible*(df.event>=3)
 agg=df.groupby('year').sum()
 print(agg.to_string())
 agg.to_csv('cascade.csv')
 status='A insufficient coverage'
 if df.eligible.sum()>=20 and (agg.eligible>0).sum()>=2:
  leave=(df.positive.sum()-agg.positive)/(df.eligible.sum()-agg.eligible)
  status=f'A {df.positive.sum()}/{df.eligible.sum()}, season omission {leave.min()} to {leave.max()}'
 print(status)
 Path('status.txt').write_text(status+'\\n')
"""
Path('evaluate.py').write_text(code)
