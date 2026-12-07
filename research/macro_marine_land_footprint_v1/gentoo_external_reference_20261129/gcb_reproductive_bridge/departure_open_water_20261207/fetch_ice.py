"""Download public daily ASI v5.4 concentration GeoTIFFs, retaining their hashes."""
import argparse
import hashlib
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

def fetch_one(item):
    date, directory = item
    if date < pd.Timestamp('2002-06-01'):
        return [date.date(), 'before AMSR-E', '', '']
    amsre = date < pd.Timestamp('2011-10-05')
    if not amsre and date < pd.Timestamp('2012-08-01'):
        return [date.date(), 'sensor gap', '', '']
    sensor = 'amsre' if amsre else 'amsr2'
    prefix = 'asi-' if amsre else 'asi-AMSR2-'
    month = 'jan feb mar apr may jun jul aug sep oct nov dec'.split()[date.month - 1]
    name = f'{prefix}s6250-{date:%Y%m%d}-v5.4.tif'
    url = f'https://data.seaice.uni-bremen.de/{sensor}/asi_daygrid_swath/s6250/{date.year}/{month}/Antarctic/{name}'
    path = directory / f'{date:%Y%m%d}.tif'
    for attempt in range(3):
        try:
            if not path.exists():
                r = requests.get(url, timeout=35)
                if r.status_code == 404:
                    return [date.date(), '404', url, '']
                r.raise_for_status()
                if r.content[:4] not in (b'II*\0', b'MM\0*'):
                    raise ValueError('Response is not TIFF')
                path.write_bytes(r.content)
            return [date.date(), 'ok', url, hashlib.sha256(path.read_bytes()).hexdigest()]
        except (ValueError, requests.RequestException) as exc:
            error = str(exc)
            time.sleep(attempt + 1)
    return [date.date(), error, url, '']

def download(dates, directory):
    directory.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(fetch_one, [(d, directory) for d in sorted(set(dates))]))
    return pd.DataFrame(rows, columns=['date', 'status', 'url', 'sha256'])

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--trip-dates', type=Path)
    args = parser.parse_args()
    if args.trip_dates:
        days = pd.to_datetime(pd.read_csv(args.trip_dates).date.unique())
        dates = {day - pd.Timedelta(days=lag) for day in days for lag in (0, 1, 2)}
    else:
        dates = [day for y in range(2002, 2010) for day in pd.date_range(f'{y}-12-18', f'{y+1}-01-07')]
    result = download(dates, args.directory)
    result.to_csv(args.manifest, index=False)
    print(result.status.value_counts())
