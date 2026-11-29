# V34 — direct common-block species comparison of terrain-matched coastal polynya geography
2026-11-29 JST. Exploratory extension of V30, after the negative demographic validation. Parent 97c3e9a9dbe800ec1d4787072c8bf8fb0e76edf8. No new field data, occupancy fit, or causal inference. Main and earlier manuscripts unchanged.

## Executed evidence and independent arithmetic
Downloaded original V29b artifact [15249745700](https://github.com/zuizui0223/mina/actions/runs/46110015189/artifacts/15249745700) SHA256 5f883169cc78726d80f17a9427738a28da87a139233e049fe9201b83795e765f, V30b/c artifact [15249532378](https://github.com/zuizui0223/mina/actions/runs/46110624934/artifacts/15249532378) SHA256 2c0fea532599e03b8a0f61b3833431d39fa48069b00dc716b246719c1a612049. Both ZIP CRC and digests passed. The fixed 1,323 joint tiles and original matching roster/weights are unchanged. Recomputed all 1,692 matched rows and 128 original tile-weighted/equal-block mean statistics for raw P100 and within-block P100 residual, max error 2.220446049250313e-16. Verified candidate IDs unique, same block, not focal, positive weights sum to one, weights reproduce rock-hit weights, focal species label present, identical matched difference across shared species labels. Also inspected V30 terrain and V25 frame archives with exact digests. Original V30 descriptive results preserved.

Primary Aug–Oct, original 1 SD terrain caliper, species difference = equal-weight mean of within-block differences of species-specific focal means. Shared recorded tiles retained. Units raw P100 percentage points; residual uses original within-block physical regression (SIC/SSS/SST), standardized P100 units.

| Pair | Own-range tile-weighted raw | Own-range block-equal raw | Common-range tile-weighted raw | Common-range block-equal raw | Common blocks (discriminating) | Common-range block-equal residual |
|---|---:|---:|---:|---:|---:|---:|
| GEPE–ADPE | .944951 | .720243 | .534381 | .177902 | 4 (3) | .020750 |
| GEPE–CHPE | .433442 | .149334 | .363384 | .055489 | 4 (3) | .060886 |
| CHPE–ADPE | .511509 | .570909 | .362020 | .206251 | 2 (1) | .064175 |

The all-label common-block GEPE–ADPE LOBO raw [-.131673,.500314], residual [-.066385,.134450]; GEPE–CHPE raw [-.175219,.243141], residual [-.055632,.134429]. CHPE–ADPE has one genuinely discriminating block; the other is a single identical shared tile for all three species. Exclusive-only comparison retains 3/3/1 blocks respectively, raw differences .892546/.110294/.520927; first two LOBO ranges cross zero. Exclusive means only one recorded label, not verified absence of the other.

8 fixed seasonal × terrain designs: GEPE–ADPE raw positive 8/8 [.07079,.33728] but residual positive only 3/8 [-.04964,.02196]; GEPE–CHPE raw positive 5/8 [-.03953,.13200], residual positive 8/8 [.03781,.11404], no uniformly positive residual LOBO for either comparison. CHPE–ADPE raw and residual positive 8/8, but exclusive support is one block throughout. Strict caliper ADPE fails original support gate, sensitivity only. Not independent replicates. Conditional label randomization (19,999 draws, seed 20261129; shared tiles fixed, counts of exclusive labels fixed within each block, compare deviation from exact conditional expectation): primary all-label two-sided tail fractions raw/residual GEPE–ADPE .74370/.98395; GEPE–CHPE .63405/.13025; CHPE–ADPE .67050/.67050. Exchangeability diagnostics only, not spatially calibrated p-values; shared physical pixels and observation effort unresolved. No evidence of equality either.

## Decision
Retain V30 positive contrasts against local available geography (GEPE, CHPE) and largely nonredundant polynya descriptor. Do NOT convert separate own-range contrasts into species-specific niche separation or a differential polynya response; common geography and equal block weighting materially attenuate apparent between-species differences. Neither geographic weighting sensitivity nor label randomization is a causal decomposition. Prior future marine analogue estimates remain exposure-only. The next candidate is support-only audit of actual same-site/date/method multispecies census with a survey denominator; fit a species-composition model only if common survey coverage is defensible. Do not search more outcome-based matching variants.

## Reproduction
The executed full Python script, 4 CSVs, QA and exact original input archives are in the delivered conversation archive polynya_species_contrast.zip (SHA256 d71fbe4de1b31efdf9df4f7b100433a0b70177ad3ac16f65ce087add494ec3a3). Run python contrast.py --inputs . --output replay after extracting. Below is a compact replay of the primary and eight-design common-block estimands using the two original ZIPs. It omits the conditional permutation diagnostic (in the delivered full script).
```python
import zipfile, hashlib
import pandas as pd
import numpy as np
from itertools import combinations
pins={'v29b.zip':'5f883169cc78726d80f17a9427738a28da87a139233e049fe9201b83795e765f',
      'v30bc.zip':'2c0fea532599e03b8a0f61b3833431d39fa48069b00dc716b246719c1a612049'}
z={}
for name,h in pins.items():
    assert hashlib.sha256(open(name,'rb').read()).hexdigest()==h
    z[name]=zipfile.ZipFile(name)
    assert z[name].testzip() is None
w=pd.read_csv(z['v30bc.zip'].open('matching_weights.csv'))
metrics=['p100','p100_residual_within_block_z']
rows=[]
for mode,g in w.groupby('mode'):
    env=pd.read_csv(z['v29b.zip'].open(mode+'_tiles.csv')).set_index('tile')
    for r in g.itertuples():
        ids=list(map(int,r.matched_tile_ids.split(';')))
        wt=np.array(list(map(float,r.weights.split(';'))))
        diff=env.loc[r.focal_tile,metrics].to_numpy(float)-wt@env.loc[ids,metrics].to_numpy(float)
        rows.append([mode,r.design,r.species,r.block,r.focal_tile,*diff])
d=pd.DataFrame(rows,columns=['mode','design','species','block','tile',*metrics])
for (mode,design),g in d.groupby(['mode','design']):
    for a,b in combinations(['GEPE','CHPE','ADPE'],2):
        for scope in ['all','exclusive']:
            x=g[g.species==a]; y=g[g.species==b]
            if scope=='exclusive':
                shared=set(x.tile)&set(y.tile)
                x=x[~x.tile.isin(shared)]; y=y[~y.tile.isin(shared)]
            diff=x.groupby('block')[metrics].mean().subtract(y.groupby('block')[metrics].mean()).dropna()
            print(mode,design,a,b,scope,len(diff),diff.mean().to_dict())
```
