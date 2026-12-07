"""Count comparisons supported by regional SIC, timing and independently located water."""
import itertools
from pathlib import Path
import pandas as pd
import numpy as np

HERE=Path(__file__).resolve().parent
broad=pd.read_csv(HERE/'background.csv').set_index(['site','date']).sic
old=pd.read_csv(HERE/'external/signy_2008_exits.csv')
frames=[]
for k,group in old.groupby('core_gap_minutes'):
    for name,keep in [('source sea transition',group.wet_min_lo.notna()),
                      ('first recorded 5m dive',group.dive_min_lo.notna())]:
        s=group[keep].copy().rename(columns={'deployment':'bird'})
        s['measure']=name
        s['roster']=f'2007 gap {k}'
        s['center']='A43'
        frames.append(s)
for name in ['events','interval_events','clock_strict','clock_interval']:
    q=pd.read_csv(HERE/(name+'.csv'))
    s=q[q.status_2=='detected'].copy()
    s['center']='Gourlay'
    s['measure']='first recorded 2dbar descent'
    s['roster']=name
    frames.append(s)
events=pd.concat(frames,ignore_index=True)
landsat=pd.read_csv(HERE/'imagery/landsat_scenes.csv')
modis=pd.read_csv(HERE/'imagery/modis_days.csv')
radar=pd.read_csv(HERE/'radar_scenes.csv')
rows=[]
for r in events.itertuples():
    for shift in [0,2]:
        start=pd.to_datetime(r.last_core,utc=True)+pd.Timedelta(hours=shift)
        stop=pd.to_datetime(r.first_out,utc=True)+pd.Timedelta(hours=shift)
        window_start=stop-pd.Timedelta(days=1)
        valid_l=landsat[pd.to_datetime(landsat.time_utc,utc=True).between(window_start,start)&landsat.distance_m.notna()]
        valid_m=modis[(modis.season==r.season)&modis.distance_m.notna()&
                      pd.to_datetime(modis.earliest,utc=True).ge(window_start)&
                      pd.to_datetime(modis.latest,utc=True).le(start)]
        valid_r=radar[pd.to_datetime(radar.start,utc=True).ge(window_start)&pd.to_datetime(radar.end,utc=True).le(start)]
        date=start.strftime('%Y-%m-%d')
        rows.append(dict(roster=r.roster,measure=r.measure,site=r.center,season=r.season,stage=r.stage,
                         clock_add_h=shift,bird=r.bird,last_core=r.last_core,date=date,
                         sic=broad.get((r.center,date),np.nan),
                         optical_dates=len(valid_l)+len(valid_m),
                         radar=valid_r.iloc[0].scene if len(valid_r) else None,
                         radar_distance_m=valid_r.iloc[0].nearest_dark_m_at_18 if len(valid_r) else np.nan))
details=pd.DataFrame(rows)
details.to_csv(HERE/'joined_events.csv',index=False,float_format='%.4f')
out=[]
for key,g in details.groupby(['roster','measure','season','stage','clock_add_h']):
    dates=g.groupby('date').agg(sic=('sic','first'),water=('optical_dates','max'),hh=('radar_distance_m','median'))
    pairs=[(a,b) for a,b in itertools.combinations(dates.index,2)
           if (pd.Timestamp(b)-pd.Timestamp(a)).days<=7 and abs(dates.loc[a,'sic']-dates.loc[b,'sic'])<=5]
    confirmed=sum(dates.loc[a,'water']>0 and dates.loc[b,'water']>0 for a,b in pairs)
    # No official optical exposure matched in this dataset. A future match would
    # require comparing distances and uncertainty, not just presence on each date.
    if confirmed:raise ValueError('Need to compare distances on newly supported optical pairs')
    radpairs=[(a,b) for a,b in pairs if pd.notna(dates.loc[a,'hh']) and pd.notna(dates.loc[b,'hh'])]
    out.append([*key,len(g),g.bird.nunique(),len(dates),len(pairs),confirmed,len(radpairs),
                sum(abs(dates.loc[a,'hh']-dates.loc[b,'hh'])>=1000 for a,b in radpairs)])
pd.DataFrame(out,columns=['roster','measure','season','stage','clock_add_h','events','individual_or_deployment_ids',
                          'dates','background_matched_possible_pairs','both_have_water_exposure',
                          'both_have_HH','HH_contrast_ge_1km']).to_csv(HERE/'contrast_support.csv',index=False)
