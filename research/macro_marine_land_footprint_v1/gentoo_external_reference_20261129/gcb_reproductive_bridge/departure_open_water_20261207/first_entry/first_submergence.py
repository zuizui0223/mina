"""Resolve GPS core exits and the first sustained pressure rise at Signy."""
import argparse
import io
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Geod

GEOD = Geod(ellps='WGS84')
GOUR = (-45.58797, -60.73055)

def field_limit(row, which, default):
    date = pd.to_datetime(row['Date_'+which], dayfirst=True, errors='coerce')
    if pd.isna(date):
        return default
    time = row['Time_'+which]
    if pd.isna(time):
        return date + (pd.Timedelta(days=1) if which=='retrieved' else pd.Timedelta(0))
    return pd.to_datetime(str(date.date())+' '+str(time),format='mixed')

def excursions(frame, center, gap_minutes=15):
    times = frame.DateTime.to_numpy('datetime64[s]').astype('int64')
    x, y = frame.Longitude_degrees_east.to_numpy(), frame.Latitude_degrees_north.to_numpy()
    d = GEOD.inv(np.full_like(x,center[0]),np.full_like(y,center[1]),x,y)[2]
    inside = d <= 100
    changes = np.flatnonzero(inside[1:] != inside[:-1])+1
    for k,first in enumerate(changes):
        if inside[first]:
            continue
        stop = changes[k+1] if k+1 < len(changes) else len(d)
        previous = changes[k-1] if k else 0
        in_end=first-1
        since=max(previous,np.searchsorted(times,times[in_end]-12*60,side='right')-1)
        if times[in_end]-times[since]<720 or np.max(np.diff(times[since:first+1]))>60*gap_minutes:
            continue
        far=np.flatnonzero(d[first:stop]>=1000)
        if stop-first<2 or not len(far):
            continue
        confirmed=max(first+far[0],first+1)
        if np.diff(times[in_end:confirmed+1]).max()>7200:
            continue
        # End window at a recorded return to the core or final GPS fix.
        end=times[stop] if stop<len(times) else times[-1]
        ret=None
        if stop<len(times) and np.max(np.diff(times[in_end:stop+1]))<=7200:
            ret=(times[stop-1],times[stop])
        yield times[in_end],times[first],min(end,times[in_end]+43200),ret

def detect(t, p, last_in, first_out, end, threshold):
    begin=last_in-720
    ix=(t>=begin-5)&(t<=end)
    s,y=t[ix],p[ix]
    if not len(s) or s[0]>begin+5:
        return 'missing baseline',None
    base=(s>=begin)&(s<=last_in)
    if base.sum()<2 or s[base][-1]<last_in-5 or np.max(np.diff(s[base]),initial=0)>5:
        return 'incomplete baseline',None
    b=y[base]
    if np.quantile(b,.95)-np.quantile(b,.05)>1:
        return 'unstable baseline',None
    depth=y-np.median(b)
    gaps=np.flatnonzero(np.diff(s)>5)+1
    if len(gaps):
        s,depth=s[:gaps[0]],depth[:gaps[0]]
    submerged=depth>=threshold
    runs=np.flatnonzero(np.diff(np.r_[False,submerged,False])).reshape(-1,2)
    for a,b in runs:
        if s[b-1]-s[a]<5:
            continue
        if s[a]<last_in:
            return 'submergence in baseline',None
        return 'detected',int(s[a])
    return ('pressure gap or logger end' if not len(s) or s[-1]<end-5 else 'no onset before window end'),None

