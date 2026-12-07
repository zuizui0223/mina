"""Independent readback of trip, calendar, matched effort and held-out predictions."""
from pathlib import Path
import itertools
import numpy as np
import pandas as pd

p=Path(__file__).resolve().parent
raw=pd.read_csv(p/'crozier/pressure_budget.csv')
dives=pd.read_csv(p/'crozier/feeding_bouts.csv').query("time_axis=='original'")
bio=raw.merge(dives,on=['season','bird','gate_utc'],validate='one_to_one')
assert (len(bio),bio.bird.nunique(),bio.gate_utc.str[:10].nunique())==(109,24,47)
assert bio.raw_max_gap_s.max()==1 and np.isclose(bio.raw_observed_fraction.min(),1)
assert (bio.dive_count.sum(),bio.f_count.sum())==(79691,41217)
bio['date']=bio.gate_utc.str[:10]
bio['rate']=24*bio.published_f_seconds/bio.span_2_s
assert bio.rate.between(0,24).all()
focal=bio[bio.date.isin(['2017-01-03','2017-01-10'])].sort_values(['date','first_bout_from_2dbar_47_6_s'])
assert np.allclose(focal.first_bout_from_2dbar_47_6_s/60,[21.5,5.4166667,34.95])
ice=pd.read_csv(p/'coarse_days.csv')
assert not ice.duplicated(['site','date']).any()
pairs=pd.read_csv(p/'coarse_pairs.csv').query("method=='primary'")
for (site,season,stage,metric),g in pairs.groupby(['site','season','stage','metric']):
    used=list(itertools.chain.from_iterable(zip(g.near_date,g.far_date)))
    assert len(set(used))==len(used)
    assert ((pd.to_datetime(g.near_date)-pd.to_datetime(g.far_date)).dt.days.abs()<=7).all()
    assert ((g.far_sic-g.near_sic).abs()<=5.000001).all()
    assert ((g.far_km-g.near_km)>=6.249999).all()
    assert np.allclose(g.far-g.near,g.far_minus_near,atol=.000002,equal_nan=True)
compar=pairs.query("site=='Crozier' and metric=='F_h_per_24span'")
daily=bio.groupby(['date','bird']).rate.mean().groupby('date').mean()
assert len(compar)==5 and compar.season.nunique()==3
assert np.allclose(daily[compar.far_date],compar.far)
assert np.allclose(daily[compar.near_date],compar.near)
assert np.isclose(compar.groupby('season').far_minus_near.mean().mean(),-1.931597,atol=.00001)
pp=pd.read_csv(p/'petrels/trips.csv')
assert len(pp)==328 and pp.chicks_known.sum()==300
pet=pairs.query("site=='Petrels' and metric=='feed_h_per_day'")
assert len(pet)==22 and pet.season.nunique()==6 and sum(pet.far>pet.near)==11
assert np.isclose(pet.groupby('season').far_minus_near.mean().mean(),-.018686,atol=.00001)
space=pd.read_csv(p/'spatial/feeding_areas.csv').query("training=='whole' and radius_km==3")
assert len(space)==27 and space.high_support.sum()==2
patch=pd.read_csv(p/'signy/effort_patches.csv').query("site=='A43' and eligible_125min and gps_gap_min==15 and radius_km==3")
assert len(patch)==18 and np.isclose(patch.first_patch_dive_deep_hi_min.median(),130.725)
entry=patch[patch.gps_arrival_kind.eq('first observed outside-to-inside bracket')]
assert len(entry)==14 and entry.date.nunique()==5
assert np.allclose([entry.gps_inside_lower_min.median(),entry.gps_inside_upper_min.median()],[282.5,284.5],atol=.1)
hab=pd.read_csv(p/'signy/patch_habitat.csv').query("site=='A43' and point=='first located patch dive' and gps_gap_min==15 and clock_add_h==0")
assert len(hab)==18 and hab.sic_d0.count()==14 and np.isclose(hab.sic_d0.median(),87)
sv=pd.read_csv(p/'petrels/optical_trips.csv')
assert sv.accepted_passes.gt(0).sum()==13 and sv[sv.accepted_passes.gt(0)].date.nunique()==3
assert pd.read_csv(p/'petrels/optical_pairs.csv').empty
held=pd.read_csv(p/'heldout_dates.csv')
scores=pd.read_csv(p/'heldout_summary.csv').query("scope=='all held-out days'")
for r in scores.itertuples():
    z=held[(held.site==r.site)&(held.metric==r.metric)]
    assert len(z)==r.dates and z.season.nunique()==r.seasons
    for column,ref in [('base',r.baseline_MAE),('with_distance',r.local_MAE)]:
        mae=(z[column]-z.actual).abs().groupby(z.season).mean().mean()
        assert np.isclose(mae,ref,atol=.000002)
later=pd.read_csv(p/'later_season_dates.csv').query("cohort=='seasonal window'")
assert len(later)==10 and not later.inside_marginal_ranges.any()
assert np.allclose([(later.baseline-later.rate).abs().mean(),
                    (later.with_distance-later.rate).abs().mean()],[3.531299,3.488659],atol=.00001)
print('Verified 109 classified trips, GPS arrivals in both regions, 22 Petrels and five Crozier date pairs, held-out and later-season scores.')
