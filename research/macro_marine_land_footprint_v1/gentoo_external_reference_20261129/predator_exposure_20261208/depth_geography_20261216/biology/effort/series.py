from pathlib import Path
import numpy as np,pandas as pd,sys,zipfile,hashlib,io
sys.path.insert(0,'bio')
from tracks import read,dist
from concurrent.futures import ProcessPoolExecutor
hashes=pd.read_csv('bio/sources.csv').set_index('source').sha256.to_dict()
def process(dep):
 n={'A':'','C':'c','G':'g'}[dep[2]]
 def series(kind):
  name,=[k for k in hashes if k.startswith(dep+'_') and k.endswith('_'+kind.upper()+'.csv')]
  if n=='c' and kind=='tdr':
   data=(Path('raw/sic')/name).read_bytes()
  else:
   with zipfile.ZipFile('raw/'+n+kind+'.zip') as z:
    data=z.read(next(k for k in z.namelist() if k.endswith('/'+name)))
  assert hashlib.sha256(data).hexdigest()==hashes[name]
  class Source:
   def open(self,k):return io.BytesIO(data)
  return read(Source(),name)
 a=series('gps').dropna()
 a=a[a.iloc[:,0].between(-90,-45)&a.iloc[:,1].abs().le(180)]
 x,y=a.to_numpy().T
 assert dist(x[0],y[0])<=10
 speed=dist(x[1:],y[1:],x[:-1],y[:-1])*1000/np.diff(a.index.asi8/1e9)
 q=pd.Series(dist(x,y,x[0],y[0]),index=a.index)[np.r_[False,speed<=15]|np.r_[speed<=15,False]]
 p=series('tdr').iloc[:,0].dropna()
 bad=(p<=-9)|(p>=230)|(p.diff().abs()>8*p.index.to_series().diff().dt.total_seconds())
 p=p[~bad.astype(float).rolling('121s',center=True).max().astype(bool)]
 base=p.resample('min').min().rolling(61,center=True,min_periods=1).median()
 d=p-base.reindex(p.index,method='ffill').to_numpy()
 # Count only complete excursions bounded on both sides by <=5 dbar.
 t=d.index.asi8/1e9;v=d.values
 edges=np.flatnonzero(v<=5)
 lo=edges[:-1];hi=edges[1:]
 gaps=np.r_[0,np.cumsum(np.diff(t)>10)]
 good=(hi-lo>1)&(t[hi]-t[lo]>=10)&(gaps[hi]==gaps[lo])&(t[lo]>=q.index.asi8[0]/1e9)&(t[hi]<=q.index.asi8[-1]/1e9)
 ix=np.array([i+1+np.argmax(v[i+1:j]) for i,j in zip(lo[good],hi[good])],dtype=int)
 rec={'dep':dep,'flagged':bad.sum(),'cadence':np.median(np.diff(t)),'complete':len(ix)}
 for sec in (300,):
  j=q.index.get_indexer(d.index[ix],method='nearest',tolerance=pd.Timedelta(seconds=sec))
  r=q.to_numpy()[j]
  near=(j>=0)&(r>2)&(r<=50)
  deep=near&(v[ix]>50)
  if sec in (300,120):
   # Require observed shallow intervals to distinguish repeated excursions.
   shallow=v<=2
   starts=np.flatnonzero(shallow & ~np.r_[False,shallow[:-1]])
   ends=np.flatnonzero(shallow & ~np.r_[shallow[1:],False])
   ok=(t[ends]-t[starts]>=10)&(gaps[ends]==gaps[starts])
   br=starts[ok]
   block=np.searchsorted(br,ix)
   valid=(block>0)&(block<len(br))

   use=valid&(j>=0)&(r>2)&(r<=rmax[dep])
   peaks=pd.Series(v[ix][use]).groupby(block[use]).max()

   return dep,peaks.to_numpy()
meta=pd.concat([pd.read_csv('bio/'+s+'_tracks.csv') for s in 'acg']).query('seconds==300')
rmax=dict(zip(meta.dep,meta.rmax+1e-9))
if __name__=='__main__':
 p=pd.read_csv('reach/peaks.csv').query('events300>=10').set_index('dep')
 with ProcessPoolExecutor(4) as pool:
  out=dict(pool.map(process,p.index))
 for k,u in out.items():
  assert len(u)==p.loc[k,'events300']
  np.testing.assert_allclose(np.sort(u)[[-1,-10,-20]],p.loc[k,['d1_300','d10_300','d20_300']].to_numpy(float),atol=1e-10)
 assert len(out)==49 and min(map(len,out.values()))==381
 np.savez_compressed('effort/series.npz',**out)
 print(len(out),sum(map(len,out.values())))
