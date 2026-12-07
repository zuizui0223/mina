"""Count image-level temporal support for each named departure roster; retain zero-support events."""
import argparse
from pathlib import Path
import pandas as pd

HERE=Path(__file__).resolve().parent

def join(rosters, offset=0):
    optical=pd.read_csv(HERE/'landsat_scenes.csv')
    optical['time']=pd.to_datetime(optical.time_utc,utc=True)
    daily=pd.read_csv(HERE/'modis_days.csv')
    daily['early']=pd.to_datetime(daily.earliest,utc=True)
    daily['late']=pd.to_datetime(daily.latest,utc=True)
    out=[]
    for file in rosters:
        departures=pd.read_csv(file)
        earlier='core_gap_minutes' in departures and 'first_5m_dive' in departures
        if earlier:
            departures=departures.rename(columns={'deployment':'bird'})
            departures['status_2']='not recorded'
        for event in departures.itertuples():
            if 'signy' not in str(event.site).lower() and 'a43' not in str(event.site).lower():
                continue
            start,stop=[pd.to_datetime(v,utc=True)+pd.Timedelta(hours=offset)
                        for v in [event.last_core,event.first_out]]
            lower=stop-pd.Timedelta(hours=24)
            before=optical[(optical.time>=lower)&(optical.time<=start)]
            same=optical[optical.time.dt.date==start.date()]
            per=daily[daily.season==event.season]
            safe=per[(per.early>=lower)&(per.late<=start)]
            today=per[per.date==start.strftime('%Y-%m-%d')]
            roster=f'{file.stem}_{event.core_gap_minutes}min' if earlier else file.stem
            out.append(dict(roster=roster,site=event.site,season=event.season,bird=event.bird,
                            assumed_utc_shift_h=offset,
                            wet_order=getattr(event,'wet_order',''),
                            has_5m=getattr(event,'status_5','')=='detected' if not earlier else pd.notna(event.first_5m_dive),
                            last_core=event.last_core,first_out=event.first_out,depth_2_status=event.status_2,
                            landsat_before=len(before),landsat_before_good=before.distance_m.notna().sum(),
                            landsat_same=len(same),landsat_same_good=same.distance_m.notna().sum(),
                            modis_before=len(safe),modis_before_good=safe.distance_m.notna().sum(),
                            modis_same_good=today.distance_m.notna().sum(),
                            modis_before_upper_bound_m=safe.candidate_m.min(),
                            modis_same_upper_bound_m=today.candidate_m.min()))
    return pd.DataFrame(out)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('roster',nargs='+',type=Path)
    a=p.parse_args()
    join(a.roster).to_csv(HERE/'observation_overlap.csv',index=False,float_format='%.5f')
    offsets=pd.concat([join(a.roster,h) for h in [-2,0,2]],ignore_index=True)
    offsets['usable_before']=(offsets.landsat_before_good+offsets.modis_before_good)>0
    offsets['usable_same']=(offsets.landsat_same_good+offsets.modis_same_good)>0
    offsets['timed_landsat']=offsets.landsat_before>0
    offsets['timed_modis']=offsets.modis_before>0
    offsets['candidate_before']=offsets.modis_before_upper_bound_m.notna()
    for field in ['wet_order','depth_2_status']:
        offsets[field]=offsets[field].fillna('')
    offsets.groupby(['roster','season','depth_2_status','wet_order','assumed_utc_shift_h']).agg(
        departures=('last_core','size'),timed_landsat=('timed_landsat','sum'),
        timed_modis=('timed_modis','sum'),usable_before=('usable_before','sum'),usable_same=('usable_same','sum'),
        partial_patch_before=('candidate_before','sum')).reset_index().to_csv(HERE/'clock_sensitivity.csv',index=False)
