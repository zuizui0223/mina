"""Observed transit to each excursion's objectively most-used geographic feeding neighbourhood."""
import numpy as np
import pandas as pd
from crozier_2223 import HERE,CACHE,DIV,POS,GEOD,minutes,distances

def enclosing(g,ds):
    ticks=g.t.astype('int64').to_numpy()
    ts=ds[['begdesc','Datetime_UTC']].astype('int64').to_numpy()
    lo=np.searchsorted(ticks,ts.min(axis=1),side='right')-1
    hi=np.searchsorted(ticks,ts.max(axis=1),side='left')
    ok=(lo>=0)&(hi<len(ticks))
    gap=np.full(len(ds),np.nan)
    gap[ok]=(ticks[hi[ok]]-ticks[lo[ok]])/(60e9)
    return gap

def main():
    trips=pd.read_csv(HERE/'trips.csv',parse_dates=['last_core','first_offshore','next_core','first_observed_dive'])
    gps=pd.read_csv(CACHE/POS)
    gps['t']=pd.to_datetime(gps.datetime,utc=True)
    div=pd.read_csv(CACHE/DIV)
    for col in ['begdesc','enddive','Datetime_UTC']:div[col]=pd.to_datetime(div[col],utc=True)
    result=[]
    for trip in trips.itertuples():
        g=gps[gps.DeployId.eq(trip.deployment[:3])].sort_values('t')
        f=div[div.DeployId.eq(trip.deployment)&div.divetype.eq('F')&
              div.begdesc.ge(trip.last_core)&div.enddive.le(trip.next_core)].sort_values('begdesc').copy()
        assert len(f)==trip.n_F
        f['gap_min']=enclosing(g,f)
        q=f[f.gap_min<=180].copy()
        full=q.divetim.sum()/f.divetim.sum()
        for training in ['whole','last_half']:
            train=q if training=='whole' else q[q.begdesc>=f.begdesc.quantile(.5)]
            for radius in [2,3,5]:
                row=dict(trip=trip.trip,deployment=trip.deployment,training=training,radius_km=radius,
                    total_F=len(f),locatable_F=len(q),locatable_F_time_fraction=full,
                    training_F=len(train),training_fraction_F_minutes=train.divetim.sum()/f.divetim.sum(),
                    arrival_bracketed=False,high_support=False)
                if train.empty:
                    result.append(row);continue
                # One candidate centre per distinct interpolated location. Tie resolved by earliest training F.
                locs=train.groupby(['Longitude','Latitude'],sort=False).divetim.sum().reset_index()
                x=locs.Longitude.to_numpy();y=locs.Latitude.to_numpy()
                d=np.vstack([distances(a,b,x,y) for a,b in zip(x,y)])
                scores=(d<=radius)@locs.divetim.to_numpy()
                best=scores.argmax()
                lon,lat=x[best],y[best]
                rng=distances(lon,lat,q.Longitude.to_numpy(),q.Latitude.to_numpy())
                patch=q[rng<=radius]
                first=patch.iloc[0]
                seg=g[g.t.between(trip.last_core,trip.next_core)].reset_index(drop=True)
                dg=distances(lon,lat,seg.Longitude.to_numpy(),seg.Latitude.to_numpy())
                hits=np.flatnonzero(dg<=radius)
                row.update(patch_lon=lon,patch_lat=lat,
                    center_from_core_km=float(distances(lon,lat,np.array([trip.origin_lon]),np.array([trip.origin_lat]))[0]),
                    F_in_patch=len(patch),F_minutes_in_patch=patch.divetim.sum()/60,
                    patch_fraction_locatable_F_minutes=patch.divetim.sum()/q.divetim.sum(),
                    first_F_in_patch=first.begdesc,first_F_after_first_observed_dive_min=minutes(trip.first_observed_dive,first.begdesc),
                    first_F_after_exit_lo_min=max(0,minutes(trip.first_offshore,first.begdesc)),
                    first_F_after_exit_hi_min=minutes(trip.last_core,first.begdesc),
                    first_F_patch_enclosing_gap_min=first.gap_min,n_gps_fixes_inside=len(hits),
                    colony_origin_in_patch=dg[0]<=radius,arrival_bracketed=False,high_support=False)
                if len(hits) and hits[0]>0:
                    i=hits[0]
                    t0,t1=seg.t[i-1],seg.t[i]
                    previous_gaps=seg.t[:i+1].diff().dt.total_seconds().max()/60
                    # If near-colony fix inside patch or later long raw gaps, keep metrics but flag.
                    legit=(minutes(t0,t1)<=180)
                    row.update(arrival_last_outside=t0,arrival_first_inside=t1,
                        gps_entry_bracket_min=minutes(t0,t1),max_enroute_gap_min=previous_gaps,
                        gps_arrival_after_exit_lo_min=max(0,minutes(trip.first_offshore,t0)),
                        gps_arrival_after_exit_hi_min=minutes(trip.last_core,t1),
                        gps_arrival_after_first_dive_lo_min=minutes(trip.first_observed_dive,t0),
                        gps_arrival_after_first_dive_hi_min=minutes(trip.first_observed_dive,t1),
                        arrival_bracketed=legit,
                        high_support=(full>=.5 and len(train)>=3 and legit and previous_gaps<=180 and trip.departure_width_min<=180))
                result.append(row)
    pd.DataFrame(result).to_csv(HERE/'feeding_areas.csv',index=False,float_format='%.5f')

if __name__=='__main__':
    main()
