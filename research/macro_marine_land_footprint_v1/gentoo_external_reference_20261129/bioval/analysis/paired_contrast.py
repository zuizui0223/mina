"""Joint versus sea ice: keep each pair of forecasts together in the exact permutation."""
from collections import Counter
from fractions import Fraction
from itertools import permutations
import json
from pathlib import Path

import numpy as np
import pandas as pd
from validate import signs


def assess(joined,reference):
    main=joined.loc[joined.cohort.eq('all_sources_theil_sen') & joined.reference.eq(reference)]
    pmf=Counter({Fraction(0):1}); blocks=[]; both=only_joint=only_ice=neither=0
    for block,g in main.groupby('block'):
        if len(g)<2:continue
        i,j=np.triu_indices(len(g),1);joint=g.score_joint.to_numpy();ice=g.score_sic.to_numpy();y=g.response.to_numpy()
        a=signs(joint[j]-joint[i]);b=signs(ice[j]-ice[i]);outcome=signs(y[j]-y[i]);
        # All primary differences are nonzero. Require explicit tie handling if the input changes.
        assert np.all(a*b*outcome!=0)
        aw=(a==outcome);bw=(b==outcome)
        both+=int((aw&bw).sum());only_joint+=int((aw&~bw).sum());only_ice+=int((bw&~aw).sum());neither+=int((~aw&~bw).sum())
        step=Counter();scale=2*len(i)
        for order in permutations(y):
            order=np.array(order);step[Fraction(int((a-b) @ signs(order[j]-order[i])),scale)]+=1
        combo=Counter()
        for old,n in pmf.items():
            for new,m in step.items():combo[old+new]+=n*m
        pmf=combo;blocks.append(Fraction(int((a-b)@outcome),scale))
    observed=sum(blocks);null_total=sum(pmf.values());k=len(blocks)
    return dict(reference=reference,blocks=k,within_block_pairs=both+only_joint+only_ice+neither,
        concordant_both=both,concordant_joint_only=only_joint,concordant_sea_ice_only=only_ice,concordant_neither=neither,
        equal_block_joint_minus_ice=float(observed/k),pooled_joint_minus_ice=(only_joint-only_ice)/(both+only_joint+only_ice+neither),
        exact_permutations=null_total,exact_p_two_sided=sum(n for d,n in pmf.items() if abs(d)>=abs(observed))/null_total)


if __name__=='__main__':
    dest=Path(__file__).parent
    values=[assess(pd.read_csv(dest/'analysis_join.csv'),r) for r in ['pre2015_expanded','pre2015_antarctic']]
    (dest/'paired_contrast.json').write_text(json.dumps(values,indent=2)+'\n');print(values)
