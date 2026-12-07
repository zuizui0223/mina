"""Extract GPS-delimited offshore excursions and source-classified dive effort from public Crozier data."""
from pathlib import Path
from tempfile import gettempdir
from concurrent.futures import ThreadPoolExecutor
import hashlib
import time
import fiona
import numpy as np
import pandas as pd
import requests
from pyproj import Transformer,Geod
from shapely.geometry import shape,Point
from shapely.ops import unary_union

HERE=Path(__file__).resolve().parent
CACHE=Path(gettempdir())/'mina-entry-ext'
CAT='https://xa1dj38zu1.execute-api.us-east-2.amazonaws.com/'
GEOD=Geod(ellps='WGS84')
MAP='Schmidt_etal_2021_SciRep'
P2P='NSF-ANT-2040048'
POS='croz_2223_lotek_positions_filtered.csv'
DIV='Lotek_divelocs_interp_60min_v2023-07-20.csv'
ALL='penguin_dive_data_with_ID_combined.csv'
SHP='croz_all_subcol_boundaries_2014'
def get(path,name):
    p=CACHE/name
    if not p.exists():
        j=requests.get(CAT,params={'path':'AllData/'+path+'/','_':str(time.time())},timeout=50)
        j.raise_for_status()
        r=next(a for a in j.json()['files'] if a['key'].endswith('/'+name))
        b=requests.get(r['url'],timeout=90)
        b.raise_for_status()
        p.write_bytes(b.content)
    return p

def distances(lon,lat,x,y):
    return GEOD.inv(np.full_like(x,lon),np.full_like(y,lat),x,y)[2]/1000

def minutes(a,b):
    return (b-a).total_seconds()/60

