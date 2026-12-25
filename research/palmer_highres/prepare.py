import pandas as pd,numpy as np,json,sys
from pathlib import Path
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
m=pd.read_csv(root/'audit/deployment_audit.csv',dtype=str).set_index('deployment')
gate=pd.read_csv(root/'timing_final_r8/timing_deployment_gate.csv')
eligible=gate[gate.anchors==1].set_index('deployment')
t=pd.read_csv(root/'timing_final_r8/trip_scores.csv').query("status=='paired'").copy()
assert len(t)==22 and t.deployment.nunique()==19
sites=sorted(t.island.unique()); ids=set(eligible[eligible.island.isin(sites)].index)
def dist(lat,lon,lat0,lon0):
 a=np.sin(np.deg2rad(lat-lat0)/2)**2+np.cos(np.deg2rad(lat))*np.cos(np.deg2rad(lat0))*np.sin(np.deg2rad(lon-lon0)/2)**2
 return 12742*np.arcsin(np.sqrt(np.clip(a,0,1)))
anchors=[]
for file in sorted((root/'audit').glob('*.parquet')):
 df=pd.read_parquet(file,columns=['deployment','ts','Latitude','Longitude'])
 df=df.loc[df.deployment.isin(ids)&df.Latitude.between(-90,90)&df.Longitude.between(-180,180)]
 for dep,g in df.groupby('deployment'):
  q=m.loc[dep]
  start=pd.to_datetime(q.Date_Deployed+' '+q.Local_Time_Deployed,format='mixed')+pd.Timedelta(hours=3)
  stop=pd.to_datetime(q.Date_Removed+' '+q.Local_Time_Recovered,format='mixed')+pd.Timedelta(hours=3)
  gp=g[g.ts.between(start,stop)].groupby('ts',sort=True)[['Latitude','Longitude']].median().reset_index()
  tt=gp.ts.astype('int64').to_numpy()//10**9
  lat=gp.Latitude.to_numpy(); lon=gp.Longitude.to_numpy()
  v=dist(lat[1:],lon[1:],lat[:-1],lon[:-1])*1000/np.diff(tt)
  keep=np.r_[False,v<=15]|np.r_[v<=15,False]
  tt,lat,lon=tt[keep],lat[keep],lon[keep]
  assert tt[0]-int(start.timestamp())<=1800 and int(stop.timestamp())-tt[-1]<=1800 and dist(lat[-1],lon[-1],lat[0],lon[0])<=1
  anchors.append((dep,q.Island,lat[0],lon[0]))
a=pd.DataFrame(anchors,columns=['deployment','island','lat','lon'])
assert set(a.deployment)==ids
summary={}
for s,g in a.groupby('island'):
 lat,lon=round(g.lat.median(),3),round(g.lon.median(),3)
 d=dist(g.lat,g.lon,lat,lon)
 summary[s]={'lat':lat,'lon':lon,'anchors':len(g),'anchor_distance_median_km':float(np.median(d)),'anchor_distance_max_km':float(np.max(d))}
# no individual coordinates or tag IDs persisted; centroid calculated from all gated deployments
mapping={k:f'P{i:03}' for i,k in enumerate(sorted(t.deployment.unique()),1)}
t['deployment']=t.deployment.map(mapping)
t.insert(0,'trip',[f'T{i:03}' for i in range(1,len(t)+1)])
cols=['trip','species','season','island','deployment','R_km','H_m','extra_depth_10_min','extra_depth_all_min','extra_radius_min','n_cycles']
t[cols].to_csv(out/'trip_inputs.csv',index=False)
(out/'colony_centres.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
print(t[cols].groupby(['species','island']).size())
