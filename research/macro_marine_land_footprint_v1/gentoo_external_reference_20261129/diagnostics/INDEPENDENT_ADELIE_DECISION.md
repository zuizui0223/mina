# Independent Adélie source extension: decision
2026-11-29. Support specification and exact coordinate crosswalk: INDEPENDENT_ADELIE_SUPPORT.md (efa0d1966e04e6e508e108bbcd7886df563ffca6). Original artifact ZIPs downloaded, CRC and SHA256 checked locally. No new model fit.
Original Ross aerial census (1981–2024): 39 named colony rows; 18 units/91 observed unit-years meet 2015–2025 nominal year window, >=3 observed years, span >=4. Match the official one-arcminute coordinate table to the fixed 10-km frame, check +/-0.5 arcminute perturbations on both axes. Ten units/31 years have unambiguous in-frame matches; five outside, three rounding-ambiguous. Signy BAS fixed five North Point subcolonies: 2015–2019 complete totals 1825, 897, 1217, 1307, 1217; all original GPS points in tile 85517. Exclude unavailable 2020. Original-source count methods differ; no pooled coefficient.
Matched combined roster (including earlier two MAPPPD tiles) has 13 distinct tiles in five 250-km blocks, only two within-source pair-comparable blocks. Predeclared >=5 informative-block gate fails. No ecological correlation or p-value fitted. Ross and Signy are distinct sources, not proof of demographic independence from all MAPPPD records.
## Executed descriptive exposure
Recomputed all 1,401 tiles, 56 blocks, 12 panels from pinned future archive. Held-block Euclidean nearest baseline distance, standardized by unweighted historical mean and SD. Q95 threshold = 0.4148342151263905. Exact tile/block join for all 11 new units yields 132 unit-panel rows.
| Source unit | Tile | Block | Theil–Sen log1p(pair count)/year |
|---|---:|---|---:|
| Inexpressible Island |355996|1:-7|+0.002705|
| Terra Nova Bay |357395|1:-7|-0.075041|
| Wood Bay |360894|1:-7|+0.001292|
| Coulman Island South |369281|1:-8|-0.100964|
| Coulman Island Middle |369981|1:-8|-0.017922|
| Cape Jones |370684|1:-8|-0.034607|
| Mandible Cirque |372084|1:-8|-0.031090|
| Cape Wheatstone |376282|1:-8|-0.025125|
| Cape Hallett |378382|1:-8|-0.059567|
| Duke of York |383984|1:-8|-0.009403|
| Signy North Point fixed five |85517|-10:9|-0.035645|

Ross 0/10 future novelty in every one of 12 panels; Signy 1/1 in all six late-century panels, 2/6 mid-century panels. No SIC clipping in any of 132 rows. Late SSP585 mean distance changes (ACCESS/BCC/CESM2): Ross +0.022466/-0.024752/+0.005350; Signy +5.683063/+2.208323/+3.964563. The 8 declining Ross units and 2 increasing Ross units all lack flagged exposure under this fixed threshold. This is selected matched-roster descriptive contrast, not evidence that novelty and trends are independent, that Ross is unaffected by warming, or that Signy will decline. Missing Ross Island units preclude extrapolation to all Ross Sea colonies. Historical source periods differ and raw annual year labels are not independently reconciled to MAPPPD breeding seasons.
## Replay physical results
Download original Actions artifacts 14831674059 (Ross), 14833956473 (Signy), 15249889624 (future), 15312324846 (prior MAPPPD support) with exact ZIP pins in INDEPENDENT_ADELIE_SUPPORT.md. Apply fixed source roster and coordinate checks. To independently reproduce descriptive distances and flags from future archive after support audit:
```python
import zipfile
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from hashlib import sha256
from pathlib import Path
p=Path('github-actions-artifact-15249889624.zip')
assert sha256(p.read_bytes()).hexdigest()=='bac958ee1c96168e730a1f5c23c13614da6d3da322d04ee29ee504d857466e94'
with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    d=pd.read_csv(z.open('primary_tile_scenarios.csv'))
roster=[355996,357395,360894,369281,369981,370684,372084,376282,378382,383984,85517]
keys=['model','experiment','period']
axes=['siconc','sos','tos']
obs=[a+'_observed' for a in axes]
fut=[a+'_conditional' for a in axes]
groups=list(d.groupby(keys))
base=groups[0][1].sort_values('tile')
assert len(base)==1401 and base.block.nunique()==56 and len(groups)==12
x=base[obs].to_numpy(); mu=x.mean(axis=0); sd=x.std(axis=0); Z=(x-mu)/sd
b=base.block.to_numpy(); mask=b[:,None]==b[None,:]
def dist(v):
    D=cdist(v,Z); D[mask]=np.inf
    return D.min(axis=1)
h=dist(Z); q=np.quantile(h,.95)
out=[]
for k,g in groups:
    g=g.sort_values('tile').copy()
    assert np.array_equal(g.tile,base.tile) and np.array_equal(g.block,b)
    assert np.allclose(g[obs],x,rtol=0,atol=1e-10)
    f=dist((g[fut].to_numpy()-mu)/sd)
    g['distance_change']=f-h
    g['novel']=f>q+1e-12
    r=g[g.tile.isin(roster)].copy()
    assert len(r)==11
    out.append(r)
r=pd.concat(out)
assert len(r)==132 and not r.SIC_clipped.any()
r.to_csv('independent_adelie_exposure.csv',index=False)
```
## Stop rule
No new demographic relationship is supported. Retain descriptive region-specific exposure as a sensitivity to fixed distribution frame. Do not add outcome-driven windows, nearest-tile relocation, or redundant sources to manufacture additional blocks. Independent census data with verified geographic coverage remain the requirement for a pan-Antarctic demographic relationship. AADC 5516 original files still request-gated per previous audit, not retrieved here. No merge into main.
