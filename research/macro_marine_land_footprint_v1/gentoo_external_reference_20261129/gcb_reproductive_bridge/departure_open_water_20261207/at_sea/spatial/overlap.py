"""Tabulate prior-image support without using response magnitudes in selecting exposure dates."""
from itertools import combinations
import numpy as np
import pandas as pd
from crozier_2223 import HERE

def main():
    trip=pd.read_csv(HERE/'trips.csv',parse_dates=['last_core','first_offshore'])
    a=pd.read_csv(HERE/'feeding_areas.csv')
    primary=a[(a.training=='whole')&(a.radius_km==3)]
    trip=trip.merge(primary[['trip','high_support']],on='trip',validate='one_to_one')
    trip['bounded_F']=(trip.departure_width_min<=180)&(trip.first_F_fix_gap_min<=180)&trip.observed_prior_dive_or_id1
    trip['date']=trip.last_core.dt.strftime('%Y-%m-%d')
    trip['same_date']=trip.date.eq(trip.first_offshore.dt.strftime('%Y-%m-%d'))
    s=pd.read_csv(HERE/'s2_openings.csv',parse_dates=['t0','t1'])
    s=s.rename(columns={'group':'scene'})
    j=s.merge(trip,left_on='anchor',right_on='trip')
    j=j[j.t1.le(j.last_core)&j.t0.ge(j.first_offshore-pd.Timedelta(days=1))]
    s=j.assign(sensor='Sentinel-2',geometry_primary=True,terrain_qualified=True,visible=j.qa_ok,
               time_utc=j.t1)
    l=pd.read_csv(HERE/'landsat_prior.csv',parse_dates=['time_utc'])
    # Use original terrain check thresholds with support in >=2 of three reference days.
    q=pd.read_csv(HERE/'terrain_checks.csv')
    qualified={}
    for scene,f in q.groupby('scene'):
        supported=f[f.independent_blocks>=4]
        qualified[scene]=(len(supported)>=2 and (supported.median_shift_m.le(60)&supported.q90_shift_m.le(90)).all())
    l=l.merge(trip,left_on='anchor',right_on='trip')
    l=l.assign(sensor='Landsat',geometry_primary=l.geometry_ok,terrain_qualified=l.scene.map(qualified).eq(True),
                visible=l.clear_fraction.ge(.8)&l.inner_fraction.ge(.9))
    cols=['anchor','sensor','scene','time_utc','date','same_date','geometry_primary','terrain_qualified','visible',
          'clear_fraction','inner_fraction','lower_m','upper_m','bounded_F','high_support','inside_prior_guard_window']
    avail=pd.concat([s[cols],l[cols]],ignore_index=True).sort_values(['anchor','sensor','time_utc'])
    avail.to_csv(HERE/'prior_images.csv',index=False,float_format='%.5f')
    coverage=[]
    examples=[]
    env=pd.read_csv(HERE.parent/'coarse_days.csv')
    env=env[env.site.eq('Crozier')].set_index('date')
    for cohort,sub in [('all',trip),('provisioning window',trip[trip.inside_prior_guard_window]),
                       ('bounded first source F',trip[trip.bounded_F]),('strong geographic arrival',trip[trip.high_support]),
                       ('provisioning strong geographic arrival',trip[trip.high_support&trip.inside_prior_guard_window])]:
        base=avail[avail.anchor.isin(sub.trip)]
        for method,geo in [('source geometry','geometry_primary'),('with relative terrain check','terrain_qualified')]:
            for sensor in ['Sentinel-2','Landsat']:
                ff=base[base.sensor.eq(sensor)]
                usable=ff[ff.visible & ff[geo] & ff.upper_m.notna()]
                best=usable[usable.same_date].sort_values('time_utc').groupby('anchor',sort=False).tail(1)
                days=best.groupby('date').agg(lower=('lower_m','mean'),upper=('upper_m','mean'),
                             images=('scene',lambda s:set(s))).join(env[['sic']])
                contrasts=0
                for u,v in combinations(days.index,2):
                    x,y=days.loc[u],days.loc[v]
                    if set(x.images)&set(y.images) or abs((pd.Timestamp(u)-pd.Timestamp(v)).days)>7:continue
                    if not np.isfinite(x.sic+y.sic) or abs(x.sic-y.sic)>5:continue
                    delta=max(x.lower-y.upper,y.lower-x.upper)
                    # 90 m positional allowance for each time point is conservative for both sensors.
                    if delta>=1180:contrasts+=1
                    examples.append(dict(cohort=cohort,method=method,sensor=sensor,date1=u,date2=v,
                                     sic1=x.sic,sic2=y.sic,guaranteed_gap_m=delta))
                coverage.append(dict(cohort=cohort,method=method,sensor=sensor,
                     excursions=len(sub),deployments=sub.deployment.nunique(),excursion_dates=sub.date.nunique(),
                     with_prior=ff.anchor.nunique(),prior_scenes=ff.scene.nunique(),
                     eligible_observed=usable.anchor.nunique(),eligible_unambiguous_days=len(days),
                     contrasts_min_1km_with_positional_margin=contrasts))
    pd.DataFrame(coverage).to_csv(HERE/'optical_support.csv',index=False)
    pd.DataFrame(examples,columns=['cohort','method','sensor','date1','date2','sic1','sic2','guaranteed_gap_m']).to_csv(HERE/'candidate_day_pairs.csv',index=False,float_format='%.5f')
if __name__=='__main__':
    main()
