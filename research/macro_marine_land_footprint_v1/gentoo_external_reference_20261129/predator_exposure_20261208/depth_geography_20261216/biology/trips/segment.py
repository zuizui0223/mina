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
 keep=np.r_[False,speed<=15]|np.r_[speed<=15,False]
 home=dist(x,y)[keep]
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

   step=pd.Series(ix[use]).groupby(block[use]).agg(lambda a:a.iloc[np.argmax(v[a.to_numpy()])]).to_numpy(int)
   assert np.array_equal(v[step],peaks.values)
   np.testing.assert_allclose(peaks.values,np.load('effort/series.npz')[dep])
   tt=t[step]
   gt=q.index.asi8/1e9
   minutes=np.unique(np.floor(t/60))
   rows=[]
   for km in [.5,1,2]:
    idx=np.flatnonzero(home<=km)
    for L,R in zip(idx[:-1],idx[1:]):
     start,end=gt[L],gt[R]
     if end-start<3600 or max(home[L:R+1])<5:continue
     gap=max(np.diff(gt[L:R+1]))/60
     cov=np.diff(np.searchsorted(minutes,[start//60,end//60+1]))[0]/(end//60-start//60+1)
     bounds=all(np.min(abs(t[max(0,i-1):i+1]-stamp))<=300 for stamp,i in zip([start,end],np.searchsorted(t,[start,end])))
     subset=peaks.to_numpy()[(tt>start)&(tt<end)]
     radius=min(q.iloc[L:R+1].max(),rmax[dep]-1e-9)
     rows.append([dep,km,L,(end-start)/3600,gap,cov,bounds,len(subset),radius,np.sort(subset)[-10] if len(subset)>=10 else 0])
   return rows
meta=pd.concat([pd.read_csv('bio/'+s+'_tracks.csv') for s in 'ac']).query('seconds==300')
rmax=dict(zip(meta.dep,meta.rmax+1e-9))
if __name__=='__main__':
 deps=np.load('effort/series.npz').files
 with ProcessPoolExecutor(4) as pool:
  rows=sum(pool.map(process,deps),[])
 d=pd.DataFrame(rows,columns='dep home startfix hours gap coverage bounds peaks radius ten'.split())
 d=d.merge(meta[['dep','species','year','stage','flagged','q95','rmax']],on='dep',validate='many_to_one')
 d['eligible']=d.bounds&(d.coverage>=.90)&(d.peaks>=1)
 d.to_csv('trips/segments.csv',index=False)
 for name,b in d.groupby(['home','species']):
  a=b[b.eligible&(b.gap<=60)]
  print(name,len(b),sum(b.gap<=60),len(a),a.dep.nunique(),a.hours.median(),a.peaks.median())
