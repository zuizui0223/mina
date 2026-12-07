"""Check the headline results against the individual records and dated image acquisitions."""
from itertools import combinations
from pathlib import Path
import re

import numpy as np
import pandas as pd

root = Path(__file__).resolve().parent
pressure = pd.concat([pd.read_csv(path) for path in (root / 'external').glob('crozier_pressure*.csv')])
candidates = pressure.query('chick_supported and gate_clock_utc_offset_h == 13')
departures = candidates[candidates.status_2.eq('detected')]
assert len(candidates) == 124
assert not departures.duplicated(['bird', 'gate_utc']).any()
assert (len(departures), departures.bird.nunique(), departures.gate_utc.str[:10].nunique()) == (109, 24, 47)
assert np.isclose(departures.mins_2.median(), 10.92, atol=.01)
assert np.isclose(departures.duration_to_return_h.median(), 29.13, atol=.01)
assert np.isclose((departures.mins_2 / (.6 * departures.duration_to_return_h)).median(), .6043, atol=.001)

returns = pd.concat([pd.read_csv(path) for path in (root / 'external').glob('crozier_return*.csv')])
both = returns[returns.status.eq('detected')]
assert (len(both), both.bird.nunique(), both.gate_utc.str[:10].nunique()) == (78, 23, 40)
leg_total = both.outbound_minutes + both.first_to_last_submerged_minutes + both.inbound_minutes
assert np.allclose(leg_total, both.total_minutes, rtol=0, atol=.001)
assert (both.inbound_minutes > both.outbound_minutes).sum() == 69
assert np.isclose((both.inbound_minutes + both.outbound_minutes).median(), 49.93, atol=.01)
clocks = pd.concat([pd.read_csv(path) for path in root.glob('heldout_gate_clock*.csv')])
assert clocks.groupby('offset_h').size().tolist() == [72, 72, 72]
assert clocks.groupby('offset_h').impossible_dive.sum().tolist() == [24, 9, 0]

events = pd.read_csv(root / 'crozier_all_events.csv').query("offset == 13 and detector == 'both optical'")
seen = events.dropna(subset=['near_km'])
assert (len(seen), seen.date.nunique()) == (12, 5)
views = pd.read_csv(root / 'imagery/crozier_wb_exposures.csv').set_index('scene')
sic = pd.read_csv(root / 'crozier_background.csv').set_index('date').sic
assert not seen.duplicated(['bird', 'gate_utc']).any()
for row in seen.itertuples():
    view = views.loc[row.scene]
    gate = pd.to_datetime(row.gate_utc, utc=True)
    start = pd.to_datetime(view.start_utc, utc=True)
    end = pd.to_datetime(view.end_utc, utc=True)
    assert gate - pd.Timedelta(hours=24) <= start <= end < gate
    assert view.status == 'observed' and (view.metadata_ok or view.relative_geometry_ok)
    assert np.isclose(row.near_km, view.upper_m / 1000, atol=1e-6)
    assert np.isclose(row.sic, sic[row.date])

days = seen[['date', 'season', 'scene', 'near_km']].drop_duplicates()
assert len(days) == 5
pairs = []
for a, b in combinations(days.sort_values('date').itertuples(), 2):
    if (a.season == b.season and a.scene != b.scene and
        (pd.Timestamp(b.date) - pd.Timestamp(a.date)).days <= 7 and
        abs(sic[a.date] - sic[b.date]) <= 5 and abs(a.near_km - b.near_km) >= 1):
        pairs.append((a.date, b.date))
assert pairs == [('2017-01-03', '2017-01-10')]
focal = seen[seen.date.isin(pairs[0])].sort_values(['date', 'first_min'])
assert np.allclose(focal.first_min, [7.03333, 6.93333, 123.68333])
assert np.allclose(focal.near_km, [2.139259, .321329, .321329], atol=1e-5)
assert abs(sic[pairs[0][0]] - sic[pairs[0][1]]) < .24
assert pd.read_csv(root / 'contrast_support.csv').both_have_water_exposure.sum() == 0

for doc in ['README.md', 'REPRODUCE.md']:
    for link in re.findall(r'\]\(([^)]+)\)', (root / doc).read_text(encoding='utf-8')):
        if not link.startswith('https://'):
            assert (root / link).exists(), link
print('Validated 109 departures, 78 fully split trips, 12 optically matched trips, one independent date pair.')
