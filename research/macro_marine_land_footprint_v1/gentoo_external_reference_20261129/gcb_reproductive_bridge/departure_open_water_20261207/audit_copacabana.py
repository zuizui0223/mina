"""Screen independent ARGOS tracks with the same 1 km and 2 h crossing criteria."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from derive_trips import dist

def screen(path):
    data = pd.read_csv(path)
    data = data.loc[data['Breed Stage'].isin(['brood-guard','creche'])].copy()
    data['time'] = pd.to_datetime(data.DateGMT+' '+data.TimeGMT, dayfirst=True, format='mixed')
    data['season'] = data.time.dt.year - (data.time.dt.month < 7).astype(int)
    counts, trips = [], []
    for (season, bird, stage), group in data.groupby(['season','BirdId','Breed Stage']):
        # Retain more precise numeric Argos location classes 2 and 3; A/B have no error estimate.
        keep = group.loc[group.ArgosQuality.astype(str).isin(['2','3'])].sort_values('time')
        keep = keep.drop_duplicates(['time','Latitude','Longitude'])
        if keep.time.duplicated().any():
            keep = keep.loc[~keep.time.duplicated(keep=False)]
        time = keep.time.reset_index(drop=True)
        d = dist(-58.446,-62.176,keep.Longitude.to_numpy(),keep.Latitude.to_numpy())
        changes = np.flatnonzero(np.diff(d>1))+1
        bounded, passed = 0,0
        for first,last in zip(changes[:-1],changes[1:]):
            if d[first] <= 1 or last-first < 2 or d[first:last].max() < 2:
                continue
            bounded += 1
            if time.iloc[first-1:last+1].diff().max() > pd.Timedelta(hours=2):
                continue
            start=time[first-1]+(time[first]-time[first-1])/2
            end=time[last-1]+(time[last]-time[last-1])/2
            passed += 1
            trips.append(('Copacabana',season,stage,bird,start.date(),(end-start).total_seconds()/3600))
        counts.append((season,stage,1,len(group),len(keep),bounded,passed))
    counts = pd.DataFrame(counts,columns=['season','stage','deployments','fixes','quality_fixes','bounded','passed'])
    trips = pd.DataFrame(trips,columns=['site','season','stage','bird','date','hours'])
    return counts.groupby(['season','stage']).sum(),trips

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    for name in ('raw','audit','private_trips'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    counts,trips=screen(a.raw)
    counts.to_csv(a.audit)
    trips.to_csv(a.private_trips,index=False)
    print(counts.sum(),trips.groupby('season').size())
