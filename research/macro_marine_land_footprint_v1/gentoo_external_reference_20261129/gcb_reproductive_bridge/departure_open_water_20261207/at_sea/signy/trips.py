"""Trip-level deep-dive sequences for Signy; preserve original clock and bout definitions."""
import argparse
import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Geod

GEOD=Geod(ellps='WGS84')
GOUR=(-45.5875,-60.73055)


def gps_position(g,time,max_gap_minutes=15):
    # The position is a linear estimate between adjacent sampled surface positions.
    rounded=g.t.to_numpy(dtype='datetime64[ns]')
    i=rounded.searchsorted(time.to_datetime64())
    if i<len(g) and g.t.iat[i]==time:
        return (g.lon.iat[i],g.lat.iat[i],0.)
    if i==0 or i==len(g):
        return None
    a,b=g.iloc[i-1],g.iloc[i]
    gap=(b.t-a.t).total_seconds()
    if not 0<gap<=max_gap_minutes*60:
        return None
    portion=(time-a.t).total_seconds()/gap
    return (a.lon+(b.lon-a.lon)*portion,a.lat+(b.lat-a.lat)*portion,gap/60)


def metres(a,b):
    return GEOD.inv(a[0],a[1],b[0],b[1])[2]


def first_bout(d,gap):
    gaps=(d.start-d.end.shift()).dt.total_seconds()
    good=gaps.between(0,gap*60)
    starts=np.flatnonzero(good.iloc[1:-1].to_numpy() & good.iloc[2:].to_numpy())
    return None if not len(starts) else int(starts[0])


def durations(d,lo,hi):
    starts=d.start.clip(lower=lo,upper=hi)
    ends=d.end.clip(lower=lo,upper=hi)
    return ((ends-starts).dt.total_seconds().clip(lower=0).sum()/60)


def gps_arrival(g,origin,center,radius,lo,hi):
    """First sampled in-circle GPS fix and the preceding boundary, including time gaps."""
    cols=['t','lon','lat']
    fixes=pd.concat([origin[cols].to_frame().T,g[cols]],ignore_index=True)
    fixes['t']=pd.to_datetime(fixes.t)
    _,_,met=GEOD.inv(np.full(len(fixes),center[0]),np.full(len(fixes),center[1]),
                     fixes.lon.to_numpy(dtype=float),fixes.lat.to_numpy(dtype=float))
    inside=np.flatnonzero(met<=radius*1000)
    if not len(inside):
        return dict(gps_arrival_kind='no in-circle GPS fix')
    i=int(inside[0])
    if i==0:
        return dict(gps_arrival_kind='last land/core fix already inside',
                    gps_inside_lower_min=0.,gps_inside_upper_min=0.,max_enroute_gap_min=0.)
    t=fixes.t
    return dict(gps_arrival_kind='first observed outside-to-inside bracket',
                last_outside_fix=t.iat[i-1],first_inside_fix=t.iat[i],
                gps_inside_lower_min=max(0.,(t.iat[i-1]-hi).total_seconds()/60),
                gps_inside_upper_min=(t.iat[i]-lo).total_seconds()/60,
                max_enroute_gap_min=t.iloc[:i+1].diff().dt.total_seconds().max()/60)


