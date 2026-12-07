"""Characterize the available within-season exposure contrasts without selecting by outcomes."""
import argparse
import itertools
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('coarse',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args()
    t=pd.read_csv(a.out/'signy_trips.csv')
    e=pd.read_csv(a.coarse)
    rosters=[]; contrasts=[]; support=[]
    for zone in (0,3):
        times=pd.to_datetime(t.first_sea_or_out)+pd.Timedelta(hours=zone)
        z=t.assign(date=times.dt.strftime('%Y-%m-%d'),site='Signy '+t.site).merge(e,on=['site','date'],how='left',validate='many_to_one')
        for gap in (15,125):
            selected=z[z.reference_gap_min<=gap].copy()
            fields=['bout_from_first_deep_10_min','nest_to_bout_km','dive_minutes_first6h','dive_minutes_whole','dive_duty_lower','dive_duty_upper']
            n=selected.groupby(['site','season','stage','date','bird'])[fields].mean()
            # Complete-trip effort requires both boundaries to pass this roster's gap limit.
            complete=selected[selected[f'complete_{gap}min']].groupby(['site','season','stage','date','bird'])[fields[-3:]].mean()
            n[fields[-3:]]=complete
            days=n.groupby(level=[0,1,2,3]).mean().reset_index().merge(e,on=['site','date'],validate='many_to_one')
            days['clock_add_h']=zone;days['max_boundary_gap_min']=gap
            rosters.extend(days.to_dict('records'))
            for (site,season,stage),block in days.groupby(['site','season','stage']):
                for var in ('prior_km','single_prior_km'):
                    x=block.dropna(subset=['sic',var]).set_index('date').sort_index()
                    graph=nx.Graph()
                    max_fixed=np.nan;min_ice=np.nan;matched_ice=0;eligible=0
                    for b,c in itertools.combinations(x.index,2):
                        d=abs((pd.Timestamp(b)-pd.Timestamp(c)).days)
                        ice=abs(x.loc[b,'sic']-x.loc[c,'sic']); opening=abs(x.loc[b,var]-x.loc[c,var])
                        if d>7:
                            continue
                        if ice<=5:
                            matched_ice+=1
                            max_fixed=opening if np.isnan(max_fixed) else max(max_fixed,opening)
                        if opening>=6.25:
                            min_ice=ice if np.isnan(min_ice) else min(min_ice,ice)
                        if ice<=5 and opening>=6.25:
                            eligible+=1
                            graph.add_edge(b,c,weight=-round(ice*1000)*1000-d)
                    pairs=list(nx.max_weight_matching(graph,maxcardinality=True))
                    support.append(dict(site=site,season=season,stage=stage,boundary_gap_limit=gap,
                                        clock_add_h=zone,opening=var,days=len(block),ice_days=len(x),
                                        same_background_7d_pairs=matched_ice,max_distance_diff_at_matched_sic_km=max_fixed,
                                        min_sic_difference_for_6km=min_ice,eligible_pairs=eligible,disjoint_pairs=len(pairs)))
                    for b,c in pairs:
                        if x.loc[b,var]>x.loc[c,var]:b,c=c,b
                        r=dict(site=site,season=season,stage=stage,boundary_gap_limit=gap,clock_add_h=zone,opening=var,
                               near_date=b,far_date=c,near_km=x.loc[b,var],far_km=x.loc[c,var],
                               near_sic=x.loc[b,'sic'],far_sic=x.loc[c,'sic'])
                        for field in fields:
                            r['near_'+field]=x.loc[b,field];r['far_'+field]=x.loc[c,field]
                        contrasts.append(r)
    pd.DataFrame(rosters).to_csv(a.out/'daily_effort.csv',index=False,float_format='%.6f')
    pd.DataFrame(support).to_csv(a.out/'comparison_support.csv',index=False,float_format='%.6f')
    if contrasts:
        pd.DataFrame(contrasts).to_csv(a.out/'coarse_pairs.csv',index=False,float_format='%.6f')
