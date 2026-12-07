"""Independent Crozier timebase check using fenced-colony residence, away from exit."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import numpy as np
import pandas as pd
from external.crozier_gate import list_public, WindowReader

def audit(wb,files,cache,held_out,year):
    data=pd.read_csv(wb)
    data=data[data.avid.isin(files)].copy()
    data['gate_time']=pd.to_datetime(data.datetime1)
    data=data.sort_values(['avid','gate_time'])
    groups=data.groupby('avid')
    data['last_time']=groups.gate_time.shift()
    data['last_dir']=groups.direction.shift()
    gap=(data.gate_time-data.last_time).dt.total_seconds()/3600
    land=data[data.direction.eq('out') & data.last_dir.eq('in') & gap.between(2,60)
              &data.gate_time.between(f'{year}-12-21',f'{year+1}-01-15 23:59:59')].copy()
    if held_out:
        outside=(data.gate_time.between(f'{year}-12-01',f'{year}-12-20 23:59:59')|
                 data.gate_time.between(f'{year+1}-01-16',f'{year+1}-01-19 23:59:59'))
        land=data[data.direction.eq('out') & data.last_dir.eq('in') & outside]
    def one_bird(arg):
        bird,group=arg
        reader=WindowReader(files[bird],cache)
        rows=[]
        for r in group.itertuples():
            center=r.gate_time if held_out else r.last_time+(r.gate_time-r.last_time)/2
            for offset in (0,12,13):
                mid=center-pd.Timedelta(hours=offset)
                if held_out:
                    a,b=mid-pd.Timedelta(seconds=30),mid
                else:
                    a,b=mid-pd.Timedelta(minutes=15),mid+pd.Timedelta(minutes=15)
                t,pressure=reader.read(a,b)
                ix=(t>=a.timestamp())&(t<=b.timestamp())
                s,depth=t[ix],pressure[ix]
                if len(s)<(30 if held_out else 1795) or np.diff(s).max(initial=0)>2:
                    raise ValueError('Pressure gap during mid-residence audit')
                # Absolute pressure >25 dbar in a fenced colony is incompatible
                # with being on land, even allowing atmospheric/offset variation.
                high=depth>25
                edges=np.flatnonzero(np.diff(np.r_[False,high,False])).reshape(-1,2)
                incompatible=any(s[j-1]-s[i]>=5 for i,j in edges)
                rows.append(dict(bird=bird,in_field=r.last_time,out_field=r.gate_time,offset_h=offset,
                                 seconds=len(s),seconds_above_25dbar=high.sum(),impossible_dive=incompatible))
        return rows
    with ThreadPoolExecutor(max_workers=5) as pool:
        return pd.DataFrame([row for result in pool.map(one_bird,land.groupby('avid')) for row in result])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ['wb','cache','output']:p.add_argument(k,type=Path)
    p.add_argument('--held-out',action='store_true')
    p.add_argument('--year',type=int,default=2018)
    p.add_argument('--roster',type=Path)
    a=p.parse_args()
    code=f'{a.year%100:02d}{(a.year+1)%100:02d}'
    files={int(Path(f['key']).name.split('_')[0]):f for f in list_public('gdr_datashare/GDR_'+code)
           if re.search(r'/\d+_.*c'+str(a.year%100)+r'\.txt$',f['key'],re.I)}
    if a.roster:
        birds=set(pd.read_csv(a.roster).avid)
        files={bird:file for bird,file in files.items() if bird in birds}
    out=audit(a.wb,files,a.cache,a.held_out,a.year)
    out.to_csv(a.output,index=False)
    print(out.groupby('offset_h').impossible_dive.agg(['size','sum']))
