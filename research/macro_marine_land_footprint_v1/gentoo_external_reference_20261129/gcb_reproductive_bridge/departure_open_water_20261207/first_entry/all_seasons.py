"""Joint analysis across Crozier summers with verified individual brood and image support."""
from pathlib import Path
import pandas as pd
from crozier_match import run
from bounded_distance import analyze

P=Path(__file__).resolve().parent

def inputs(year):
    y=str(year)
    suffix='' if year==2018 else '_'+y[-2:]+str(year+1)[-2:]
    pressure=pd.read_csv(P/f'external/crozier_pressure{suffix}.csv')
    pressure=pressure[pressure.chick_supported]
    all_views=pd.read_csv(P/'imagery/crozier_wb_exposures.csv')
    views=all_views[all_views.season.eq(year)].copy()
    views['registration_ok']=views.metadata_ok | views.relative_geometry_ok
    views=views[views.registration_ok].copy()
    views['distance_m']=views.upper_m.where(views.status.eq('observed'))
    views['start']=pd.to_datetime(views.start_utc,utc=True,format='mixed')
    views['end']=pd.to_datetime(views.end_utc,utc=True,format='mixed')
    views['time_utc']=views.end
    return pressure,views

def summarize():
    background=pd.read_csv(P/'crozier_background.csv').set_index('date').sic
    outputs={key:[] for key in ['events','days','pairs','bounded_views','bounded_pairs']}
    table=[]
    for year in (2016,2017,2018):
        pressure,im=inputs(year)
        opt,days,pairs=run(pressure,im,background)
        sub=pressure[pressure.status_2.eq('detected')]
        for offset,g in sub.groupby('gate_clock_utc_offset_h'):
            group=opt.query("offset==@offset and detector=='both optical'")
            obs=group.dropna(subset=['near_km'])
            pp=pairs.query("offset==@offset and detector=='both optical'") if len(pairs) else pairs
            table.append(dict(season=year,offset=offset,tagged_trips=len(g),birds=g.bird.nunique(),
                    dates=g.gate_utc.str[:10].nunique(),median_first_min=g.mins_2.median(),min_first_min=g.mins_2.min(),
                    max_first_min=g.mins_2.max(),median_trip_h=g.duration_to_return_h.median(),
                    median_first_share_pct=(100*g.mins_2/(60*g.duration_to_return_h)).median(),
                    optical_trips=len(obs),optical_dates=obs.date.nunique(),possible_pairs=len(pp),
                    valid_pairs=pp.eligible.sum() if len(pp) else 0))
        be,bp=analyze(im[im.registration_ok],sub,background)
        for key,df in zip(outputs,[opt,days,pairs,be,bp]):
            if len(df):outputs[key].append(df.assign(season=year))
    schemas={'events':['date','offset','detector','minutes'],'days':['season','date','detector','near_km'],
             'pairs':['season','date_a','date_b','eligible','far_minus_near_min'],'bounded_views':['gate_utc','sensor','upper_km'],
             'bounded_pairs':['date_a','date_b','sensor','eligible','guaranteed_separation_km']}
    for k,data in outputs.items():
        result=pd.concat(data,ignore_index=True) if data else pd.DataFrame(columns=schemas[k])
        result.to_csv(P/f'crozier_all_{k}.csv',index=False,float_format='%.6f')
    pd.DataFrame(table).to_csv(P/'crozier_year_summary.csv',index=False,float_format='%.6f')

if __name__=='__main__':summarize()