def effort_patches(row,d,g,nest,patch_rows,origin):
    """Circle selection uses durations of located qualifying dive onsets only."""
    first=d.start.iat[0]
    lo,hi=row['last_land_or_core'],row['first_sea_or_out']
    ret=row['return_last_out']
    g=g[g.t.ge(hi)]
    if ret is not None:
        g=g[g.t.le(ret)]
    duration=(d.end-d.start).dt.total_seconds().to_numpy()
    loc=np.array([gps_position(g,t,30) or (np.nan,np.nan,np.nan) for t in d.start])
    for gap in (15,30):
        located=np.flatnonzero(loc[:,2]<=gap)
        if not len(located):
            for radius in (2,3,5):
                patch_rows.append(dict(**row,gps_gap_min=gap,radius_km=radius,
                                       n_dives=len(d),n_located=0,located_effort_share=0,
                                       eligible_15min=False,eligible_125min=False))
            continue
        coord=loc[located,:2]
        dur=duration[located]
        n=len(located)
        scores=np.zeros((3,n))
        km=np.array([2,3,5])
        def distances(i):
            return GEOD.inv(np.full(n,coord[i,0]),np.full(n,coord[i,1]),coord[:,0],coord[:,1])[2]/1000
        for i in range(n):
            dist=distances(i)
            scores[:,i]=(dist<=km[:,None])@dur
        frac=dur.sum()/duration.sum()
        first_loc_lag=(d.start.iat[located[0]]-first).total_seconds()/60
        prompt=first_loc_lag<=30
        for radius,score in zip(km,scores):
            # Dive durations are integral seconds. np.argmax resolves ties by first time.
            center=int(np.argmax(score))
            in_patch=distances(center)<=radius
            j=int(located[in_patch][0])
            arrival=d.start.iat[j]
            earlier_possible=np.setdiff1d(np.arange(j),located,assume_unique=True)
            earliest=d.start.iat[int(earlier_possible[0])] if len(earlier_possible) else arrival
            assigned=score[center]
            center_time=d.start.iat[int(located[center])]
            travel=gps_arrival(g,origin,coord[center],radius,lo,hi)
            patch_rows.append(dict(**row,**travel,gps_gap_min=gap,radius_km=radius,
                                   n_dives=len(d),n_located=n,located_effort_share=frac,
                                   first_qualifying_dive=first,first_located_dive_lag_min=first_loc_lag,
                                   first_dive_located=bool(located[0]==0),prompt=prompt,
                                   eligible_15min=row['complete_15min'] and frac>=.5 and n>=3 and prompt,
                                   eligible_125min=row['complete_125min'] and frac>=.5 and n>=3 and prompt,
                                   center_lon=coord[center,0],center_lat=coord[center,1],
                                   center_km_from_nest=metres(nest,coord[center])/1000,center_time=center_time,
                                   confirmed_patch_dive_time=arrival,patch_dive_km_from_nest=metres(nest,loc[j,:2])/1000,
                                   confirmed_patch_dive_lon=loc[j,0],confirmed_patch_dive_lat=loc[j,1],
                                   first_patch_dive_deep_lo_min=(earliest-first).total_seconds()/60,
                                   first_patch_dive_deep_hi_min=(arrival-first).total_seconds()/60,
                                   first_patch_dive_depart_lo_min=(earliest-hi).total_seconds()/60,
                                   first_patch_dive_depart_hi_min=(arrival-lo).total_seconds()/60,
                                   first_patch_dive_preceded_by_unlocated=bool(len(earlier_possible)),
                                   patch_dive_minutes=assigned/60,patch_share_of_located=assigned/dur.sum(),
                                   patch_registered_share_of_all=assigned/duration.sum(),
                                   patch_possible_share_of_all=(assigned+duration.sum()-dur.sum())/duration.sum()))


