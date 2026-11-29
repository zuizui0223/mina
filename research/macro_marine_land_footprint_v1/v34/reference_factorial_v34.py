"""Replay V33's three-anomaly accounting for the V34 primary modern extended reference."""
import argparse
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist
from reference_expansion_v34 import AXES, archive_file, read_inputs, rows, write_csv


def run(sites, climate, inputs, output):
    _,groups,tiles,labels,x,area=read_inputs(inputs)
    previous=json.loads(archive_file(inputs,'analogue','result.json'))
    q=next(v for v in previous['analogue_scenarios'] if v['species']=='GEPE' and v['metric']=='euclidean3' and v['quantile']==.9)
    sigma=np.array(previous['standardization']['sd'])
    sites=[r['site_id'] for r in rows(sites.read_text()) if r['modern_evidence']=='1']
    env={r['site_id']:r for r in rows(climate.read_text())}
    ext=np.array([[float(env[s][v]) for v in AXES] for s in sites if env[s]['complete']=='1'])
    ref=x[labels]/sigma
    assert ext.size and np.isfinite(ext).all()
    joint=np.concatenate([ref,ext/sigma])
    area=area/area.sum()
    output.mkdir(exist_ok=True,parents=True)
    cells=[]
    effects=[]
    for key,panel in groups.items():
        delta=np.array([[float(panel[t][v+'_native_delta']) for v in AXES] for t in tiles])
        future=np.array([[float(panel[t][v+'_conditional']) for v in AXES] for t in tiles])
        for name,refs in [('Antarctic',ref),('modern_expanded',joint)]:
            fractions={}
            for m in range(8):
                flags=np.array([bool(m & (1<<j)) for j in range(3)])
                vec=x+delta*flags
                vec[:,0]=np.clip(vec[:,0],0,100)
                if m==7: np.testing.assert_allclose(vec,future,rtol=0,atol=1e-12)
                matching=cdist(vec/sigma,refs).min(axis=1)<=q['threshold']+1e-12
                fractions[m]=100*float(area @ matching)
                cells.append(dict(reference=name,model=key[0],experiment=key[1],period=key[2],
                                  anomaly_mask=m,area_percent=fractions[m],tiles=int(matching.sum())))
            phi=np.zeros(3)
            for perm in itertools.permutations(range(3)):
                m=0
                for j in perm:
                    n=m|(1<<j)
                    phi[j]+=(fractions[n]-fractions[m])/6
                    m=n
            np.testing.assert_allclose(phi.sum(),fractions[7]-fractions[0],atol=1e-10)
            effects.append(dict(reference=name,model=key[0],experiment=key[1],period=key[2],
                                historical_pct=fractions[0],full_pct=fractions[7],SST_only_pct=fractions[4],
                                SIC_pp=phi[0],SSS_pp=phi[1],SST_pp=phi[2]))
    write_csv(output/'factorial.csv',cells)
    write_csv(output/'factorial_contributions.csv',effects)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ['sites','climate','inputs','output']:
        parser.add_argument(arg,type=Path)
    run(**vars(parser.parse_args()))
