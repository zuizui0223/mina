"""Compare radii on the same supported trip × tile observations."""
import pandas as pd
import numpy as np

x = pd.read_csv('trips/radii.csv.gz').query('supported')
keys = ['tile','block','model','status']
assert not x.duplicated(keys+['dep','trip']).any()
assert (x.restricted <= x.fixed+1e-9).all()
assert (x.groupby(['tile','trip']).size()==26).all()
# Equal trips within a deployment, then equal deployments per tile and model.
p = x.groupby(keys+['dep'])[['mass','fixed','restricted']].mean().groupby(keys).mean()
z = p.groupby('status').mean()
out = pd.DataFrame(index=z.index)
out['fixed_pct'] = 100*z.fixed/z.mass
out['restricted_pct'] = 100*z.restricted/z.mass
out['loss_pp'] = out.fixed_pct-out.restricted_pct
out['deployments'] = x.dep.nunique()
out['trips'] = x.trip.nunique()
out['tile_trip_pairs'] = len(x)//26
out['tiles'] = x.tile.nunique()
np.testing.assert_allclose(out.loc[['onlyH','shared'],'loss_pp'],[.129596,.021495],atol=1e-6,rtol=0)
assert (x.dep.nunique(), x.trip.nunique(), len(x)//26, x.tile.nunique()) == (14,21,1205,90)
np.testing.assert_allclose(out.loc[['onlyH','shared'],'fixed_pct'],[25.846114,2.984210],atol=1e-6,rtol=0)
out.to_csv('results/paired_radius.csv')
print(out.to_string())
