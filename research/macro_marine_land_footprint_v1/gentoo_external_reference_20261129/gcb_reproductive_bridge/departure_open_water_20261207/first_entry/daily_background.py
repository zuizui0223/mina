"""Daily broad sea-ice coverage, independent of high-resolution coastal classification."""
import argparse
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from pyproj import Geod
import requests
import xarray as xr

ROOT='https://thredds.met.no/thredds/fileServer/osisaf/met.no/reprocessed/ice/conc_450a_files'
CENTERS={'Gourlay':(-45.58797,-60.73055),'A43':(-45.5855,-60.72755),'Crozier':(169.2,-77.45)}

def get(day,cache):
    name=f'ice_conc_sh_ease2-250_cdr-v3p0_{day:%Y%m%d}1200.nc'
    url=f'{ROOT}/{day:%Y/%m}/{name}'
    file=cache/name
    if not file.exists():
        for attempt in range(3):
            try:
                r=requests.get(url,timeout=30)
                r.raise_for_status()
                if not r.content.startswith((b'CDF',b'\x89HDF')):
                    raise ValueError('Expected a NetCDF response')
                file.write_bytes(r.content)
                break
            except (requests.RequestException,ValueError):
                if attempt==2:raise
    return day,file,url

def collect(days,cache,sites):
    cache.mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        files=list(pool.map(lambda t:get(t,cache),sorted(set(days))))
    rows=[]
    geod=Geod(ellps='WGS84')
    rings={}
    for day,file,url in files:
        with xr.open_dataset(file,decode_timedelta=False) as ds:
            lon,lat=ds.lon.values,ds.lat.values
            sic,flag=ds.ice_conc.values.squeeze(),ds.status_flag.values.squeeze()
            for site in sites:
                if site not in rings:
                    x,y=CENTERS[site]
                    dist=geod.inv(np.full_like(lon,x),np.full_like(lat,y),lon,lat)[2]/1000
                    rings[site]=(dist>=25)&(dist<=100)
                ring=rings[site]
                flags=np.nan_to_num(flag,nan=3).astype(int)
                ocean=ring&((flags&3)==0)
                observed=ocean&((flags&(32|64))==0)&np.isfinite(sic)&(sic>=0)&(sic<=100)
                n=int(observed.sum())
                coverage=n/ocean.sum() if ocean.any() else 0
                rows.append(dict(site=site,date=day.date(),cells=n,ocean=int(ocean.sum()),coverage=coverage,
                                 sic=float(sic[observed].mean()) if coverage>=.8 else np.nan,
                                 url=url,sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
    return pd.DataFrame(rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ['events','cache','output']:p.add_argument(k,type=Path)
    p.add_argument('--additional-window',nargs=2,action='append',default=[])
    p.add_argument('--sites',nargs='+',choices=list(CENTERS),default=['A43','Gourlay'])
    p.add_argument('--window-only',action='store_true')
    a=p.parse_args()
    dates=set() if a.window_only else set(pd.to_datetime(pd.read_csv(a.events).last_core).dt.normalize())
    for start,end in a.additional_window:
        dates.update(pd.date_range(start,end))
    collect(dates,a.cache,a.sites).to_csv(a.output,index=False,float_format='%.7f')
