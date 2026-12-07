"""Match actual high-resolution image times to tagged birds measured at the Crozier gate."""
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

P=Path(__file__).resolve().parent

def run(events,images,sea):
    days,links,pairs=[],[],[]
    images=images.copy()
    images['stamp']=pd.to_datetime(images.time_utc,utc=True,format='mixed')
    # Newer Sentinel tile rows and Landsat rows from one orbit are a single pass.
    images['passkey']=images.sensor.astype(str)+'-'+images.stamp.dt.round('10min').astype(str)
    images['fully_censored']=(images.status.str.contains('beyond',case=False,na=False)&
                             images.clear_fraction.ge(.999999)&images.near_clear_fraction.ge(.999999))
    eligible=images[images.distance_m.notna() | images.fully_censored].copy()
    for (offset,frame) in events.groupby('gate_clock_utc_offset_h'):
        for detector in ('both optical','Landsat','Sentinel-2'):
            im=eligible if detector=='both optical' else eligible[eligible.sensor.str.contains(detector,case=False,regex=False)]
            rows=[]
            for r in frame[frame.status_2.eq('detected')].itertuples():
                gate=pd.to_datetime(r.gate_utc,utc=True)
                date=gate.strftime('%Y-%m-%d')
                start=im['start'] if 'start' in im else im.stamp
                end=im['end'] if 'end' in im else im.stamp
                window=im[(start>=gate-pd.Timedelta(hours=24))&(end<=gate-pd.Timedelta(minutes=1))]
                window=window.sort_values(['passkey','clear_fraction','near_clear_fraction','scene'],
                                          ascending=[True,False,False,True]).drop_duplicates('passkey')
                window=window.sort_values('stamp',ascending=False)
                row=dict(offset=offset,detector=detector,bird=r.bird,gate_utc=gate,date=date,
                         sic=sea.get(date,np.nan),first_min=r.mins_2,whole_min=60*r.duration_to_return_h,
                         remaining_min=60*r.duration_to_return_h-r.mins_2,eligible_scenes=len(window),
                         passkey=None,near_km=np.nan,censored=False)
                if not window.empty:
                    w=window.iloc[0]
                    row.update(passkey=w.passkey,sensor=w.sensor,scene=w.scene,hours_before=(gate-w.stamp).total_seconds()/3600,
                               near_km=w.distance_m/1000,censored=bool(w.fully_censored),clear_fraction=w.clear_fraction)
                links.append(row)
                if row['passkey'] is not None:rows.append(row)
            if not rows:continue
            subset=pd.DataFrame(rows)
            dd=[]
            for date,dg in subset.groupby('date'):
                # Select the pass used by most tagged birds on this date, tie: most recent acquisition.
                groupkey=sorted(dg.groupby('passkey'),key=lambda kv:(kv[1].bird.nunique(),
                                    -kv[1].hours_before.min(),kv[0]),reverse=True)[0][0]
                group=dg[dg.passkey.eq(groupkey)]
                v=group.iloc[0]
                mean=group.groupby('bird')[['first_min','whole_min','remaining_min']].mean().mean()
                dd.append(dict(offset=offset,detector=detector,date=date,passkey=groupkey,scene=v.scene,
                               sic=v.sic,near_km=v.near_km,censored=v.censored,birds=group.bird.nunique(),
                               trips=len(group),**mean.to_dict()))
            days.extend(dd)
            for a,b in itertools.combinations(dd,2):
                gap=(pd.Timestamp(b['date'])-pd.Timestamp(a['date'])).days
                if gap>7 or abs(a['sic']-b['sic'])>5 or not np.isfinite(a['sic']+b['sic']):continue
                ka,kb=(5 if a['censored'] else a['near_km']),(5 if b['censored'] else b['near_km'])
                near,far=(a,b) if ka<=kb else (b,a)
                distinct=a['passkey']!=b['passkey']
                supported=distinct and not near['censored'] and abs(ka-kb)>=1
                pairs.append(dict(offset=offset,detector=detector,date_a=a['date'],date_b=b['date'],
                                  sic_difference=abs(a['sic']-b['sic']),distinct_pass=distinct,
                                  gap_days=gap,minimum_distance_difference_km=abs(ka-kb),
                                  either_censored=bool(a['censored'] or b['censored']),eligible=supported,
                                  far_minus_near_min=far['first_min']-near['first_min'] if supported else np.nan))
    return pd.DataFrame(links),pd.DataFrame(days),pd.DataFrame(pairs)

if __name__=='__main__':
    tables=run(pd.read_csv(P/'external/crozier_pressure.csv').query('chick_supported==True'),pd.read_csv(P/'imagery/crozier_local_scenes.csv'),
               pd.read_csv(P/'crozier_background.csv').set_index('date').sic)
    for name,table in zip(['crozier_join','crozier_image_days','crozier_candidate_pairs'],tables):
        if len(table.columns)==0:
            columns=['date','offset','detector','near_km','birds','trips'] if name=='crozier_image_days' else ['date_a','date_b','offset','detector','eligible','far_minus_near_min']
            table=pd.DataFrame(columns=columns)
        table.to_csv(P/(name+'.csv'),index=False,float_format='%.6f')
        print(name,len(table))
