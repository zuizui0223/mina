"""Leave out whole breeding seasons; assess a one-feature extension on identical dates."""
from pathlib import Path
import numpy as np
import pandas as pd
from match_days import records

ROOT=Path(__file__).resolve().parent

def design(days, extended):
    columns=[np.ones(len(days)),days.sic.to_numpy()/100,days.phenology.to_numpy()/30]
    if extended: columns.append(np.log1p(days.prior_km.to_numpy()))
    return np.column_stack(columns)

def main():
    env=pd.read_csv(ROOT/'coarse_days.csv')
    rows=[]
    endpoints={'Crozier':['first_to_bout_min','F_h_per_24span'],'Petrels':['feed_h_per_day']}
    for site,trips,metrics in records():
        if site not in endpoints:continue
        for metric in endpoints[site]:
            days=(trips.groupby(['season','date','bird'])[metric].mean().groupby(['season','date']).mean()
                  .reset_index().merge(env[env.site.eq(site)],on='date',validate='one_to_one')
                  .dropna(subset=['prior_km','sic',metric]))
            days['phenology']=(pd.to_datetime(days.date)-pd.to_datetime(days.season.astype(str)+'-12-01')).dt.days
            for year,test in days.groupby('season'):
                train=days[days.season.ne(year)]
                full=design(train,True)
                if len(train)<=full.shape[1] or np.linalg.matrix_rank(full)!=full.shape[1]:continue
                inside=np.ones(len(test),bool)
                for v in ['prior_km','sic','phenology']:
                    inside &= test[v].between(train[v].min(),train[v].max()).to_numpy()
                pred=[]
                for flag in [False,True]:
                    X=design(train,flag)
                    coef=np.linalg.lstsq(X,train[metric],rcond=None)[0]
                    pred.append(design(test,flag)@coef)
                for date,value,b,e,within in zip(test.date,test[metric],*pred,inside):
                    rows.append(dict(site=site,metric=metric,season=year,date=date,actual=value,base=b,with_distance=e,
                                within_marginal_training_ranges=within,train_days=len(train)))
    obs=pd.DataFrame(rows)
    obs.to_csv(ROOT/'heldout_dates.csv',index=False,float_format='%.6f')
    summary=[]
    for label,g in [('all held-out days',obs),('within training ranges',obs[obs.within_marginal_training_ranges])]:
        for (site,metric),h in g.groupby(['site','metric']):
            h=h.assign(e0=(h.base-h.actual).abs(),e1=(h.with_distance-h.actual).abs())
            rates=h.groupby('season')[['e0','e1']].mean()
            summary.append(dict(site=site,metric=metric,scope=label,dates=len(h),seasons=len(rates),
                             baseline_MAE=rates.e0.mean(),local_MAE=rates.e1.mean(),improved_seasons=(rates.e1<rates.e0).sum()))
    pd.DataFrame(summary).to_csv(ROOT/'heldout_summary.csv',index=False,float_format='%.6f')
if __name__=='__main__':
    main()
