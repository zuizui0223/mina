"""Offline or hash-checked online replay, Palmer 2020. See design.md."""
import argparse, hashlib, json, subprocess
from pathlib import Path
import numpy as np
import pandas as pd
import netCDF4
SOURCES={
 'krill.csv':('6YNZ87mholJX8K/949922_v1_ek80krill.csv','18a1baaa95776638850605c5ec718acc18fd2948e7c55839b5cead2953598c36'),
 'acrobat.nc':('OJR8PoXIDZAPq/swarm2020_acrobat.nc','3ebe4fa73eb1935fe6aca6d034bf684d9848c0fda03a79f6034e0d1ad4426cc7')}
def obtain(root,offline):
 root.mkdir(parents=True,exist_ok=True)
 for name,(path,digest) in SOURCES.items():
  dest=root/name
  if not dest.exists() and not offline:
   tmp=dest.with_suffix('.partial')
   subprocess.run(['curl','--proto','=https','--proto-redir','=https','-fLsS','--retry','3','--max-time','180','https://datadocs.bco-dmo.org/file/'+path,'-o',str(tmp)],check=True)
   if hashlib.sha256(tmp.read_bytes()).hexdigest()!=digest:raise ValueError('Downloaded source hash mismatch: '+name)
   tmp.replace(dest)
  if hashlib.sha256(dest.read_bytes()).hexdigest()!=digest:raise ValueError('Source hash mismatch: '+name)
def distance(a,b,x,y):
 r=np.radians
 return 12742.0176*np.arcsin(np.sqrt(np.sin(r(a-x)/2)**2+np.cos(r(a))*np.cos(r(x))*np.sin(r(b-y)/2)**2))
def classify(values,ref,shallow,deep):
 hit=(np.abs(values-ref)<=[.25,.10]).all(axis=1)
 return hit&deep if not hit[shallow].any() else np.zeros(len(values),bool)
def run(root,out):
 out.mkdir(exist_ok=True,parents=True)
 raw=pd.read_csv(root/'krill.csv')
 k=raw.drop_duplicates()
 k=k[k.Lat_M.between(-65,-64.7)&k.Lon_M.between(-64.5,-63.6)&k.NASC.ge(0)&k.Depth_mean.between(5,50)].copy()
 with netCDF4.Dataset(root/'acrobat.nc') as d:
  def read(name):return np.ma.filled(d[name][:],np.nan)
  ts=pd.to_datetime([b''.join(row).decode() for row in d['mtime_readable'][:].T],format='%d-%b-%Y %H:%M:%S',utc=True)
  lat,lon=read('Latitude'),read('Longitude')
  T,S=read('Temperature'),read('Salinity')
 if T.shape!=(4894,66) or len(raw)!=4529:raise ValueError('Unexpected input schema')
 valid=(lat>=-65)&(lat<=-64.7)&(lon>=-64.5)&(lon<=-63.6)
 usable=(T>=-2.5)&(T<=10)&(S>=25)&(S<=36)
 values=np.stack([T,S],axis=2);values[~usable]=np.nan
 day=np.asarray(ts.strftime('%Y-%m-%d'));sec=ts.as_unit('s').asi8
 matched={}
 for row in k.itertuples():
  t=pd.Timestamp(row.iso8601,tz='UTC')
  dt=np.abs(sec-int(t.timestamp()))
  j=np.flatnonzero(valid&(dt<=900)&(day==t.strftime('%Y-%m-%d')))
  if not len(j):continue
  ds=distance(row.Lat_M,row.Lon_M,lat[j],lon[j])
  i=np.lexsort((j,dt[j],ds))[0]
  if ds[i]<=1:matched.setdefault(j[i],[]).append(row.Depth_mean)
 rows=[];counts=[]
 for offset in [0,-1,1]:
  pressure=np.arange(66)+offset
  top=(pressure>=5)&(pressure<=30);lower=(pressure>30)&(pressure<=50)
  ix=30-offset;records={}
  for j,depths in matched.items():
   if min(usable[j,top].mean(),usable[j,lower].mean())<.90:continue
   dt=sec[j]-sec
   cand=np.flatnonzero(valid&(dt>0)&(dt<=14*86400)&(day!=day[j])&usable[:,ix])
   if not len(cand):continue
   ds=distance(lat[j],lon[j],lat[cand],lon[cand])
   i=np.lexsort((cand,dt[cand],ds))[0]
   if ds[i]>2:continue
   hit=classify(values[j],values[cand[i],ix],top,lower)
   p=pressure[hit]
   x=np.sin(np.radians(lat[j]))**2
   z=(((-1.82e-15*p+2.279e-10)*p-2.2512e-5)*p+9.72659)*p/(9.780318*(1+5.2788e-3*x+2.36e-5*x*x)+1.092e-6*p)
   records.setdefault(day[j],[]).append((np.array(depths),z))
  for date,groups in sorted(records.items()):
   eligible=[(a,z) for a,z in groups if len(z)]
   counts.append([offset,date,len(groups),sum(len(a) for a,z in groups),len(eligible),sum(len(a) for a,z in eligible)])
   if not eligible:continue
   pools=[np.concatenate([a for a,z in subset]) for subset in (groups,eligible)]
   for width in [5,2,10]:
    vals=[]
    for a,z in eligible:
     vals.append([100*(np.abs(pool[:,None]-z).min(axis=1)<=width).mean() for pool in [a,*pools]])
    rows.append([offset,date,width,*np.mean(vals,axis=0)])
 support=pd.DataFrame(counts,columns='offset date profiles detections deeper_profiles deeper_detections'.split())
 daily=pd.DataFrame(rows,columns='offset date width observed expected conditional'.split())
 if daily.empty:raise ValueError('No eligible dates')
 daily['difference']=daily.observed-daily.expected
 summary=daily.groupby(['offset','width']).mean(numeric_only=True).reset_index()
 daily.to_csv(out/'daily.csv',index=False)
 support.to_csv(out/'support.csv',index=False)
 summary.to_csv(out/'summary.csv',index=False)
 primary=daily.query('offset==0 and width==5')
 n=len(primary)
 if n<2:raise ValueError('Insufficient support')
 loo=(primary.difference.sum()-primary.difference)/(n-1)
 stats=dict(filtered=len(k),matched=sum(map(len,matched.values())),dates=n,positive_dates=int((primary.difference>0).sum()),loo_min=float(loo.min()),loo_max=float(loo.max()),**{c:float(primary[c].mean()) for c in ['observed','expected','conditional','difference']},**{c:int(v) for c,v in support.query('offset==0').sum(numeric_only=True).items() if c!='offset'})
 counts=support.query('offset==0')[['date','deeper_profiles','deeper_detections']]
 diag=primary.merge(counts,on='date',validate='one_to_one')
 diag['omission_difference']=(diag.difference.sum()-diag.difference)/(n-1)
 diag.to_csv(out/'influence.csv',index=False)
 stats['days_multiple_profiles']=int((diag.deeper_profiles>=2).sum())
 stats['difference_multiple_profiles']=float(diag.loc[diag.deeper_profiles>=2,'difference'].mean())
 stats['max_daily_deeper_count']=int(diag.deeper_detections.max())
 (out/'result.json').write_text(json.dumps(stats,indent=2)+'\n')
 print(json.dumps(stats,indent=2))
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 ap.add_argument('--inputs',type=Path,default=Path('inputs'))
 ap.add_argument('--output',type=Path,default=Path('results'))
 ap.add_argument('--offline',action='store_true')
 args=ap.parse_args()
 obtain(args.inputs,args.offline);run(args.inputs,args.output)
