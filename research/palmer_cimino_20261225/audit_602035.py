import zipfile,hashlib,os,json,csv,sys
from pathlib import Path
import pandas as pd
import pyarrow as pa, pyarrow.csv as pc, pyarrow.parquet as pq
import numpy as np
Z=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(exist_ok=True,parents=True)
expected=dict(zip(['Header_Readme.csv']+[f'PalmerPenguinTrackingData_{s}.csv' for s in ['2018-19','2019-20','2020-21','2022-23','2023-24','2024-25']],['bd79f9c720043b32aedc60d19b8d336f','6cd07cfb16251a58c29e4da83f9caff0','30423ef807c8a778cd1220459e3bb342','2583bbfa881490aa2bab73a6afa10868','f617379c6732c4bd50ac125cc72ff426','8784137488f822c8fafa49e41d0f29c6','2c16609dae65cad77f80a83c352a2152']))
base=['Season','Species','TagType','GPS_ID','Island','Sex','Date_Deployed','Local_Time_Deployed','Date_Removed','Local_Time_Recovered','TDR_ID','GPS_Fix_Rate','Latitude','Longitude','Depth_m','Wetdry_Sensor','Date_GMT','Time_GMT']
optional=['Temperature_C','Salinty_psu','Salinity_psu','Conductivity_mS.cm','SoundVelocity_m.sec','Notes','DeploymentsNotes']
num={'Latitude','Longitude','Depth_m','Temperature_C','Salinty_psu','Salinity_psu','Conductivity_mS.cm','SoundVelocity_m.sec'}
report=[]; deployments=[]
with zipfile.ZipFile(Z) as z:
 for f in z.infolist():
  name=Path(f.filename).name
  if name not in expected: continue
  h=hashlib.md5()
  tmp=out/name
  with z.open(f) as src, tmp.open('wb') as w:
   while b:=src.read(8*1024*1024): h.update(b);w.write(b)
  digest=h.hexdigest(); assert digest==expected[name],(name,digest)
  rec={'file':name,'size':f.file_size,'md5':digest,'match':True}
  if name.startswith('Header'): report.append(rec);continue
  with tmp.open() as fh: header=next(csv.reader(fh))
  cols=[c for c in base+optional if c in header]
  types={c:pa.float64() if c in num else pa.string() for c in cols}
  t=pc.read_csv(tmp,read_options=pc.ReadOptions(use_threads=True,block_size=8*1024*1024,encoding="cp1252"),convert_options=pc.ConvertOptions(include_columns=cols,column_types=types,null_values=['NA','','NaN','nan'],strings_can_be_null=True))
  tmp.unlink()
  df=t.to_pandas();del t
  keys=['Season','Species','Island','GPS_ID','Date_Deployed','Local_Time_Deployed','TDR_ID']
  # deployment key uses tags as strings, no numeric coercion
  for k in keys: df[k]=df[k].fillna('MISSING')
  df['deployment']=df[keys].astype(str).agg('|'.join,axis=1) if False else df[keys[0]].str.cat([df[k] for k in keys[1:]],sep='|')
  df['ts']=pd.to_datetime(df['Date_GMT'].str.cat(df['Time_GMT'],sep=' '),errors='coerce',format='mixed')
  df['gps']=df['Latitude'].between(-90,90)&df['Longitude'].between(-180,180)
  df['depth']=df['Depth_m'].notna()
  df['sal']=df.get('Salinity_psu',df.get('Salinty_psu',pd.Series(np.nan,index=df.index))).notna()
  df['temp']=df.get('Temperature_C',pd.Series(np.nan,index=df.index)).notna()
  rec.update(rows=len(df),columns=header,valid_time=int(df.ts.notna().sum()),gps=int(df.gps.sum()),depth=int(df.depth.sum()),temp=int(df.temp.sum()),sal=int(df.sal.sum()),deployments=int(df.deployment.nunique()))
  for dep,g in df.groupby('deployment',sort=False):
   meta={k:g[k].iloc[0] for k in keys+['TagType','Sex','Date_Removed','Local_Time_Recovered','GPS_Fix_Rate']}
   meta.update(deployment=dep,rows=len(g),gps=int(g.gps.sum()),depth=int(g.depth.sum()),temp=int(g.temp.sum()),sal=int(g.sal.sum()),time_missing=int(g.ts.isna().sum()),first=str(g.ts.min()),last=str(g.ts.max()),time_duplicates=int(g.ts.duplicated().sum()),gps_depth=int((g.gps&g.depth).sum()))
   deployments.append(meta)
  keep=['deployment','ts','Latitude','Longitude','Depth_m','Wetdry_Sensor']+[c for c in ['Temperature_C','Salinity_psu','Salinty_psu'] if c in df]
  df[keep].to_parquet(out/(name+'.parquet'),compression='zstd',index=False)
  report.append(rec)
  print(json.dumps(rec,ensure_ascii=False),flush=True)
  del df
assert len(report)==len(expected)
pd.DataFrame(deployments).to_csv(out/'deployment_audit.csv',index=False)
(out/'source_audit.json').write_text(json.dumps(report,indent=2))
print(pd.DataFrame(deployments).groupby(['Season','Species']).agg(deployments=('deployment','size'),gps=('gps','sum'),depth=('depth','sum'),temp=('temp','sum'),sal=('sal','sum')).to_string(),flush=True)
