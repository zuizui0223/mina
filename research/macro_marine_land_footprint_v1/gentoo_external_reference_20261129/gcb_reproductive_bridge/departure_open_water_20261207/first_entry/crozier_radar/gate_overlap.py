"""Report when both radar polarizations were measured before gate departure."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('radar','pressure','output'):
        p.add_argument(name,type=Path)
    p.add_argument('--chick-onsets-only',action='store_true',
                   help='For earlier seasons with sampling targeted to +13 chick-confirmed onsets')
    a=p.parse_args()
    s=pd.read_csv(a.radar)
    s['stamp']=pd.to_datetime(s.end_utc,utc=True,format='ISO8601')
    p=pd.read_csv(a.pressure)
    if a.chick_onsets_only:
        p=p[p.chick_supported & p.status_2.eq('detected') & p.gate_clock_utc_offset_h.eq(13)]
    rows=[]
    for v in p.itertuples():
        depart=pd.to_datetime(v.gate_utc,utc=True)
        lag=(depart-s.stamp).dt.total_seconds()/3600
        candidates=s[(lag>=0)&(lag<=24)&(s.resolved_dual_cells>=.8*s.ocean_cells)]
        row=dict(gate_field=v.gate_field,bird=v.bird,clock_offset_h=v.gate_clock_utc_offset_h,
                 gate_utc=depart,chick_supported=v.chick_supported,pressure_2dbar_status=v.status_2,
                 passes_within_24h=len(candidates),latest_preceding_scene=None,
                 hours_before_departure=np.nan,dark_patch_distance_only_m=np.nan)
        if len(candidates):
            ix=lag[candidates.index].idxmin()
            row.update(latest_preceding_scene=s.loc[ix,'scene'],hours_before_departure=lag[ix],
                       dark_patch_distance_only_m=s.loc[ix,'main_nearest_dark_m'])
        rows.append(row)
    pd.DataFrame(rows).to_csv(a.output,index=False,float_format='%.6f')