def measure(row,d,g,lo,hi,limit,ret_lo,ret_hi,nest,patch_rows,origin,pressure_end=None):
    r=dict(row)
    if not g.empty:
        _,_,radii=GEOD.inv(np.full(len(g),nest[0]),np.full(len(g),nest[1]),g.lon.to_numpy(),g.lat.to_numpy())
        r['outermost_observed_fix_km']=np.max(radii)/1000
    r.update(last_land_or_core=lo,first_sea_or_out=hi,date=hi.date(),reference_gap_min=(hi-lo).total_seconds()/60,
             nest_lon=nest[0],nest_lat=nest[1],return_last_out=ret_lo,return_first_land=ret_hi)
    max_gap=max(r['reference_gap_min'],(ret_hi-ret_lo).total_seconds()/60 if ret_hi is not None else np.inf)
    r['complete_15min']=max_gap<=15
    r['complete_125min']=max_gap<=125
    # Events in the unresolved start bracket may be the true first dive.
    d=d[(d.start>=lo)&(d.end<=limit)].sort_values('start').reset_index(drop=True)
    r['n_qualifying_dives_observed']=len(d)
    if d.empty:
        return r
    if (d.start.iloc[1:].reset_index(drop=True)<d.end.iloc[:-1].reset_index(drop=True)).any():
        raise ValueError('Overlapping dive labels')
    # A finite whole-trip window is essential to defining its dominant patch.
    if r['complete_125min']:
        effort_patches(dict(r),d,g,nest,patch_rows,origin)
    first=d.iloc[0]
    r['last_observed_dive_end']=d.end.iat[-1]
    if ret_lo is not None:
        r['last_dive_to_last_out_min']=(ret_lo-d.end.iat[-1]).total_seconds()/60
    r.update(first_dive=first.start,first_deep_min_lower=(first.start-hi).total_seconds()/60,
             first_deep_min_upper=(first.start-lo).total_seconds()/60)
    first_pos=gps_position(g,first.start)
    if first_pos:
        r.update(first_dive_lon=first_pos[0],first_dive_lat=first_pos[1],first_dive_fix_gap_min=first_pos[2])
    for gap in (3,10,20):
        ix=first_bout(d,gap)
        if ix is None:
            continue
        time=d.start.iat[ix]
        r[f'bout_from_first_deep_{gap}_min']=(time-first.start).total_seconds()/60
        if gap!=10:
            continue
        r.update(bout_start=time,bout_no=ix+1,depart_bout_lower_min=(time-hi).total_seconds()/60,
                 depart_bout_upper_min=(time-lo).total_seconds()/60)
        pos=gps_position(g,time)
        if pos:
            r.update(bout_lon=pos[0],bout_lat=pos[1],bout_fix_gap_min=pos[2],
                     nest_to_bout_km=metres(nest,pos)/1000)
            if r.get('outermost_observed_fix_km',0)>0:
                r['bout_fraction_of_observed_radius']=r['nest_to_bout_km']/r['outermost_observed_fix_km']
            if first_pos:
                r['first_dive_to_bout_km']=metres(first_pos,pos)/1000
    if ret_hi is not None and r['complete_125min']:
        lo_h=(ret_lo-hi).total_seconds()/3600
        hi_h=(ret_hi-lo).total_seconds()/3600
        effort=durations(d,lo,ret_hi)
        if lo_h>0:
            r.update(dive_minutes_whole=effort,whole_h_lower=lo_h,whole_h_upper=hi_h,
                     dive_duty_lower=effort/(60*hi_h),dive_duty_upper=min(1,effort/(60*lo_h)))
    horizon=first.start+pd.Timedelta(hours=6)
    firm_end=ret_lo if ret_lo is not None else limit
    coverage_end=pressure_end if pressure_end is not None else d.end.iat[-1]
    if horizon<=firm_end and horizon<=coverage_end:
        r['dive_minutes_first6h']=durations(d,first.start,horizon)
        r['dive_duty_first6h']=r['dive_minutes_first6h']/360
    if 'bottom_s' in d:
        active=d[d.bottom_s.fillna(0).gt(0)]
        ix=first_bout(active,10)
        if ix is not None:
            r['first_bottom_phase_bout_min']=(active.start.iloc[ix]-first.start).total_seconds()/60
    return r


def combined(path,prior,patch_rows):
    with zipfile.ZipFile(path) as outer:
        inner=zipfile.ZipFile(io.BytesIO(outer.read(next(n for n in outer.namelist() if n.endswith('.zip')))))
        files={Path(n).name:n for n in inner.namelist()}
        meta=pd.read_csv(inner.open(files['Signy_2008_GPS_TDR_metadata.csv']),encoding='latin1')
        rows=[]
        for _,m in meta[meta.Species=='Adelie penguin'].iterrows():
            key=m.GPS_file_name.split('GPS')[0]
            g=pd.read_csv(inner.open(files[m.GPS_file_name]));g.columns=g.columns.str.strip()
            g=g.rename(columns={'Latitude1':'lat','Longitude1':'lon'})
            g['t']=pd.to_datetime(g.Date,format='%d/%m/%Y %H:%M:%S')
            g=g[g['No.StelliteUsed'].ge(4) & g.t.between(pd.to_datetime(m.Release_Datetime,dayfirst=True),
                                                          pd.to_datetime(m.Recapture_datetime,dayfirst=True))]
            g=g.drop_duplicates(['t','lat','lon','Trip'])
            g=g.loc[~g.t.duplicated(keep=False)].sort_values('t').reset_index(drop=True)
            raw=pd.read_csv(inner.open(files[m.TDR_file_name]))
            d=pd.DataFrame(dict(start=pd.to_datetime(raw.begdesc,format='mixed'),
                                duration=raw.divetim,bottom_s=raw.botttim,max_depth=raw.maxdep))
            d=d[d.max_depth>=5].copy()
            d['end']=d.start+pd.to_timedelta(d.duration,unit='s')
            wet=g.Trip.gt(0)
            changes=np.flatnonzero(np.diff(wet.to_numpy()))+1
            for j,i in enumerate(changes):
                if not wet.iat[i] or i==0:
                    continue
                next_ix=changes[j+1] if j+1<len(changes) else len(g)
                ret_hi=g.t.iat[next_ix] if next_ix<len(g) else None
                ret_lo=g.t.iat[next_ix-1] if ret_hi is not None else None
                lo,hi=g.t.iat[i-1],g.t.iat[i]
                limit=ret_hi if ret_hi is not None else g.t.iat[-1]
                trip=g.iloc[i:next_ix]
                # Restrict to one author-labelled trip and validate zero-to-positive order.
                if trip.Trip.nunique()!=1 or g.Trip.iat[i-1]!=0:
                    raise ValueError('Unresolved trip labels')
                ref=prior[prior.deployment.eq(key) & prior.first_label_sea.eq(hi)]
                if len(ref):
                    pref=ref.sort_values('core_gap_minutes').iloc[0]
                else:
                    pref=None
                row=dict(site='A43',season=2007,stage='guard',bird=key,trip=int(g.Trip.iat[i]),
                         reference='publisher land-to-sea labels',relative_clock='single combined logger')
                r=measure(row,d,trip,lo,hi,limit,ret_lo,ret_hi,(m.Nest_lon,m.Nest_lat),patch_rows,g.iloc[i-1])
                if pref is not None and 'bout_start' in r:
                    r.update(core_last=pref.last_core,core_firstout=pref.first_out,
                             core_to_bout_lower_min=(r['bout_start']-pref.first_out).total_seconds()/60,
                             core_to_bout_upper_min=(r['bout_start']-pref.last_core).total_seconds()/60)
                rows.append(r)
        return rows


