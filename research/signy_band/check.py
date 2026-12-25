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
 if not len(x) or dist(x[0],y[0])>10:return None
 speed=dist(x[1:],y[1:],x[:-1],y[:-1])*1000/np.diff(a.index.asi8/1e9)
 q=pd.Series(dist(x,y,x[0],y[0]),index=a.index)[np.r_[False,speed<=15]|np.r_[speed<=15,False]]
 if len(q)<2:return None
 p=series('tdr').iloc[:,0].dropna()
 bad=(p<=-9)|(p>=230)|(p.diff().abs()>8*p.index.to_series().diff().dt.total_seconds())
 p=p[~bad.astype(float).rolling('121s',center=True).max().astype(bool)]
 if p.empty:return None
 base=p.resample('min').min().rolling(61,center=True,min_periods=1).median()
 d=p-base.reindex(p.index,method='ffill').to_numpy()
 # Count only complete excursions bounded on both sides by <=5 dbar.
 t=d.index.asi8/1e9;v=d.values
 edges=np.flatnonzero(v<=5)
 lo=edges[:-1];hi=edges[1:]
 gaps=np.r_[0,np.cumsum(np.diff(t)>10)]
 good=(hi-lo>1)&(t[hi]-t[lo]>=10)&(gaps[hi]==gaps[lo])&(t[lo]>=q.index.asi8[0]/1e9)&(t[hi]<=q.index.asi8[-1]/1e9)
 ix=np.array([i+1+np.argmax(v[i+1:j]) for i,j in zip(lo[good],hi[good])],dtype=int)

 # Eligibility from B.8 tracks.py, before applying the repeated-dive screen.
 u=d[(d>5)&(d.index>=q.index.min())&(d.index<=q.index.max())]
 loc=q.index.get_indexer(u.index,method='nearest',tolerance=pd.Timedelta(seconds=300))
 if not ((loc>=0)&(q.to_numpy()[loc]>2)).any():return None
 shallow=v<=2
 starts=np.flatnonzero(shallow & ~np.r_[False,shallow[:-1]])
 ends=np.flatnonzero(shallow & ~np.r_[shallow[1:],False])
 br=starts[(t[ends]-t[starts]>=10)&(gaps[ends]==gaps[starts])]
 block=np.searchsorted(br,ix)
 valid=(block>0)&(block<len(br))
 out=[]
 for sec in [300,120]:
  j=q.index.get_indexer(d.index[ix],method='nearest',tolerance=pd.Timedelta(seconds=sec))
  r=q.to_numpy()[j]
  for radius in [25,50,100]:
   use=valid&(j>=0)&(r>2)&(r<=radius)
   peak=pd.Series(v[ix][use]).groupby(block[use]).max().to_numpy()
   # Pressure to depth at the Signy reference latitude, UNESCO conversion.
   X=np.sin(np.deg2rad(-60.7309))**2
   z=((((-1.82e-15*peak+2.279e-10)*peak-2.2512e-5)*peak+9.72659)*peak)/(9.780318*(1+(5.2788e-3+2.36e-5*X)*X)+1.092e-6*peak)
   out.append(dict(species=dep[:3],sec=sec,radius=radius,events=len(peak),
                   previous=(peak>50).sum(),reach40=(z>=40).sum(),
                   band=((z>=40)&(z<50)).sum(),reach50=(z>=50).sum(),
                   inner=((z>=41)&(z<49)).sum()))
 return out

if __name__=='__main__':
 deps=sorted({k.split('_')[0] for k in hashes if k.endswith('_GPS.csv') and k.startswith(('SIA','SIC','SIG'))})
 assert len(deps)==161,len(deps)
 with ProcessPoolExecutor(3) as pool:
  df=pd.DataFrame([row for result in pool.map(process,deps) if result for row in result])
 assert len(df)==900,len(df)
 assert (df.reach40==df.band+df.reach50).all()
 df['share']=df.band/df.events.replace(0,np.nan)
 rows=[]
 for (sec,radius),part in df.groupby(['sec','radius']):
  for species,g in list(part.groupby('species'))+[('All',part)]:
   metrics={k:int((g[k]>=10).sum()) for k in ['previous','reach40','band','reach50','inner']}
   rows.append(dict(sec=sec,radius=radius,species=species,n=len(g),**metrics,
                any_band=int((g.band>0).sum()),twenty_band=int((g.band>=20).sum()),
                median_band=g.band.median(),median_share=g.share.median(),with_events=g.share.count()))
 table=pd.DataFrame(rows)
 print(table.to_string(index=False),flush=True)
 main=table.query("sec==300 and radius==50").set_index('species')
 assert main.n.to_dict()=={'SIA':34,'SIC':105,'SIG':11,'All':150}
 assert main.previous.to_dict()=={'SIA':24,'SIC':89,'SIG':11,'All':124}
 assert list(table.query("sec==300 and species=='All'").previous)==[114,124,132]
 table.to_csv('band.csv',index=False)
