"""Summarize the acquisition inventory and measured gate overlap on matched archive versions."""
from pathlib import Path

import pandas as pd
from radar import BOUNDS, STAC, get

root=Path(__file__).resolve().parent
rows=[]
for year,suffix,gate_suffix in [(2016,'_1617','_1617'),(2017,'_1718','_1718'),(2018,'','')]:
    p=pd.read_csv(root.parent/'external'/f'crozier_pressure{gate_suffix}.csv')
    p=p.loc[p.chick_supported & p.gate_clock_utc_offset_h.eq(13) & p.status_2.eq('detected')]
    depart=pd.to_datetime(p.gate_utc,utc=True)
    lower=depart.min()-pd.Timedelta(hours=24)
    period=f'{lower:%Y-%m-%dT00:00:00Z}/{depart.max():%Y-%m-%dT23:59:59Z}'
    payload=get(STAC,{'bbox':BOUNDS,'collections':'sentinel-1-grd','datetime':period,'limit':100}).json()
    assert not any(l['rel']=='next' for l in payload['links'])
    counts={'eligible_ew_dual':0,'eligible_ew_single_hh':0,'eligible_other':0}
    for s in payload['features']:
        properties=s['properties']
        lag=(depart-pd.Timestamp(properties['end_datetime'])).dt.total_seconds()/3600
        if not lag.between(0,24).any():
            continue
        if properties['sar:instrument_mode']=='EW' and properties['sar:polarizations']==['HH','HV']:
            field='eligible_ew_dual'
        elif properties['sar:instrument_mode']=='EW' and properties['sar:polarizations']==['HH']:
            field='eligible_ew_single_hh'
        else:
            field='eligible_other'
        counts[field]+=1
    match=pd.read_csv(root/f'gate_radar_opportunities{suffix}.csv')
    match=match[match.chick_supported & match.clock_offset_h.eq(13) & match.pressure_2dbar_status.eq('detected')]
    assert len(match)==len(p)
    have=match[match.passes_within_24h>0]
    rows.append(dict(season=year,catalogue_utc=period,chick_onsets=len(p),chick_birds=p.bird.nunique(),
                     chick_utc_dates=depart.dt.date.nunique(),**counts,onsets_with_dual=len(have),
                     birds_with_dual=have.bird.nunique(),utc_dates_with_dual=have.gate_utc.str[:10].nunique(),
                     unique_latest_dual=have.latest_preceding_scene.nunique()))
pd.DataFrame(rows).to_csv(root/'seasonal_radar_coverage.csv',index=False)
