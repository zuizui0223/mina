import pandas as pd,numpy as np,json,sys
from pathlib import Path
root=Path(sys.argv[1]);rng=np.random.default_rng(602035)
a=pd.read_csv(root/'audit/deployment_audit.csv')
metrics=['R_km','H_m','extra_depth_10_min','extra_depth_all_min','extra_radius_min','ratio_radius_depth10','ratio_radius_depthall']
out={'source_doi':'10.15784/602035','source_files':json.load(open(root/'audit/source_audit.json')),'source_summary':{},'timing':{}}
for species,g in a.groupby('Species'):
 out['source_summary'][species]={'deployments':len(g),'gps_and_depth':int(((g.gps>0)&(g.depth>0)).sum()),'temperature_deployments':int((g.temp>0).sum()),'salinity_deployments':int((g.sal>0).sum()),'counts_by_season':{str(k):int(v) for k,v in g.Season.value_counts().items()}}
for mode,name in [('r8_adjacent_15mps_30min','timing_final_r8'),('r8_adjacent_15mps_60min','timing_final_r8_60'),('strict5_whole_trip_30min','timing_final_strict')]:
 d=pd.read_csv(root/name/'paired_deployment_medians.csv'); t=pd.read_csv(root/name/'trip_scores.csv'); a2=pd.read_csv(root/name/'timing_deployment_gate.csv')
 rr={}
 for s in ('ADPE','GEPE','CHPE'):
  p=d[d.species==s]; pp=t[(t.species==s)&(t.status=='paired')]; all_t=t[t.species==s]
  r={'trips':len(pp),'deployments':len(p),'season_counts':{str(k):int(v) for k,v in pp.season.value_counts().items()},'exclusion_counts':{str(k):int(v) for k,v in all_t.status.value_counts().items()},'deployment_gate_counts':{str(k):int(v) for k,v in a2[a2.species==s].reason.value_counts().items()}}
  if len(p):
   r.update(medians={k:float(p[k].median()) for k in metrics},all_cycle_depth_cheaper_deployments=int((p.ratio_radius_depthall>1).sum()),ten_cycle_depth_cheaper_deployments=int((p.ratio_radius_depth10>1).sum()),all_cycle_depth_cheaper_trips=int((pp.ratio_radius_depthall>1).sum()),ten_cycle_depth_cheaper_trips=int((pp.ratio_radius_depth10>1).sum()))
   if len(p)>=5:
    bs=[]
    for _,g in p.groupby('season'):
     x=g[metrics].to_numpy()
     bs.append(x[rng.integers(len(x),size=(9999,len(x)))])
    b=np.median(np.concatenate(bs,axis=1),axis=1)
    r['conditional_season_stratified_bootstrap_95pct']={k:[float(v) for v in np.quantile(b[:,i],[.025,.975])] for i,k in enumerate(metrics)}
  rr[s]=r
 out['timing'][mode]=rr
# anonymous derived deployment medians for validation, no raw IDs/dates
d=pd.read_csv(root/'timing_final_r8/paired_deployment_medians.csv').drop(columns=['deployment'])
d.insert(0,'anonymous_deployment',[f'P{i:03}' for i in range(1,len(d)+1)])
d.to_csv(root/'palmer_paired_deployment_medians.csv',index=False)
out['interpretation']='Exploratory transferred timing only (not energy, prey gain, environmental recovery or species effect). Strict original 5 m/s whole-trip screen retains one gentoo trip; r8 technical appendix specifies <=15 m/s on at least one adjacent segment, used in labeled transfer. 80-m depth cap excludes deep gentoo excursions disproportionately. Species and colonies are not balanced; 2024 dominates. All-six-season raw source analysis run locally, not on Actions.'
(root/'PALMER_TIMING_SUMMARY.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(out['timing'],indent=2))
