"""Summarize paired outward, between-submergence and return periods within bird and season."""
from pathlib import Path
import numpy as np
import pandas as pd
P=Path(__file__).resolve().parent
rows=[]
for y,sfx in [(2016,'_1617'),(2017,'_1718'),(2018,'')]:
    a=pd.read_csv(P/f'external/crozier_return{sfx}.csv').query("status=='detected'").copy()
    rows.append(a.assign(season=y))
data=pd.concat(rows)
data['paired_difference']=data.inbound_minutes-data.outbound_minutes
data['return_longer']=data.paired_difference>0
keys=['total_minutes','outbound_minutes','first_to_last_submerged_minutes','inbound_minutes']
assert np.allclose(data.total_minutes,data[keys[1:]].sum(axis=1),atol=.003,rtol=0)
groups=[(str(y),g) for y,g in data.groupby('season')]+[('all',data)]
out=[]
for label,g in groups:
    bird=g.groupby(['bird','season']).paired_difference.median().groupby('bird').median()
    out.append(dict(season=label,trips=len(g),birds=g.bird.nunique(),dates=g.gate_utc.str[:10].nunique(),
              outbound=g.outbound_minutes.median(),inbound=g.inbound_minutes.median(),
              intervening_h=g.first_to_last_submerged_minutes.median()/60,total_h=g.total_minutes.median()/60,
              paired_median_return_minus_outbound_minutes=g.paired_difference.median(),
              longer_return_trips=g.return_longer.sum(),birds_with_longer_typical_return=(bird>0).sum()))
pd.DataFrame(out).to_csv(P/'parts_summary.csv',index=False,float_format='%.5f')
