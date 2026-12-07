"""Use the independent 30-second temperature channel at the linked Crozier gates."""
import argparse
import re
from pathlib import Path
import numpy as np
import pandas as pd

# Only non-empty source temperature values; raw units are tenths of a degree C.
TEMP=re.compile(rb'(\d\d/\d\d/\d{4});(\d\d:\d\d:\d\d);(-?[\d.]+);[\d.]+;')

def assess(second,temp,gate,depth_onset):
    before=(second>=gate-300)&(second<gate)
    if before.sum()<9:
        return 'missing baseline',None
    baseline=np.median(temp[before])
    if baseline<0 or np.quantile(temp[before],.95)-np.quantile(temp[before],.05)>1:
        return 'unstable or cold baseline',None
    use=(second>=gate)&(second<=depth_onset+150)
    s=second[use]; t=temp[use]
    if len(s)<2 or np.max(np.diff(s),initial=0)>65:
        return 'insufficient temperature coverage',None
    low=t<=baseline-2
    runs=np.flatnonzero(np.diff(np.r_[False,low,False])).reshape(-1,2)
    for start,end in runs:
        if s[start]<=depth_onset+120 and ((s[start:end]-s[start]>=30)&(t[start:end]<=2)).any():
            return 'cooling detected',s[start]
    return 'no qualifying cooling',None

if __name__=='__main__':
    a=argparse.ArgumentParser()
    for k in ('pressure','window_cache','result'):a.add_argument(k,type=Path)
    args=a.parse_args()
    data=pd.read_csv(args.pressure).query("chick_supported and status_2=='detected'")
    rows=[]
    for name,group in data.groupby('raw_file'):
        readings={}
        for f in args.window_cache.glob(name+'_*.bin'):
            if f.stat().st_size<50000:continue
            for m in TEMP.finditer(f.read_bytes()):
                stamp=(m[1]+b' '+m[2]).decode()
                readings[stamp]=float(m[3])/10
        frame=pd.Series(readings)
        frame.index=pd.to_datetime(frame.index,format='%d/%m/%Y %H:%M:%S')
        frame=frame.sort_index()
        seconds=frame.index.to_numpy('datetime64[s]').astype('int64')
        for r in group.itertuples():
            gate=pd.Timestamp(r.gate_utc).value//10**9
            status,onset=assess(seconds,frame.to_numpy(),gate,gate+r.mins_2*60)
            rows.append(dict(bird=r.bird,gate_utc=r.gate_utc,offset=r.gate_clock_utc_offset_h,
                             first_descent_min=r.mins_2,thermal_status=status,
                             first_cooling_min=(onset-gate)/60 if onset is not None else None))
    out=pd.DataFrame(rows)
    out.to_csv(args.result,index=False,float_format='%.5f')
    print(out.groupby(['offset','thermal_status']).size())
