from pathlib import Path
import pandas as pd,numpy as np,zipfile,re,sys
def dist(a,b,x=-60.7309,y=-45.5863):
 r=np.radians
 return 12742*np.arcsin(np.sqrt(np.sin(r(a-x)/2)**2+np.cos(r(a))*np.cos(r(x))*np.sin(r(b-y)/2)**2))
def files(z):
 return {re.sub('[^A-Z0-9]','',Path(k).stem.upper()[:-4]):k for k in z.namelist() if re.match('SI[ACG][0-9]',Path(k).name) and k.lower().endswith(('_tdr.csv','_gps.csv'))}
def read(z,k):
 a=pd.read_csv(z.open(k),usecols=[0,1,2]);a.index=pd.to_datetime(a.iloc[:,0],format='mixed',errors='coerce')
 return a.loc[a.index.notna(),a.columns[1:]].apply(pd.to_numeric,errors='coerce').sort_index().loc[lambda w:~w.index.duplicated()]
def run(n):
 g,t=[zipfile.ZipFile('raw/'+n+v+'.zip') for v in ['gps','tdr']]
 G,T=files(g),files(t)
 meta=pd.read_csv(g.open(next(k for k in g.namelist() if 'metadata' in k.lower())),encoding_errors='replace').set_index('Dep_ID')
 out=[]
 print(n,len(G),len(T),len(G.keys()&T.keys()),list(G.keys()-T.keys())[:6],flush=True)
 for key in sorted(G.keys()&T.keys()):
  dep=Path(G[key]).name.split('_')[0]
  m=meta.loc[dep];w=pd.to_numeric(m.filter(regex='Weight'),errors='coerce').tolist() or [np.nan]*2
  a=read(g,G[key]).dropna()
  a=a[a.iloc[:,0].between(-90,-45)&a.iloc[:,1].abs().le(180)]
  x,y=a.to_numpy().T
  if not len(x) or dist(x[0],y[0])>10:print('anchor',dep);continue
  speed=dist(x[1:],y[1:],x[:-1],y[:-1])*1000/np.diff(a.index.asi8/1e9)
  q=pd.Series(dist(x,y,x[0],y[0]),index=a.index)[np.r_[False,speed<=15]|np.r_[speed<=15,False]]
  if len(q)<2:continue
  p=read(t,T[key]).iloc[:,0].dropna()
  bad=(p<=-9)|(p>=230)|(p.diff().abs()>8*p.index.to_series().diff().dt.total_seconds())
  rawbad=bad.sum()
  p=p[~bad.astype(float).rolling('121s',center=True).max().astype(bool)]
  if p.empty:continue
  base=p.resample('min').min().rolling(61,center=True,min_periods=1).median()
  d=p-base.reindex(p.index,method='ffill').to_numpy()
  d=d[(d>5)&(d.index>=q.index.min())&(d.index<=q.index.max())]
  for sec in [300,120]:
   j=q.index.get_indexer(d.index,method='nearest',tolerance=pd.Timedelta(seconds=sec))
   b=pd.DataFrame(dict(depth=d,radius=q.to_numpy()[j]))
   b=b[(j>=0)&(b.radius>2)]
   if b.empty:print('empty',dep,sec);continue
   start=a.index[0];bins=b.index.floor('10min')
   h=b.groupby(bins).radius.median().sort_values();l=len(h)//2
   row=dict(flagged=int(rawbad),dep=dep,species=dep[:3],year=start.year-int(start.month<7),stage=m.filter(regex='Stage').iloc[0],seconds=sec,initial=w[0],final=w[1],hours=(a.index[-1]-start).total_seconds()/3600,n=len(b),bins=len(h),q95=b.depth.quantile(.95),maximum=b.depth.max(),rmax=b.radius.max(),deep50=((b.depth>50)&(b.radius<=50)).any(),deep100=((b.depth>50)&(b.radius<=100)).any())
   for radius in [50,100]:
    subset=b[b.radius<=radius]
    row['share'+str(radius)]=(subset.depth>50).mean()
    row['minutes'+str(radius)]=subset[subset.depth>50].index.floor('min').nunique()
   if l>=6:
    for name,s in [('near',h.iloc[:l]),('far',h.iloc[-l:])]:
     row[name+'km']=s.median();row[name]=b.depth[bins.isin(s.index)].quantile(.95)
    if row['farkm']-row['nearkm']>=5:row['difference']=row['far']-row['near']
   out.append(row)
 pd.DataFrame(out).to_csv('bio/'+(n or 'a')+'_tracks.csv',index=False)
if __name__=='__main__':
 for n in sys.argv[1:]:run('' if n=='a' else n)
