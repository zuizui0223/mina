import sys,json
from pathlib import Path
import pandas as pd, numpy as np
root=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
meta=pd.read_csv(root/'deployment_audit.csv',dtype=str).set_index('deployment')
def dist(lat,lon,lat0,lon0):
 a=np.sin(np.deg2rad(lat-lat0)/2)**2+np.cos(np.deg2rad(lat))*np.cos(np.deg2rad(lat0))*np.sin(np.deg2rad(lon-lon0)/2)**2
 return 12742*np.arcsin(np.sqrt(np.clip(a,0,1)))
def runs(mask):
 d=np.diff(np.r_[False,mask,False].astype(int))
 return zip(np.flatnonzero(d==1),np.flatnonzero(d==-1)-1)
def cycles(t,z):
 # depth series sorted unique, contiguous shallow runs with >=10s
 breaks=np.r_[False,np.diff(t)>10]
 shallow=z<=2
 # split shallow runs at gaps, retain both sides by grouping continuous blocks
 results=[]
 for l,r in zip(np.r_[0,np.flatnonzero(breaks)],np.r_[np.flatnonzero(breaks),len(t)]):
  if r-l<3:continue
  ss=[(a+l,b+l) for a,b in runs(shallow[l:r]) if t[b+l]-t[a+l]>=10]
  for i in range(len(ss)-2):
   _,a=ss[i];b,c=ss[i+1];d,_=ss[i+2]
   if b<=a+1:continue
   if t[c]-t[b]>300:continue
   sub=z[a+1:b]
   if len(sub)==0 or np.max(sub)<=5:continue
   above=any(t[a+1+y]-t[a+1+x]>=10 for x,y in runs(sub>5))
   if not above:continue
   peak=a+1+int(np.argmax(sub)); results.append((t[a],t[b],t[peak],z[peak],t[c]-t[a]))
 return np.asarray(results,dtype=float).reshape(-1,5)
def secs(s):
 return s.astype('int64').to_numpy()//10**9
def nearest(t,x):
 if not len(t):return np.zeros(len(x),dtype=int),np.full(len(x),np.inf)
 j=np.searchsorted(t,x);lo=np.clip(j-1,0,len(t)-1);hi=np.clip(j,0,len(t)-1)
 k=np.where(abs(t[lo]-x)<=abs(t[hi]-x),lo,hi);return k,abs(t[k]-x)
def parse(d,t):
 return pd.to_datetime(str(d)+' '+str(t),errors='coerce',format='mixed')+pd.Timedelta(hours=3)
