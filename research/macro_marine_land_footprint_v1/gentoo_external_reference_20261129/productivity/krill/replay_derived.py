"""Read back six primary fits using the exported V39 derived panel; full source replay is in the delivery ZIP."""
import sys
import numpy as np,pandas as pd
from scipy.stats import t
d=pd.read_csv(sys.argv[1])
def fit(a,weight):
    x=a[['p100','sic_pp','sss','sst_C']].to_numpy(float)
    sd=x.std(0);x=(x-x.mean(0))/sd
    X=np.column_stack([x,pd.get_dummies(a.tile.astype(str),dtype=float),pd.get_dummies(a.year,drop_first=True,dtype=float)])
    y=np.log1p(a.density.to_numpy(float))
    w=np.ones(len(a)) if weight=='unit_year' else 1/a.tile.map(a.tile.value_counts()).to_numpy() if weight=='tile' else 1/a.block.map(a.block.value_counts()).to_numpy()
    return np.linalg.lstsq(X*np.sqrt(w[:,None]),y*np.sqrt(w),rcond=1e-12)[0][0]/sd[0]
expected={
'krillbase_exact_100':[(.131616,-.039639,.302871),(.155203,.021523,.288884),(.140092,-.042541,.322726)],
'pal_exact_100':[(.076918,-.086003,.239839),(.044995,-.314030,.404019),(.125156,-.141020,.391333)]
}
for k,a in d.groupby('cohort'):
    assert a.block.nunique()==5
    for weight,ex in zip(['unit_year','tile','block'],expected[k]):
        b=fit(a,weight);loo=np.array([fit(a[a.block!=g],weight) for g in sorted(a.block.unique())]);se=np.sqrt((len(loo)-1)/len(loo)*np.sum((loo-b)**2));ci=b+np.array([-1,1])*t.ppf(.975,len(loo)-1)*se
        assert np.allclose([b,*ci],ex,atol=2e-6,rtol=0),(k,weight,b,ci)
        print(k,weight,len(a),b,*ci)
