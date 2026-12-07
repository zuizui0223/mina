"""Use partial coastal images as distance bounds without treating cloud as ice."""
from pathlib import Path
import itertools
import numpy as np
import pandas as pd

P=Path(__file__).resolve().parent

def analyze(source,events,background):
    rows=[]
    for r in events.itertuples():
        gate=pd.to_datetime(r.gate_utc,utc=True)
        views=source[(source.start>=gate-pd.Timedelta(hours=24))&(source.end<=gate)]
        for v in views.itertuples():
            rows.append(dict(bird=r.bird,gate_utc=gate,date=gate.strftime('%Y-%m-%d'),
                             offset=r.gate_clock_utc_offset_h,minutes=r.mins_2,sensor=v.sensor,
                             scene=v.scene,start=v.start,end=v.end,sic=background.get(gate.strftime('%Y-%m-%d'),np.nan),
                             lower_km=v.lower_m/1000,upper_km=v.upper_m/1000,
                             edge_upper_km=v.edge_upper_m/1000))
    evidence=pd.DataFrame(rows)
    pairs=[]
    if evidence.empty:return evidence,pd.DataFrame()
    for (offset,sensor),g in evidence.groupby(['offset','sensor']):
        for a,b in itertools.combinations(g.itertuples(),2):
            if a.date==b.date or a.scene==b.scene:continue
            days=abs((pd.Timestamp(a.date)-pd.Timestamp(b.date)).days)
            if days>7 or abs(a.sic-b.sic)>5:continue
            # Equality at infinity has no ecological ordering. Lower bounds
            # refer to the ocean outside the source's static coastal mask.
            differences=[a.lower_km-b.upper_km,b.lower_km-a.upper_km]
            usable=[v for v in differences if np.isfinite(v)]
            guaranteed=max(usable) if usable else np.nan
            pairs.append(dict(offset=offset,sensor=sensor,gate_a=a.gate_utc,gate_b=b.gate_utc,
                         date_a=a.date,date_b=b.date,scene_a=a.scene,scene_b=b.scene,sic_difference=abs(a.sic-b.sic),
                         lower_a=a.lower_km,upper_a=a.upper_km,lower_b=b.lower_km,upper_b=b.upper_km,
                         guaranteed_separation_km=guaranteed,eligible=bool(guaranteed>=1)))
    return evidence,pd.DataFrame(pairs)

if __name__=='__main__':
    obs=pd.read_csv(P/'external/crozier_pressure.csv').query("status_2=='detected' and chick_supported==True")
    s2=pd.read_csv(P/'imagery/crozier_s2_passes.csv')
    s2['sensor']='S2'
    s2['scene']=s2.datatake
    s2['start']=pd.to_datetime(s2.tile_start,utc=True)
    s2['end']=pd.to_datetime(s2.tile_end,utc=True)
    sea=pd.read_csv(P/'crozier_background.csv').set_index('date').sic
    exposed,pairs=analyze(s2,obs,sea)
    exposed.to_csv(P/'bounded_s2_events.csv',index=False,float_format='%.6f')
    pairs.to_csv(P/'bounded_s2_pairs.csv',index=False,float_format='%.6f')