audit=[]; trips=[]; desc=[]
window=int(sys.argv[3]) if len(sys.argv)>3 else 30
mode=sys.argv[4] if len(sys.argv)>4 else 'strict5'
for file in sorted(root.glob('*.parquet')):
 print(file.name,flush=True)
 df=pd.read_parquet(file)
 for dep,g in df.groupby('deployment',sort=False):
  m=meta.loc[dep]; base={'deployment':dep,'season':m.Season,'species':m.Species,'island':m.Island,'tag':m.TagType}
  log={**base,'reason':'','anchors':0,'candidates':0,'coverage_pass':0,'depth_cycle_pass':0,'support_pass':0}
  audit.append(log)
  start,stop=parse(m.Date_Deployed,m.Local_Time_Deployed),parse(m.Date_Removed,m.Local_Time_Recovered)
  if pd.isna(start) or pd.isna(stop) or start>=stop:log['reason']='deployment_time_invalid';continue
  g=g.loc[g.ts.between(start,stop)]
  # median at duplicate timestamps within each channel; no GPS/depth cross-fill
  gps=g.loc[g.Latitude.between(-90,90)&g.Longitude.between(-180,180),['ts','Latitude','Longitude']].groupby('ts',sort=True).median().reset_index()
  dz=g.loc[g.Depth_m.notna(),['ts','Depth_m']].groupby('ts',sort=True).median().reset_index()
  if len(gps)<3 or len(dz)<3:log['reason']='missing_channel';continue
  T=secs(gps.ts);Zt=secs(dz.ts);Z=dz.Depth_m.to_numpy();lat=gps.Latitude.to_numpy();lon=gps.Longitude.to_numpy()
  if mode=='r8':
   v=dist(lat[1:],lon[1:],lat[:-1],lon[:-1])*1000/np.diff(T)
   good=np.r_[False,v<=15]|np.r_[v<=15,False]
   T,lat,lon=T[good],lat[good],lon[good]
  else:
   for _ in range(3):
    v=dist(lat[1:],lon[1:],lat[:-1],lon[:-1])*1000/np.diff(T)
    mask=np.r_[False,(v[:-1]>5)&(v[1:]>5)&(dist(lat[2:],lon[2:],lat[:-2],lon[:-2])*1000/(T[2:]-T[:-2])<=5),False]
    if not mask.any():break
    T,lat,lon=T[~mask],lat[~mask],lon[~mask]
  if len(T)<3:log['reason']='gps_screen';continue
  if T[0]-int(start.timestamp())>window*60 or int(stop.timestamp())-T[-1]>window*60 or dist(lat[-1],lon[-1],lat[0],lon[0])>1:log['reason']='anchor_missing_or_disagree';continue
  log['anchors']=1
  rad=dist(lat,lon,lat[0],lon[0])
  C=cycles(Zt,Z)
  if len(C):
   j,gap=nearest(T,C[:,2]); C=C[(gap<=300)&(rad[j]>2)&(rad[j]<=100)]
  if len(C):
   b=np.floor(C[:,3]/10)
   bins=np.array([(np.median(C[b==k,3]),np.median(C[b==k,4])) for k in sorted(set(b)) if sum(b==k)>=10]).reshape(-1,2)
  else:bins=np.empty((0,2))
  log.update(cycles=len(C),depth_bins=len(bins))
  desc.append({**base,'n_cycles':len(C),'median_peak_m':float(np.median(C[:,3])) if len(C) else np.nan,'p95_peak_m':float(np.quantile(C[:,3],.95)) if len(C) else np.nan})
  ret=np.flatnonzero(rad<=1)
  for a,b in zip(ret[:-1],ret[1:]):
   if b<=a+1 or T[b]-T[a]<3600 or max(rad[a:b+1])<5:continue
   log['candidates']+=1
   row={**base,'trip_start_utc':str(pd.to_datetime(T[a],unit='s')),'duration_h':(T[b]-T[a])/3600,'status':'','n_cycles':0}
   trips.append(row)
   dt=np.diff(T[a:b+1]);v=dist(lat[a+1:b+1],lon[a+1:b+1],lat[a:b],lon[a:b])*1000/dt
   if max(dt)>3600 or (mode!='r8' and max(v)>5):row['status']='gps_both' if max(dt)>3600 and max(v)>5 and mode!='r8' else ('gps_gap' if max(dt)>3600 else 'gps_jump');continue
   ia,ib=np.searchsorted(Zt,[T[a],T[b]])
   tt=Zt[ia:ib]; nmin=len(np.unique(tt//60)); required=(T[b]-T[a])/60
   if len(tt)==0 or tt[0]-T[a]>300 or T[b]-tt[-1]>300 or nmin/required<.9:row['status']='depth_coverage';continue
   log['coverage_pass']+=1
   K=C[(C[:,0]>=T[a])&(C[:,0]+C[:,4]<=T[b])] if len(C) else C
   row['n_cycles']=len(K)
   Rseries=dist(lat[a:b+1],lon[a:b+1],lat[a],lon[a]);R=float(max(Rseries))
   row['R_km']=R
   if len(K)<10:row['status']='fewer_than_10_cycles';continue
   H=float(np.sort(K[:,3])[-10]);row['H_m']=H;log['depth_cycle_pass']+=1
   if R>80 or H>80:row['status']='outside_80_bound';continue
   if len(bins)<2 or H<bins[0,0] or 1.25*H>bins[-1,0]:row['status']='depth_curve_support';continue
   D=10*(np.interp(1.25*H,bins[:,0],bins[:,1])-np.interp(H,bins[:,0],bins[:,1]))/60
   split=int(np.argmax(Rseries)); dr=np.diff(Rseries)*1000/dt
   vout=dr[:split][(dr[:split]>0)&(dt[:split]<=600)&(v[:split]<=(15 if mode=='r8' else 5))]
   vin=-dr[split:][(dr[split:]<0)&(dt[split:]<=600)&(v[split:]<=(15 if mode=='r8' else 5))]
   if len(vout)<3 or len(vin)<3:row['status']='radial_speed_support';continue
   L=.25*R*1000*(1/np.median(vout)+1/np.median(vin))/60
   if not (np.isfinite(D) and np.isfinite(L) and D>0 and L>0):row['status']='nonpositive_cost';continue
   row.update(status='paired',extra_depth_10_min=D,extra_depth_all_min=D*len(K)/10,extra_radius_min=L,ratio_radius_depth10=L/D,ratio_radius_depthall=L/(D*len(K)/10))
   log['support_pass']+=1
  log['reason']='processed'
 del df
a=pd.DataFrame(audit);t=pd.DataFrame(trips);d=pd.DataFrame(desc)
a.to_csv(out/'timing_deployment_gate.csv',index=False);t.to_csv(out/'trip_scores.csv',index=False);d.to_csv(out/'depth_descriptives.csv',index=False)
print(a.groupby(['species','reason']).size());print(t.groupby(['species','status']).size())
p=t[t.status=='paired']
metrics=['R_km','H_m','extra_depth_10_min','extra_depth_all_min','extra_radius_min','ratio_radius_depth10','ratio_radius_depthall']
if len(p):
 q=p.groupby(['species','season','island','deployment'])[metrics].median().reset_index()
 print('PAIRED',p.groupby(['species','season']).size());print(q.groupby('species')[metrics].median());print('DEPLOYMENTS',q.groupby('species').size())
 q.to_csv(out/'paired_deployment_medians.csv',index=False)
