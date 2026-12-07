"""Test transfer of a published-dive time budget to the separate 2022/23 Crozier deployment series."""
from pathlib import Path
import numpy as np
import pandas as pd
from hindcast import design

root=Path(__file__).resolve().parent

def averaged(frame,env):
    d=(frame.groupby(['season','date','bird']).rate.mean().groupby(['season','date']).mean()
       .reset_index().merge(env,on='date',validate='one_to_one').dropna(subset=['sic','prior_km','rate']))
    d['phenology']=(pd.to_datetime(d.date)-pd.to_datetime(d.season.astype(str)+'-12-01')).dt.days
    return d

def main():
    env=pd.read_csv(root/'coarse_days.csv').query("site=='Crozier'")
    old=pd.read_csv(root/'crozier/feeding_bouts.csv').query("time_axis=='original' and status=='observed'").copy()
    old['rate']=24*old.published_f_seconds/old.published_span_s
    old['date']=old.gate_utc.str[:10]
    train=averaged(old,env)
    new=pd.read_csv(root/'spatial/trips.csv')
    new=new[new.inside_prior_guard_window & new.last_core.str[:10].eq(new.first_offshore.str[:10])].copy()
    new['rate']=.4*new.foraging_dive_minutes/new.first_last_dive_span_hr
    new['date']=new.last_core.str[:10]
    new['season']=2022
    new['bird']=new.deployment
    assert train.rate.between(0,24).all() and new.rate.between(0,24).all()
    rows=[]
    for cohort,h in [('seasonal window',new),('earlier dive or first source ID',new[new.observed_prior_dive_or_id1])]:
        test=averaged(h,env)
        for flag,label in [(False,'baseline'),(True,'with_distance')]:
            weights=np.linalg.lstsq(design(train,flag),train.rate,rcond=None)[0]
            test[label]=design(test,flag)@weights
        test['inside_marginal_ranges']=np.logical_and.reduce([test[col].between(train[col].min(),train[col].max()) for col in ['sic','prior_km','phenology']])
        test['cohort']=cohort
        rows.append(test)
    all_days=pd.concat(rows)
    all_days.to_csv(root/'later_season_dates.csv',index=False,float_format='%.6f')
    summary=[]
    for label,frame in all_days.groupby('cohort'):
        for scope,g in [('all days',frame),('within training ranges',frame[frame.inside_marginal_ranges])]:
            summary.append(dict(cohort=label,scope=scope,days=len(g),train_days=len(train),
                         baseline_MAE=(g.baseline-g.rate).abs().mean(),local_MAE=(g.with_distance-g.rate).abs().mean()))
    pd.DataFrame(summary).to_csv(root/'later_season_scores.csv',index=False,float_format='%.6f')

if __name__=='__main__':
    main()
