"""Inventory BAS Adélie GPS and pressure archives without distributing raw fixes."""
import argparse
import hashlib
import io
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd


def deployed_files(archive, kind):
    paths = [name for name in archive.namelist() if name.endswith('_' + kind + '.csv')]
    index = {Path(name).name.split('_')[0]: name for name in paths}
    assert len(index) == len(paths)
    return index


def source_meta(archive):
    member = next(n for n in archive.namelist() if n.endswith('metadata.csv'))
    return pd.read_csv(archive.open(member), dtype=str).set_index('Dep_ID').sort_index()


def audit(tdr_file, gps_file):
    with zipfile.ZipFile(tdr_file) as tdr, zipfile.ZipFile(gps_file) as outer:
        gps = zipfile.ZipFile(io.BytesIO(outer.read('ADPE.zip'))) if 'ADPE.zip' in outer.namelist() else outer
        left, right = deployed_files(tdr, 'TDR'), deployed_files(gps, 'GPS')
        metadata = source_meta(tdr)
        pd.testing.assert_frame_equal(metadata, source_meta(gps))
        rows = []
        for bird, meta in metadata.iterrows():
            row = dict(deployment=bird, season=meta.Date_deployed[-4:],
                       deployed_date=meta.Date_deployed, stage=meta['Stage [a]'], nest=meta['Nest [b]'],
                       has_gps=bird in right, has_tdr=bird in left)
            field_date = pd.to_datetime(meta.Date_deployed,dayfirst=True)
            row['season'] = field_date.year - (field_date.month < 7)
            row['metadata_season'] = row['season']
            if bird not in left:
                rows.append(row)
                continue
            payload = tdr.read(left[bird])
            arr = pd.read_csv(io.BytesIO(payload))
            assert list(arr.columns) == ['DateTime', 'Pressure [dBars]', 'Temperature [degCel]']
            times = pd.to_datetime(arr.DateTime, format='ISO8601')
            pressure = pd.to_numeric(arr['Pressure [dBars]'], errors='coerce')
            deltas = times.diff().dt.total_seconds().iloc[1:]
            start = times.min()
            row['season'] = start.year - (start.month < 7)
            row.update(tdr_file=Path(left[bird]).name, tdr_sha256=hashlib.sha256(payload).hexdigest(),
                       tdr_start=times.min(), tdr_end=times.max(), tdr_rows=len(times),
                       pressure_missing=int(pressure.isna().sum()),
                       cadence_median_s=deltas.median(), timestamps_repeated_or_reversed=int((deltas <= 0).sum()),
                       gaps_over_2s=int((deltas > 2).sum()), largest_gap_s=deltas.max(),
                       pressure_min_dbar=pressure.min(), pressure_max_dbar=pressure.max())
            if bird in right:
                track = pd.read_csv(gps.open(right[bird]))
                gtime = pd.to_datetime(track.DateTime, format='ISO8601')
                first, end = max(gtime.min(), times.min()), min(gtime.max(), times.max())
                a = Path(left[bird]).name.removesuffix('_TDR.csv')
                b = Path(right[bird]).name.removesuffix('_GPS.csv')
                assert re.sub(r'\s+', '', a) == re.sub(r'\s+', '', b), (a,b)
                row.update(gps_file=Path(right[bird]).name, gps_start=gtime.min(), gps_end=gtime.max(),
                           temporal_overlap_hours=max(0., (end-first).total_seconds()/3600))
                # GPS generally requires the instrument to be above water. Compare
                # identical fixes at fixed lags, allowing for the pressure offset.
                depth = pd.Series(pressure.to_numpy(), index=pd.DatetimeIndex(times))
                floor = depth.resample('1min').min().rolling(61,center=True,min_periods=1).quantile(.10)
                adjusted = depth.to_numpy() - floor.reindex(depth.index.floor('min')).to_numpy()
                scores = []
                offsets = list(range(-4,5))
                for offset in offsets:
                    shifted = pd.DatetimeIndex(gtime + pd.Timedelta(hours=offset))
                    idx = depth.index.get_indexer(shifted,method='nearest',tolerance=pd.Timedelta(seconds=1))
                    values = np.full(len(idx),np.nan)
                    values[idx>=0] = adjusted[idx[idx>=0]]
                    scores.append(values)
                scores = np.stack(scores)
                original_indices = [offsets.index(v) for v in (-3,0,3)]
                original_scores = scores[original_indices]
                shared = np.isfinite(original_scores).all(axis=0)
                row['offset_audit_common_fixes'] = int(shared.sum())
                for offset,values in zip(('minus3h','recorded','plus3h'),original_scores):
                    row['pressure_over5_' + offset] = int((values[shared] > 5).sum())
                # Further descriptive timebase diagnostic: select an integer-hour
                # offset on the first half only, then report every tested offset
                # on the second half. Never alter a track's timestamps based on it.
                common = np.isfinite(scores).all(axis=0)
                split = (gtime.min() + (gtime.max()-gtime.min())/2)
                for name,subset in [('early', gtime < split), ('late', gtime >= split)]:
                    support = common & subset.to_numpy()
                    row['common_' + name] = support.sum()
                    for offset,values in zip(offsets,scores):
                        row[f'deep_{name}_{offset:+d}h'] = (values[support] > 5).sum()
            rows.append(row)
        return pd.DataFrame(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ('tdr_zip','gps_zip','output_csv'):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    result = audit(args.tdr_zip,args.gps_zip)
    result.to_csv(args.output_csv,index=False,float_format='%.6f')
    print(result.groupby('season')[['has_gps','has_tdr']].sum().to_string())
