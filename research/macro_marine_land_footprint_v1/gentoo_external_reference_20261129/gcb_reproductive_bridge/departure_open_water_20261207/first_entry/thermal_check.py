"""Diagnostic thermal transition close to the first pressure-confirmed descent."""
import argparse
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

def thermal(s, temp, last, onset):
    keep=(s>=last-305)&(s<=onset+150)
    s,temp=s[keep],temp[keep]
    before=(s>=last-300)&(s<=last)
    if not before.any() or s[before][0]>last-295 or np.max(np.diff(s),initial=0)>5:
        return 'missing temperature',None
    dry=temp[before]
    baseline=np.median(dry)
    if np.quantile(dry,.95)-np.quantile(dry,.05)>1 or baseline<0:
        return 'unstable or already cold',None
    low=(s>=last)&(temp<=baseline-2)
    runs=np.flatnonzero(np.diff(np.r_[False,low,False])).reshape(-1,2)
    for a,b in runs:
        cold=np.flatnonzero((s[a:b]>=s[a]+30)&(temp[a:b]<=2))
        if len(cold) and s[a]<=onset+120:
            return 'cooling detected',s[a]
    return 'no qualifying cooling',None

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('tdr','events','output'):p.add_argument(key,type=Path)
    a=p.parse_args()
    events=pd.read_csv(a.events).query("status_2=='detected'").copy()
    z=zipfile.ZipFile(a.tdr)
    names={Path(n).name.split('_')[0]:n for n in z.namelist() if n.endswith('_TDR.csv')}
    rows=[]
    for bird,group in events.groupby('bird'):
        x=pd.read_csv(z.open(names[bird]),usecols=['DateTime','Temperature [degCel]'],parse_dates=['DateTime']).dropna()
        x=x.sort_values('DateTime').drop_duplicates('DateTime',keep=False)
        s=x.DateTime.to_numpy('datetime64[s]').astype('int64')
        for r in group.itertuples():
            last,first,onset=[pd.Timestamp(v).value//10**9 for v in (r.last_core,r.first_out,r.onset_2)]
            status,cooling=thermal(s,x['Temperature [degCel]'].to_numpy(),last,onset)
            rows.append(dict(bird=bird,last_core=r.last_core,status=status,
                             cooling=pd.Timestamp(cooling,unit='s').isoformat() if cooling is not None else None,
                             min_after_exit=max(0,(cooling-first)/60) if cooling is not None else None,
                             max_after_exit=(cooling-last)/60 if cooling is not None else None))
    out=pd.DataFrame(rows)
    out.to_csv(a.output,index=False,float_format='%.4f')
    print(out.status.value_counts())
