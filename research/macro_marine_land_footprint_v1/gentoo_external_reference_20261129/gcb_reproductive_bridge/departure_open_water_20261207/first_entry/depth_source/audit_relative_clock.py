"""Independent validation of a *relative* recorder lag using surfacing at actual GPS fixes."""
import argparse
import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from audit_depth_source import deployed_files


OFFSETS = np.arange(-4*3600, 4*3600+1, 10)
ZERO = np.flatnonzero(OFFSETS == 0)[0]


def least_mismatch(rates):
    eligible = np.flatnonzero(rates == rates.min())
    return eligible[np.argmin(np.abs(OFFSETS[eligible]))]


def check_pair(gps, tdr):
    t = pd.DatetimeIndex(pd.to_datetime(tdr.DateTime,format='ISO8601'))
    pressure = pd.Series(tdr['Pressure [dBars]'].to_numpy(),index=t)
    baseline = pressure.resample('1min').min().rolling(61,center=True,min_periods=1).quantile(.10)
    depth = pressure.to_numpy() - baseline.reindex(t.floor('min')).to_numpy()
    seconds = (t - t[0]).total_seconds().to_numpy()
    assert np.min(np.diff(seconds)) >= 1 and np.max(np.diff(seconds)) <= 2
    deep = np.interp(np.arange(int(seconds[-1])+1), seconds, depth) > 5
    gt = pd.DatetimeIndex(pd.to_datetime(gps.DateTime,format='ISO8601'))
    fix_indices = np.rint((gt-t[0]).total_seconds()).astype(int).to_numpy()
    common = (fix_indices >= -OFFSETS[0]) & (fix_indices + OFFSETS[-1] < len(deep))
    mid = (gt[0]+(gt[-1]-gt[0])/2)
    early, late = fix_indices[common & (gt<mid)], fix_indices[common & (gt>=mid)]
    r = dict(early_fixes=len(early),late_fixes=len(late),relative_clock_supported=False)
    if min(len(early),len(late)) < 30:
        return r
    scores = [deep[pts[:,None]+OFFSETS].mean(axis=0) for pts in [early,late]]
    a,b = (least_mismatch(score) for score in scores)
    selected = int(OFFSETS[a])
    r.update(early_best_lag_s=selected,late_best_lag_s=int(OFFSETS[b]),
             early_deep_at_early_best=scores[0][a],late_deep_at_early_best=scores[1][a],
             late_deep_at_zero=scores[1][ZERO],late_median_over_grid=np.median(scores[1]))
    r['relative_clock_supported'] = bool(abs(OFFSETS[a]-OFFSETS[b]) <= 120 and
                                         scores[1][a] <= .05 and
                                         np.median(scores[1])-scores[1][a] >= .10 and
                                         max(abs(OFFSETS[a]),abs(OFFSETS[b])) < OFFSETS[-1]-120)
    return r


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    for arg in ('tdr_zip','gps_zip','output'):
        p.add_argument(arg,type=Path)
    args=p.parse_args()
    with zipfile.ZipFile(args.tdr_zip) as td,zipfile.ZipFile(args.gps_zip) as outer:
        gp=zipfile.ZipFile(io.BytesIO(outer.read('ADPE.zip'))) if 'ADPE.zip' in outer.namelist() else outer
        t,g=deployed_files(td,'TDR'),deployed_files(gp,'GPS')
        result=[]
        for bird in sorted(t.keys() & g.keys()):
            r=check_pair(pd.read_csv(gp.open(g[bird])),pd.read_csv(td.open(t[bird])))
            result.append({'deployment':bird,**r})
    out=pd.DataFrame(result)
    out.to_csv(args.output,index=False,float_format='%.6f')
    print(out.query('relative_clock_supported').to_string(index=False))
