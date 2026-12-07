"""Create private trip records from the Crozier workbook and BAS Adélie ZIP."""
import argparse
import io
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Geod

GEOD = Geod(ellps="WGS84")
# Crozier from Lescroel et al.; Gourlay from rounded field nest coordinates.
SITES = {'Crozier': (169.2, -77.45), 'Signy': (-45.5875, -60.73055)}

def crozier(path, use_reported_duration=False):
    data = pd.read_excel(path)
    counts = {'source_rows': len(data)}
    for i in (1, 2):
        data[f't{i}'] = pd.to_datetime(data[f'DATE{i}'].dt.strftime('%Y-%m-%d') + ' ' +
                                       data[f'TIME{i}'].astype(str), format='mixed', errors='coerce')
    data = data.loc[data.DIR1.str.strip().eq('out') & data.DIR2.str.strip().eq('in')].copy()
    counts['out_in'] = len(data)
    start = pd.to_datetime(data.YEAR.astype(str) + '-12-21')
    data = data.loc[(data.t1 >= start) & (data.t1 < start + pd.Timedelta(days=18))].copy()
    counts['date_window'] = len(data)
    data = data.loc[data.BR.eq(1) & (data.CHICK.isin([1, 2]) | data.CRECHE.isin([1, 2]))].copy()
    counts['chick_confirmed'] = len(data)
    data['hours'] = (data.t2 - data.t1).dt.total_seconds() / 3600
    if use_reported_duration:
        data['hours'] = 24 * data.DURATION2
        data = data.loc[data.hours.gt(0)]
        counts['positive_reported_duration'] = len(data)
    else:
        data = data.loc[data.hours.gt(0) & data.hours.sub(24 * data.DURATION2).abs().le(0.13)]
        counts['duration_agrees'] = len(data)
    data = data.drop_duplicates(['ID', 't1', 't2'])
    counts['unique_trips'] = len(data)
    return pd.DataFrame(dict(site='Crozier', season=data.YEAR, stage='provisioning', bird=data.ID,
                             date=data.t1.dt.strftime('%Y-%m-%d'), hours=data.hours)), counts

def dist(lon, lat, xs, ys):
    return GEOD.inv(np.full(len(xs), lon), np.full(len(xs), lat), xs, ys)[2] / 1000

def signy(path):
    z = zipfile.ZipFile(path)
    if 'ADPE.zip' in z.namelist():
        z = zipfile.ZipFile(io.BytesIO(z.read('ADPE.zip')))
    meta = pd.read_csv(z.open(next(n for n in z.namelist() if n.endswith('metadata.csv')))).set_index('Dep_ID')
    counts = Counter(metadata_deployments=len(meta))
    rows = []
    for name in sorted(n for n in z.namelist() if n.endswith('_GPS.csv')):
        counts['tracks'] += 1
        bird = Path(name).name.split('_')[0]
        row = meta.loc[bird]
        stage = str(row['Stage [a]']).strip().lower()
        if stage not in ('guard', 'creche'):
            continue
        counts['chick_stage_tracks'] += 1
        fixes = pd.read_csv(z.open(name)).dropna().drop_duplicates()
        fixes['time'] = pd.to_datetime(fixes.DateTime)
        fixes = fixes.sort_values('time')
        if fixes.time.duplicated().any():
            counts['ambiguous_time_tracks'] += 1
            continue
        lon, lat = fixes.Longitude_degrees_east.to_numpy(), fixes.Latitude_degrees_north.to_numpy()
        anchor = [row['Nest_longitude [deg E]'], row['Nest_latitude [deg N]']]
        if not np.isfinite(anchor).all():
            anchor = [lon[0], lat[0]]
            if dist(*anchor, lon[-1:], lat[-1:])[0] > 1:
                counts['unverified_first_fix'] += 1
                continue
        if GEOD.inv(*SITES['Signy'], *anchor)[2] > 1000:
            counts['different_anchor'] += 1
            continue
        counts['anchored_tracks'] += 1
        km = dist(*anchor, lon, lat)
        time = fixes.time.reset_index(drop=True)
        offshore = km > 1
        changes = np.flatnonzero(np.diff(offshore)) + 1
        for first, last in zip(changes[:-1], changes[1:]):
            if not offshore[first] or last-first < 2 or km[first:last].max() < 2:
                continue
            counts['bounded_excursions'] += 1
            if time.iloc[first-1:last+1].diff().max() > pd.Timedelta(hours=2):
                continue
            start = time[first-1] + (time[first]-time[first-1])/2
            end = time[last-1] + (time[last]-time[last-1])/2
            rows.append(('Signy', start.year - int(start.month < 7), stage, bird,
                         start.strftime('%Y-%m-%d'), (end-start).total_seconds()/3600))
    counts['unique_trips'] = len(rows)
    return pd.DataFrame(rows, columns=['site','season','stage','bird','date','hours']), counts

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for arg in ('workbook', 'signy_zip', 'private_trips', 'audit'):
        p.add_argument(arg, type=Path)
    p.add_argument('--reported-duration', action='store_true', help='Sensitivity only: use source DURATION2')
    a = p.parse_args()
    c, count_c = crozier(a.workbook, a.reported_duration)
    s, count_s = signy(a.signy_zip)
    trips = pd.concat([c,s])
    trips.to_csv(a.private_trips,index=False)
    pd.DataFrame([(site,k,v) for site,counts in [('Crozier',count_c),('Signy',count_s)]
                  for k,v in counts.items()],columns=['site','filter','n']).to_csv(a.audit,index=False)
    print(trips.groupby(['site','season']).hours.agg(['count','median']).to_string())
