"""Verify the archived Figure 4 table underlying GCB 04 Figure 2."""
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd

keys = ['model', 'tile', 'radius', 'scenario']
metrics = ('fixed_loss cap50_loss cap100_loss deeper_only shallower_only '
           'both adj_lower_only adj_upper_only adj_delta').split()
df = pd.read_csv('recomputed.csv').set_index(keys, verify_integrity=True).sort_index()
if len(df) != 3952:
    raise ValueError('Incomplete model × tile × radius × scenario grid')
# Reference digest from the original author table B/input/figure4_tile.csv.
encoded = (df[metrics] * 1e8).round().fillna(-1).astype('int64').to_csv(lineterminator='\n')
digest = hashlib.sha256(encoded.encode()).hexdigest()
if digest != 'ab92ba7b8d67a8cc470df2ec25a5f4d9187e6b1a5817e1e2538408da5d0762f4':
    raise ValueError('Archived Figure 2 values or keys differ at 8 decimal places')
df['recovered'] = df.fixed_loss - df.cap100_loss
np.testing.assert_allclose(df.recovered, df.deeper_only + df.shallower_only + df.both, atol=1e-12)
if not (np.isfinite(df.offset_mass).all() and
        np.isfinite(df.cooler_saltier_mass).equals(df.adj_lower_only.notna())):
    raise ValueError('Invalid offset or adjacent-layer coverage')
models = df.groupby(['scenario','radius','model']).mean()
summary = models.groupby(['scenario','radius']).mean()
for table in (models, summary):
    table['fraction_deeper_only'] = table.deeper_only / table.recovered.replace(0, np.nan)
    table['mean_min_abs_offset_m'] = table.offset_mass / table.recovered.replace(0, np.nan)
    table['fraction_cooler_saltier'] = table.cooler_saltier_mass / table.adj_lower_only.replace(0, np.nan)

high = summary.loc['ssp585',100]
np.testing.assert_allclose(
    [high.fraction_deeper_only, high.mean_min_abs_offset_m, high.adj_lower_only,
     high.adj_upper_only, high.fraction_cooler_saltier],
    [0.9992581016268217,20.951669758544504,0.1113751893982289,
     0.0003089708075857658,0.9987199228247053], atol=1e-9, rtol=0)
delta = models.loc['ssp585',100].adj_delta
np.testing.assert_equal([(delta>0).sum(), (delta==0).sum()], [11,2])
models.to_csv('models.csv')
summary.to_csv('summary.csv')
report = f"""## GCB 04 Figure 2 | 3,952 rows verified

38 tiles × 13 models × 4 radii × 2 scenarios. SSP5-8.5 at 100 km

* Deeper only among recovered references — {high.fraction_deeper_only:.3%}
* Weighted mean minimum absolute depth offset — {high.mean_min_abs_offset_m:.3f} m
* Adjacent lower only vs upper only among all references — {high.adj_lower_only:.4%} vs {high.adj_upper_only:.4%}
* Lower minus upper — 11 positive models, 2 ties
* Cooler and saltier among selected adjacent lower-only matches — {high.fraction_cooler_saltier:.3%}

Canonical SHA-256 `{digest}`
"""
Path('receipt.md').write_text(report)
print(report)