def analyze(gpszip,tdrzip,gap_minutes,clock_audit=None):
    g=zipfile.ZipFile(gpszip)
    if 'ADPE.zip' in g.namelist():
        g=zipfile.ZipFile(io.BytesIO(g.read('ADPE.zip')))
    z=zipfile.ZipFile(tdrzip)
    depths={Path(f).stem.replace(' ','').removesuffix('_TDR'):f for f in z.namelist() if f.endswith('_TDR.csv')}
    m=pd.read_csv(g.open(next(f for f in g.namelist() if f.endswith('metadata.csv')))).set_index('Dep_ID')
    offsets=None
    if clock_audit is not None:
        clock=pd.read_csv(clock_audit)
        offsets=clock[clock.relative_clock_supported].set_index('deployment').early_best_lag_s.to_dict()
    events, roster=[],[]
    for file in sorted(f for f in g.namelist() if f.endswith('_GPS.csv')):
        key=Path(file).stem.replace(' ','').removesuffix('_GPS')
        bird=key.split('_')[0]
        if offsets is not None and bird not in offsets:
            continue
        row=m.loc[bird]
        stage=str(row['Stage [a]']).strip().lower()
        if stage not in ('guard','creche'):
            if stage!='incubation' and re.search(r'chicks?\s*-\s*[12]',str(row['Nest [b]']),re.I):
                stage='chick stage unknown'
            else:
                continue
        gps=pd.read_csv(g.open(file),parse_dates=['DateTime']).dropna().drop_duplicates()
        start=field_limit(row,'deployed',gps.DateTime.min())
        end=field_limit(row,'retrieved',gps.DateTime.max())
        gps=gps[gps.DateTime.between(start,end)].sort_values('DateTime')
        gps=gps[~gps.DateTime.duplicated(keep=False)]
        center=(row['Nest_longitude [deg E]'],row['Nest_latitude [deg N]'])
        if not np.isfinite(center).all():
            center=GOUR
        sensor_start=gps.DateTime.min()
        season=sensor_start.year-int(sensor_start.month<7) if pd.notna(sensor_start) else start.year-int(start.month<7)
        exits=list(excursions(gps,center,gap_minutes)) if len(gps)>=3 else []
        roster.append(dict(bird=bird,season=season,stage=stage,tdr=int(key in depths),exits=len(exits)))
        if not exits:
            continue
        if key in depths:
            pressure=pd.read_csv(z.open(depths[key]),usecols=['DateTime','Pressure [dBars]'],parse_dates=['DateTime'])
            pressure=pressure.dropna().drop_duplicates().sort_values('DateTime')
            pressure=pressure[~pressure.DateTime.duplicated(keep=False)]
            t=pressure.DateTime.to_numpy('datetime64[s]').astype('int64')
            if offsets is not None:
                t=t-int(offsets[bird])
            y=pressure['Pressure [dBars]'].to_numpy()
        for last,first,limit,ret in exits:
            fmt=lambda second: pd.Timestamp(second,unit='s').isoformat()
            record=dict(site='Signy',season=season,stage=stage,bird=bird,last_core=fmt(last),
                        first_out=fmt(first),follow_end=fmt(limit))
            if ret:
                record.update(return_last_out=fmt(ret[0]),return_first_core=fmt(ret[1]),
                              whole_min=(ret[0]-first)/60,whole_max=(ret[1]-last)/60)
            for threshold in (1,2,5):
                status,onset=detect(t,y,last,first,limit,threshold) if key in depths else ('no matched TDR',None)
                record[f'status_{threshold}']=status
                if onset is not None:
                    record[f'onset_{threshold}']=fmt(onset)
                    record[f'min_{threshold}']=max(0,(onset-first)/60)
                    record[f'max_{threshold}']=(onset-last)/60
                    if threshold==2 and ret and onset<=ret[1]:
                        record.update(remaining_min=max(0,(ret[0]-onset)/60),
                                      remaining_max=(ret[1]-onset)/60)
            events.append(record)
    return pd.DataFrame(events),pd.DataFrame(roster)

if __name__=='__main__':
    a=argparse.ArgumentParser()
    for key in ('gps','tdr','events','roster'):
        a.add_argument(key,type=Path)
    a.add_argument('--max-core-gap-minutes',type=int,choices=[15,125],default=15)
    a.add_argument('--clock-audit',type=Path)
    args=a.parse_args()
    e,r=analyze(args.gps,args.tdr,args.max_core_gap_minutes,args.clock_audit)
    e.to_csv(args.events,index=False)
    r.to_csv(args.roster,index=False)
    print(r.groupby('season').agg(birds=('bird','nunique'),paired=('tdr','sum'),exits=('exits','sum')))
    print(e.groupby(['season','status_2']).size())