def recent(gps_path,tdr_path,old,patch_rows):
    clock=pd.read_csv(old/'depth_source'/'relative_clock_audit.csv').set_index('deployment')
    # Wider bracket table also contains all strict departures.
    exits=pd.read_csv(old/'clock_interval.csv')
    outer=zipfile.ZipFile(gps_path)
    gz=zipfile.ZipFile(io.BytesIO(outer.read('ADPE.zip'))) if 'ADPE.zip' in outer.namelist() else outer
    tz=zipfile.ZipFile(tdr_path)
    members=lambda z,end:{Path(f).name.split('_')[0]:f for f in z.namelist() if f.endswith(end)}
    gf,tf=members(gz,'_GPS.csv'),members(tz,'_TDR.csv')
    meta=pd.read_csv(gz.open(next(n for n in gz.namelist() if n.endswith('metadata.csv')))).set_index('Dep_ID')
    rows=[]
    for bird,records in exits.groupby('bird'):
        c=clock.loc[bird]
        assert c.relative_clock_supported
        g=pd.read_csv(gz.open(gf[bird])).dropna().rename(columns={'Latitude_degrees_north':'lat','Longitude_degrees_east':'lon'})
        g['t']=pd.to_datetime(g.DateTime)
        g=g.drop_duplicates(['t','lat','lon']);g=g[~g.t.duplicated(keep=False)].sort_values('t')
        raw=pd.read_csv(tz.open(tf[bird]))
        t=pd.DatetimeIndex(pd.to_datetime(raw.DateTime))-pd.Timedelta(seconds=c.early_best_lag_s)
        if not np.all(np.diff(t.to_numpy(dtype='datetime64[s]')).astype(int)==(t[1]-t[0]).total_seconds()):
            raise ValueError('Irregular records require interval-level pressure coverage checks')
        depth=pd.Series(raw['Pressure [dBars]'].to_numpy(),index=t)
        floor=depth.resample('1min').min().rolling(61,center=True,min_periods=1).quantile(.1)
        signal=depth.to_numpy()-floor.reindex(t.floor('min')).to_numpy()
        runs=np.flatnonzero(np.diff(np.r_[False,signal>=1,False])).reshape(-1,2)
        dives=[]
        for a,b in runs:
            if b==len(t) or a==0 or (t[b-1]-t[a]).total_seconds()<5:
                continue
            mx=signal[a:b].max()
            if mx>=5:
                dives.append((t[a],t[b],mx))
        d=pd.DataFrame(dives,columns=['start','end','max_depth'])
        nest=(meta.loc[bird,'Nest_longitude [deg E]'],meta.loc[bird,'Nest_latitude [deg N]'])
        if not np.isfinite(nest).all():nest=GOUR
        for trip,e in enumerate(records.itertuples(),start=1):
            lo,hi=pd.Timestamp(e.last_core),pd.Timestamp(e.first_out)
            ret_hi=pd.Timestamp(e.return_first_core) if pd.notna(e.return_first_core) else None
            ret_lo=pd.Timestamp(e.return_last_out) if ret_hi is not None else None
            # Follow the same bounded exit cohort; returned trips can exceed 12 h.
            end=ret_hi if ret_hi is not None else pd.Timestamp(e.follow_end)
            end=min(end,t.max(),g.t.max())
            if ret_hi is not None and end<ret_hi:
                ret_hi=ret_lo=None
            row=dict(site='Gourlay',season=e.season,stage=e.stage,bird=bird,trip=trip,reference='100 m GPS core exit',
                     relative_clock='validated surfacing lag')
            origin=g.loc[g.t.eq(lo)].iloc[0]
            r=measure(row,d,g[g.t.between(lo,end)],lo,hi,end,ret_lo,ret_hi,nest,patch_rows,origin,pressure_end=t.max())
            rows.append(r)
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('combined_zip','gps_zip','tdr_zip','prior_analysis','output'):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    old=a.prior_analysis
    ref=pd.read_csv(old/'external'/'signy_2008_exits.csv')
    for k in ('last_core','first_out','first_label_sea'):
        ref[k]=pd.to_datetime(ref[k])
    patch_rows=[]
    records=combined(a.combined_zip,ref,patch_rows)+recent(a.gps_zip,a.tdr_zip,old,patch_rows)
    out=pd.DataFrame(records).sort_values(['season','last_land_or_core','bird'])
    out.to_csv(a.output,index=False,float_format='%.6f')
    patch=pd.DataFrame(patch_rows)
    full_key=['site','season','bird','trip']
    patch=patch.merge(out[full_key+['bout_start','bout_lon','bout_lat']],on=full_key,validate='many_to_one')
    _,_,dist=GEOD.inv(patch.bout_lon.to_numpy(),patch.bout_lat.to_numpy(),
                       patch.center_lon.to_numpy(),patch.center_lat.to_numpy())
    patch['first_bout_to_patch_center_km']=dist/1000
    patch['first_bout_to_confirmed_patch_use_min']=(patch.confirmed_patch_dive_time-patch.bout_start).dt.total_seconds()/60
    patch.to_csv(a.output.with_name('effort_patches.csv'),index=False,float_format='%.6f')
    eligible=patch[patch.eligible_125min].copy()
    eligible['exact_patch_start']=eligible.first_patch_dive_preceded_by_unlocated.eq(False)
    eligible['exact_deep_min']=eligible.first_patch_dive_deep_hi_min.where(eligible.exact_patch_start)
    eligible['first_bout_inside']=eligible.first_bout_to_patch_center_km.le(eligible.radius_km)
    eligible['gps_bounded_crossing']=(eligible.gps_arrival_kind.eq('first observed outside-to-inside bracket')
                                       & eligible.max_enroute_gap_min.le(180))
    eligible['origin_inside']=eligible.gps_arrival_kind.eq('last land/core fix already inside')
    eligible['gps_lower']=eligible.gps_inside_lower_min.where(eligible.gps_bounded_crossing)
    eligible['gps_upper']=eligible.gps_inside_upper_min.where(eligible.gps_bounded_crossing)
    grouped=eligible.groupby(['site','season','stage','gps_gap_min','radius_km'])
    summary=grouped.agg(trips=('trip','size'),strict_boundary_trips=('eligible_15min','sum'),
                        deployments=('bird','nunique'),departure_dates=('date','nunique'),
                        exact_patch_onset_trips=('exact_patch_start','sum'),located_first_bouts=('bout_lon','count'),
                        first_bouts_inside=('first_bout_inside','sum'),median_nest_to_center_km=('center_km_from_nest','median'),
                        median_patch_share_located=('patch_share_of_located','median'),
                        median_patch_share_total_registered=('patch_registered_share_of_all','median'),
                        median_first_deep_to_patch_lower_min=('first_patch_dive_deep_lo_min','median'),
                        median_first_deep_to_patch_upper_min=('first_patch_dive_deep_hi_min','median'),
                        median_first_deep_to_patch_exact_subset_min=('exact_deep_min','median'),
                        origin_inside_trips=('origin_inside','sum'),bounded_gps_crossings=('gps_bounded_crossing','sum'),
                        median_depart_to_gps_crossing_lower_min=('gps_lower','median'),
                        median_depart_to_gps_crossing_upper_min=('gps_upper','median'),
                        median_first_bout_to_confirmed_use_min=('first_bout_to_confirmed_patch_use_min','median'))
    summary.reset_index().to_csv(a.output.with_name('patch_summary.csv'),index=False,float_format='%.6f')
    print(out.groupby('season').agg(trips=('date','size'),days=('date','nunique'),bouts=('bout_start','count'),
                                     located=('bout_lon','count'),effort=('dive_minutes_whole','count')).to_string())
