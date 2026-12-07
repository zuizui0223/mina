"""Join exact pass times to published UTC first-submergence times; compare distinct image/date pairs."""
from pathlib import Path
from itertools import combinations
import numpy as np
import pandas as pd

here=Path(__file__).resolve().parent

def main():
    trips=pd.read_csv(here/'trips.csv').query('chicks_known and season>=2015')
    scenes=pd.read_csv(here/'s2_days.csv')
    scenes['start']=pd.to_datetime(scenes.start,utc=True,format='mixed')
    scenes['end']=pd.to_datetime(scenes.end,utc=True,format='mixed')
    ice=pd.read_csv(here.parent/'coarse_days.csv').query("site=='Petrels'").set_index('date').sic
    events=[]
    for trip in trips.itertuples():
        t=pd.Timestamp(trip.depart)
        possible=scenes[scenes.start.ge(t-pd.Timedelta(hours=24)) & scenes.end.lt(t)]
        observed=possible[possible.qa_ok & possible.upper_m.notna()].sort_values('end')
        row=dict(bird=trip.bird,season=trip.season,date=trip.date,subcolony=trip.subcolony,
                 feed_h_per_day=trip.feed_h_per_day, prior_passes=len(possible),accepted_passes=len(observed),
                 broad_sic=ice.get(trip.date),group=None,lower_m=np.nan,upper_m=np.nan,hours_before=np.nan)
        if not observed.empty:
            f=observed.iloc[-1]
            row.update(group=f.group,lower_m=f.lower_m,upper_m=f.upper_m,hours_before=(t-f.end).total_seconds()/3600)
        events.append(row)
    events=pd.DataFrame(events)
    events.to_csv(here/'optical_trips.csv',index=False,float_format='%.6f')
    combos=[]
    for season,s in events.dropna(subset=['group','broad_sic']).groupby('season'):
        daily=[]
        for date,day in s.groupby('date'):
            # Choose the pass used by the largest number of departures. Break ties by recency.
            group=max(day.groupby('group'),key=lambda x:(len(x[1]),-x[1].hours_before.min(),x[0]))[1]
            b=group.iloc[0]
            daily.append(dict(date=date,group=b.group,sic=b.broad_sic,lo=b.lower_m,hi=b.upper_m,
                              rate=group.feed_h_per_day.mean(),birds=len(group)))
        for a,b in combinations(daily,2):
            if a['group']==b['group'] or abs((pd.Timestamp(a['date'])-pd.Timestamp(b['date'])).days)>7 or abs(a['sic']-b['sic'])>5:continue
            n,f=sorted([a,b],key=lambda x:x['hi'])
            combos.append(dict(season=season,near=n['date'],far=f['date'],near_birds=n['birds'],far_birds=f['birds'],
                near_m=n['hi'],far_m=f['hi'],sic_difference=abs(f['sic']-n['sic']),
                patch_difference_m=f['hi']-n['hi'],min_separation_m=f['lo']-n['hi'],
                distance_criterion=f['hi']-n['hi']>=1000,guaranteed=f['lo']-n['hi']>=1000,
                feed_h_per_day_far_minus_near=f['rate']-n['rate']))
    cols=['season','near','far','near_birds','far_birds','near_m','far_m','sic_difference','patch_difference_m',
          'min_separation_m','distance_criterion','guaranteed','feed_h_per_day_far_minus_near']
    pd.DataFrame(combos,columns=cols).to_csv(here/'optical_pairs.csv',index=False,float_format='%.6f')
if __name__=='__main__':
    main()
