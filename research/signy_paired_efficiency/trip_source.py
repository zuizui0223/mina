from pathlib import Path
import numpy as np,pandas as pd,sys,zipfile,hashlib,io,json
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,'bio')
from tracks import read,dist
hashes=pd.read_csv('bio/sources.csv').set_index('source').sha256.to_dict()
METRICS=['travel','cycle','bottom','surface']
def series(dep,kind):
 n={'A':'','C':'c','G':'g'}[dep[2]]
 name,=[k for k in hashes if k.startswith(dep+'_') and k.endswith('_'+kind.upper()+'.csv')]
 if n=='c' and kind=='tdr':data=(Path('raw/sic')/name).read_bytes()
 else:
  with zipfile.ZipFile('raw/'+n+kind+'.zip') as z:data=z.read(next(k for k in z.namelist() if k.endswith('/'+name)))
 assert hashlib.sha256(data).hexdigest()==hashes[name]
 class Source:
  def open(self,k):return io.BytesIO(data)
 return read(Source(),name)

def depth(p):
 X=np.sin(np.deg2rad(-60.7309))**2
 return ((((-1.82e-15*p+2.279e-10)*p-2.2512e-5)*p+9.72659)*p)/(9.780318*(1+(5.2788e-3+2.36e-5*X)*X)+1.092e-6*p)

def cycles(t,v):
 edges=np.flatnonzero(v<=5)
 lo,hi=edges[:-1],edges[1:]
 gaps=np.r_[0,np.cumsum(np.diff(t)>10)]
 good=(hi-lo>1)&(t[hi]-t[lo]>=10)&(gaps[hi]==gaps[lo])
 lo,hi=lo[good],hi[good]
 ix=np.array([i+1+np.argmax(v[i+1:j]) for i,j in zip(lo,hi)],dtype=int)
 shallow=v<=2
 starts=np.flatnonzero(shallow & ~np.r_[False,shallow[:-1]])
 ends=np.flatnonzero(shallow & ~np.r_[shallow[1:],False])
 br=starts[(t[ends]-t[starts]>=10)&(gaps[ends]==gaps[starts])]
 block=np.searchsorted(br,ix)
 ok=(block>0)&(block<len(br))
 df=pd.DataFrame({'lo':lo[ok],'hi':hi[ok],'peak':ix[ok],'block':block[ok]})
 rows=[]
 for k,g in df.groupby('block'):
  i,j=int(g.lo.min()),int(g.hi.max())
  h=int(g.peak.iloc[np.argmax(v[g.peak.to_numpy()])])
  if gaps[j]!=gaps[i]:continue
  z=depth(v[i:j+1]);tt=t[i:j+1];cut=.9*depth(v[h])
  near=np.flatnonzero(z>=cut)
  if not len(near):continue
  travel=tt[near[0]]-tt[0]+tt[-1]-tt[near[-1]]
  bottom=np.diff(tt)[(z[:-1]+z[1:])/2>=cut].sum()
  rows.append((k,i,j,t[i],t[j],t[h],depth(v[h]),travel,bottom))
 d=pd.DataFrame(rows,columns='block i j onset end peak depth travel bottom'.split())
 if len(d)<2:return pd.DataFrame(columns=['peak','depth','travel','cycle','bottom','surface'])
 d['cycle']=d.onset.shift(-1)-d.onset
 d['surface']=d.onset.shift(-1)-d.end
 next_i=d.i.shift(-1).fillna(0).to_numpy(int)
 return d[(d.block.shift(-1)==d.block+1)&(gaps[d.j.to_numpy(int)]==gaps[next_i])&d.surface.ge(0)].copy()