def main():
    CACHE.mkdir(exist_ok=True)
    sources=[(MAP,SHP+ext) for ext in ('.shp','.shx','.prj','.dbf')]
    sources += [(P2P+'/data',i) for i in (POS,DIV,ALL)]
    sources += [(P2P+'/code',i) for i in ('diveStats_Lotek.R','Lotek_match_nearest_dive_locs_interp.R')]
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda s:get(*s),sources))
    pd.DataFrame([dict(key='AllData/'+p+'/'+n,sha256=hashlib.sha256((CACHE/n).read_bytes()).hexdigest()) for p,n in sources]).to_csv(HERE/'source_files.csv',index=False)
    gps=pd.read_csv(CACHE/POS)
    div=pd.read_csv(CACHE/DIV)
    allf=pd.read_csv(CACHE/ALL)
    core=250
    assert gps.include.eq(1).all() and not gps.duplicated(['DeployId','datetime']).any()
    assert not div.duplicated(['DeployId','did']).any()
    assert (allf.divetype=='F').all()
    for data in [div,allf]:
        for col in ['begdesc','enddive','Datetime_UTC']:
            data[col]=pd.to_datetime(data[col],utc=True,format='mixed')
    assert (div.begdesc-div.Datetime_UTC).dt.total_seconds().div(3600).sub(div.tdiff).abs().max()<1e-10
    fkeys=['DeployId','begdesc']
    lotek_f=div[div.divetype.eq('F')]
    check=lotek_f.merge(allf,on=fkeys,suffixes=('_lotek','_usap'),validate='one_to_one')
    assert (check.maxdep_lotek-check.maxdep_usap).abs().max()<1e-8 and len(check)==len(lotek_f)
    with fiona.open(CACHE/(SHP+'.shp')) as f:
        trans=Transformer.from_crs(4326,f.crs_wkt,always_xy=True)
        polygons=unary_union([shape(r.geometry) for r in f if r.geometry])
    x,y=trans.transform(gps.Longitude,gps.Latitude)
    gps['core_range']=[polygons.distance(Point(a,b)) for a,b in zip(x,y)]
    gps['t']=pd.to_datetime(gps.datetime,utc=True)
    gps['DeployId']=gps.DeployId+'C2223'
    out=[]
    for dep,d in div.sort_values('begdesc').groupby('DeployId'):
        g=gps[gps.DeployId.eq(dep)].sort_values('t').reset_index(drop=True)
        near=np.flatnonzero(g.core_range<=core)
        for a,z in zip(near[:-1],near[1:]):
            seg=g.iloc[a:z+1]
            offshore=seg[seg.core_range>=1000]
            if len(offshore)<2 or seg.core_range.max()<2000:
                continue
            t0,t1,end=g.t[a],offshore.t.iloc[0],g.t[z]
            ds=d[d.begdesc.between(t0,end)&d.enddive.le(end)]
            fs=ds[ds.divetype.eq('F')]
            if ds.empty or fs.empty:
                continue
            s=ds.iloc[0]
            f=fs.iloc[0]
            lon,lat=g.Longitude[a],g.Latitude[a]
            rng=distances(lon,lat,fs.Longitude.to_numpy(),fs.Latitude.to_numpy())
            xx=float(f.Longitude);yy=float(f.Latitude)
            left=g[g.t.le(min(f.Datetime_UTC,f.begdesc))]
            right=g[g.t.ge(max(f.Datetime_UTC,f.begdesc))]
            assert len(left) and len(right)
            raw_left=left.iloc[-1]; raw_right=right.iloc[0]
            # Is the dive spatially supported at original sampling resolution?
            fixgap=minutes(raw_left.t,raw_right.t)
            preceding=d[d.begdesc<t0].tail(1)
            identifiable=len(preceding)>0 or s.did==1
            direct=minutes(t0,t1)
            first_range=float(rng[0])
            duration=minutes(t0,end)/60
            overnight=seg.t.diff().dt.total_seconds().max()/3600
            # Descriptive initiation of concentrated effort, 3 feeding dives in 30 min.
            start_bout=fs[fs.begdesc.shift(-2).sub(fs.begdesc).le(pd.Timedelta(minutes=30))]
            fb=start_bout.iloc[0] if len(start_bout) else None
            gaps_raw=np.diff(ds.did.to_numpy())
            out.append(dict(trip=f'{dep}_{t0:%m%dT%H%M}',deployment=dep,origin_lon=lon,origin_lat=lat,
              last_core=t0,first_offshore=t1,last_offshore=offshore.t.iloc[-1],next_core=end,
              departure_width_min=direct,return_width_min=minutes(offshore.t.iloc[-1],end),gps_max_gap_hr=overnight,
              gps_fixes=len(seg),core_distance_m=g.core_range[a],max_from_colony_km=seg.core_range.max()/1000,
              first_observed_dive=s.begdesc,first_F=f.begdesc,first_F_end=f.enddive,
              first_F_longitude=xx,first_F_latitude=yy,first_F_spacetime=f.Datetime_UTC,
              first_F_raw_before=raw_left.t,first_F_raw_after=raw_right.t,first_F_fix_gap_min=fixgap,
              first_F_source_time_delta_min=f.tdiff*60,first_F_range_km=first_range,
              first_F_from_last_core_min=minutes(t0,f.begdesc),first_F_from_first_dive_min=minutes(s.begdesc,f.begdesc),
              first_F_from_exit_lower_min=max(0,minutes(t1,f.begdesc)),
              first_F_from_exit_upper_min=minutes(t0,f.begdesc),
              first_sustained_F=fb.begdesc if fb is not None else pd.NaT,
              sustained_from_first_dive_min=minutes(s.begdesc,fb.begdesc) if fb is not None else np.nan,
              n_dives=len(ds),n_F=len(fs),n_E=ds.divetype.eq('E').sum(),n_O=ds.divetype.eq('O').sum(),
              observed_dives_minutes=ds.divetim.sum()/60,foraging_dive_minutes=fs.divetim.sum()/60,
              foraging_bottom_minutes=fs.botttim.sum()/60,
              median_F_depth_m=fs.maxdep.median(),median_F_range_km=np.median(rng),
              first_last_dive_span_hr=minutes(s.begdesc,ds.enddive.iloc[-1])/60,
              max_between_dives_hr=(ds.begdesc-ds.enddive.shift()).dt.total_seconds().max()/3600,
              count_F_per_dive_span_hr=len(fs)/(minutes(s.begdesc,ds.enddive.iloc[-1])/60),
              observed_prior_dive_or_id1=identifiable,missing_internal_dive_ids=np.sum(np.maximum(0,gaps_raw-1)),
              hours_between_core_fixes=duration,entered_breeding_calendar=t0>=pd.Timestamp('2022-12-16T00:00Z'),
              inside_prior_guard_window=pd.Timestamp('2022-12-21T00:00Z')<=t0<pd.Timestamp('2023-01-16T00:00Z')))
    result=pd.DataFrame(out).sort_values('last_core')
    result.to_csv(HERE/'trips.csv',index=False,float_format='%.5f')
    print('candidate',len(result),result.deployment.nunique())
    print('depart<=180',sum(result.departure_width_min<=180),'first loc <=180',sum(result.first_F_fix_gap_min<=180),'prior source',sum(result.observed_prior_dive_or_id1),'all id contiguous',sum(result.missing_internal_dive_ids==0))
    print('region',result[['origin_lon','origin_lat']].agg(['min','max']))
if __name__=='__main__':
    main()
