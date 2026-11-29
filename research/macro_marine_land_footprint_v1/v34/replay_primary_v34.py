"""Recompute all primary areas from the durable V34 tables (no network or Actions artifacts)."""
import csv
import gzip
import io
import json
import math
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.spatial.distance import cdist

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent
with ZipFile(root/'computed_tables.zip') as z:
    summary=json.loads(z.read('analysis/summary.json'))
    support=list(csv.DictReader(io.StringIO(z.read('analysis/site_support.csv').decode())))
external=[r for r in support if r['geometry']=='colony' and r['modern']=='1' and r['complete']=='1']
sigma=np.asarray(summary['sigma'])
axes=['siconc','sos','tos']
def matrix(rows):
    return np.array([[float(r[v]) for v in axes] for r in rows])/sigma

with gzip.open(root/'primary_tiles.csv.gz','rt') as f:
    rows=list(csv.DictReader(f))
panels={}
for row in rows:
    panels.setdefault((row['model'],row['experiment'],row['period']),[]).append(row)
hist=panels['observed','observed','1995-2014']
original=[r for r in hist if int(r['original_GEPE_reference'])]
assert (len(external),len(original),len(panels),len(rows))==(24,37,13,18213)
for saved in summary['primary']:
    key=(saved['model'],saved['experiment'],saved['period'])
    panel=panels[key]
    assert len(panel)==len({r['tile'] for r in panel})==1401
    old=cdist(matrix(panel),matrix(original)).min(axis=1)<=saved['threshold']+1e-12
    new=old|(cdist(matrix(panel),matrix(external)).min(axis=1)<=saved['threshold']+1e-12)
    np.testing.assert_array_equal(old,[int(r['original_match']) for r in panel])
    np.testing.assert_array_equal(new,[int(r['expanded_match']) for r in panel])
    area=np.array([float(r['rock_area_m2']) for r in panel])
    for flags,which in [(old,'old_pct'),(new,'expanded_pct')]:
        assert math.isclose(100*area[flags].sum()/area.sum(),saved[which],abs_tol=1e-9)
    assert int((new & ~old).sum())==saved['added_tiles']
print('Verified 18,213 target rows, 36,426 classifications, and all 13 primary area comparisons.')