def curve(d):
 b=d.assign(bin=(d.depth//10).astype(int)).groupby('bin')
 return b[['depth',*METRICS]].median().loc[b.size()>=10]
def predict(c,z):
 z=np.asarray(z,float);out=np.full((len(z),len(METRICS)),np.nan)
 xx=c.depth.to_numpy(); yy=c[METRICS].to_numpy()
 for i in range(len(xx)-1):
  if c.index[i+1]-c.index[i]!=1:continue
  take=(z>=xx[i])&(z<=xx[i+1])
  if take.any():
   f=(z[take]-xx[i])/(xx[i+1]-xx[i])
   out[take]=yy[i]+f[:,None]*(yy[i+1]-yy[i])
 return out

def changes(c,base,target):
 return predict(c,target)-predict(c,base)

def process(dep):
 a=series(dep,'gps').dropna()
 a=a[a.iloc[:,0].between(-90,-45)&a.iloc[:,1].abs().le(180)]
 x,y=a.to_numpy().T
 if len(a)<2 or dist(x[0],y[0])>10:return [],[],[]
 at=a.index.asi8/1e9
 vraw=dist(x[1:],y[1:],x[:-1],y[:-1])*1000/np.diff(at)
 keep=np.r_[False,vraw<=15]|np.r_[vraw<=15,False]
 gt=at[keep];x0,y0=x[0],y[0];x,y=x[keep],y[keep]
 if len(gt)<2:return [],[],[]
 home=dist(x,y);rad=dist(x,y,x0,y0)
 q=pd.Series(rad,index=a.index[keep])
 p=series(dep,'tdr').iloc[:,0].dropna()
 bad=(p<=-9)|(p>=230)|(p.diff().abs()>8*p.index.to_series().diff().dt.total_seconds())
 p=p[~bad.astype(float).rolling('121s',center=True).max().astype(bool)]
 if p.empty:return [],[],[]
 base=p.resample('min').min().rolling(61,center=True,min_periods=1).median()
 d=p-base.reindex(p.index,method='ffill').to_numpy()
 t=d.index.asi8/1e9
 cy=cycles(t,d.to_numpy())
 if cy.empty:return [],[],[]
 # nearest peak GPS, matching a common timezone shift preserves distances and time differences.
 idx=q.index.get_indexer(pd.to_datetime(cy.peak,unit='s'),method='nearest',tolerance=pd.Timedelta(seconds=300))
 cy=cy.assign(r=rad[idx],lag=np.abs(gt[idx]-cy.peak.to_numpy()))
 cy=cy[(idx>=0)&cy.r.gt(2)&cy.r.le(100)]
 if cy.empty:return [],[],[]
 year=a.index[0].year-int(a.index[0].month<7)
 meta={'dep':dep,'species':dep[:3],'season':int(year)}
 dep_rows=[];trip_rows=[];support=[]
 for label,surf,lag,gap in [('primary',300,300,10),('surface120',120,300,10),('surface600',600,300,10),('gps120',300,120,10),('gap5',300,300,5),('gap20',300,300,20)]:
  valid=cy[(cy.surface<=surf)&(cy.lag<=lag)]
  c=curve(valid)
  for mode in ['plus25','plus20']:
   bas=valid.depth.to_numpy()
   target=bas*1.25 if mode=='plus25' else bas+20
   delta=changes(c,bas,target); ok=np.isfinite(delta).all(axis=1)
   if ok.any():
    dep_rows.append({**meta,'case':label,'change':mode,'cycles':len(valid),'supported':int(ok.sum()),'baseline_m':float(np.median(bas[ok])),'target_m':float(np.median(target[ok])),**dict(zip(METRICS,np.median(delta[ok],axis=0)))})
  minutes=np.unique(np.floor(t/60))
  near=np.flatnonzero(home<=1)
  for L,R in zip(near[:-1],near[1:]):
   st,en=gt[L],gt[R]
   if en-st<3600 or home[L:R+1].max()<5:continue
   if np.diff(gt[L:R+1]).max()>3600:continue
   cov=np.diff(np.searchsorted(minutes,[st//60,en//60+1]))[0]/(en//60-st//60+1)
   bounds=all(np.min(abs(t[max(0,i-1):min(len(t),i+1)]-stamp))<=300 for stamp,i in zip([st,en],np.searchsorted(t,[st,en])))
   if cov<.90 or not bounds:continue
   vv=valid[(valid.onset>=st)&(valid.onset+valid.cycle<=en)]
   if len(vv)<10:continue
   radius=float(rad[L:R+1].max());dep10=float(np.sort(vv.depth)[-10])
   if radius>80 or dep10>80:continue
   sup={**meta,'case':label,'trip':int(L),'radius':radius,'depth':dep10,'cycles':len(vv)}
   delta=changes(c,[dep10],[dep10*1.25])[0]
   if not np.isfinite(delta).all():
    support.append({**sup,'status':'depth_unsupported'});continue
   peak=L+int(np.argmax(rad[L:R+1]))
   dt=np.diff(gt[L:R+1]);dr=np.diff(rad[L:R+1])*1000
   sp=dist(x[L:R],y[L:R],x[L+1:R+1],y[L+1:R+1])*1000/dt
   use=(dt>0)&(dt<=gap*60)&(sp<=15)
   outbound=use&(np.arange(L,R)<peak)&(dr>0)
   inbound=use&(np.arange(L,R)>=peak)&(dr<0)
   if min(outbound.sum(),inbound.sum())<3:
    support.append({**sup,'status':'speed_unsupported'});continue
   speed_out=np.median(dr[outbound]/dt[outbound]);speed_in=np.median(-dr[inbound]/dt[inbound])
   # Alternative median path speed on the same segments.
   time_rad=.25*radius*1000*(1/speed_out+1/speed_in)
   time_path=.25*radius*1000*(1/np.median(sp[outbound])+1/np.median(sp[inbound]))
   support.append({**sup,'status':'paired'})
   for name,N in [('1',1),('10',10),('25pct',int(np.ceil(len(vv)*.25))),('50pct',int(np.ceil(len(vv)*.5))),('100pct',len(vv))]:
    trip_rows.append({**sup,'N':name,'n_adjust':N,'time_radius':time_rad,'time_radius_path':time_path,'speed_out':speed_out,'speed_in':speed_in,**{k:float(v*N) for k,v in zip(METRICS,delta)}})
 return dep_rows,trip_rows,support

def summary(d,fields,groups):
 out=[]
 for labels,g in d.groupby(groups):
  if not isinstance(labels,tuple):labels=(labels,)
  z=g.groupby(['dep','season'])[fields].median().reset_index()
  rec=dict(zip(groups,labels));rec.update(rows=len(g),deployments=len(z),seasons=z.season.nunique())
  for k in fields:
   v=z[k].dropna().to_numpy()
   rec[k+'_median']=float(np.median(v)) if len(v) else None
   rec[k+'_q25']=float(np.quantile(v,.25)) if len(v) else None
   rec[k+'_q75']=float(np.quantile(v,.75)) if len(v) else None
   if len(v)>=6 and z.loc[z[k].notna(),'season'].nunique()>=2:
    rng=np.random.default_rng(20261220)
    draws=[]
    for _,s in z.dropna(subset=[k]).groupby('season'):
     x=s[k].to_numpy();draws.append(x[rng.integers(len(x),size=(9999,len(x)))])
    rec[k+'_ci95']=np.quantile(np.median(np.concatenate(draws,axis=1),axis=1),[.025,.975]).tolist()
  out.append(rec)
 return out

def main():
 deps=sorted({k.split('_')[0] for k in hashes if k.endswith('_GPS.csv') and k.startswith(('SIA','SIC','SIG'))})
 assert len(deps)==161
 a=[];b=[];c=[]
 with ProcessPoolExecutor(4) as pool:
  for i,(x,y,z) in enumerate(pool.map(process,deps)):
   a.extend(x);b.extend(y);c.extend(z)
   if (i+1)%20==0:print('Processed',i+1,flush=True)
 d=pd.DataFrame(a);t=pd.DataFrame(b);s=pd.DataFrame(c)
 out={'input_deployments':len(deps),'dive':summary(d,['cycles','supported','baseline_m','target_m']+METRICS,['case','species','change']) if len(d) else [],
      'trip_support':s.groupby(['case','species','status']).agg(trips=('dep','size'),deployments=('dep','nunique')).reset_index().to_dict('records') if len(s) else [],
      'trip':[]}
 if len(t):
  t['travel_break_even']=t.travel.where(t.travel>0)/t.time_radius
  t['cycle_break_even']=t.cycle.where(t.cycle>0)/t.time_radius
  t['cycle_break_even_path']=t.cycle.where(t.cycle>0)/t.time_radius_path
  t['cycle_nonpositive']=(t.cycle<=0).astype(float)
  out['trip']=summary(t,['radius','depth','cycles','n_adjust','speed_out','speed_in','time_radius','time_radius_path','travel','cycle','bottom','surface','travel_break_even','cycle_break_even','cycle_break_even_path','cycle_nonpositive'],['case','species','N'])
 Path('time_results.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
 print('TIME_RESULT_PRIMARY')
 print(json.dumps({k:[v for v in rows if v.get('case')=='primary'] if isinstance(rows,list) else rows for k,rows in out.items()},indent=2,allow_nan=False))
if __name__=='__main__':main()
