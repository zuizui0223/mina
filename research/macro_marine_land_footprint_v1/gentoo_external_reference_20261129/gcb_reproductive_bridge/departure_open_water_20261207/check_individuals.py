"""Diagnostic using birds observed on BOTH days of a fixed primary pair."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for arg in ('trips','pairs','output'):
        p.add_argument(arg,type=Path)
    a = p.parse_args()
    trips, pairs = pd.read_csv(a.trips), pd.read_csv(a.pairs).query("variant=='primary'")
    trips['log_h'] = np.log(trips.hours)
    bird_day = trips.groupby(['site','stage','date','bird']).log_h.mean().reset_index()
    rows = []
    for r in pairs.itertuples():
        group = bird_day[(bird_day.site == r.site) & (bird_day.stage == r.stage)]
        common = group[group.date==r.near_date].merge(group[group.date==r.far_date],on='bird',
                                                       suffixes=('_near','_far'))
        if len(common):
            rows.append((r.site,r.season,r.near_date,r.far_date,len(common),
                         (common.log_h_far-common.log_h_near).mean()))
    out = pd.DataFrame(rows,columns=['site','season','near_date','far_date','shared_birds','log_ratio'])
    out.to_csv(a.output,index=False,float_format='%.8f')
    s=out.groupby(['site','season']).log_ratio.mean()
    print('Within-bird seasonal ratios:',np.exp(s))
    print('Equal-season estimate:',np.exp(s.groupby('site').mean()))
