"""Run beside models.csv and contrasts.csv. Uses the institution roster from ../fig2."""
from pathlib import Path
import pandas as pd
import numpy as np
R=Path(__file__).resolve().parent
d=pd.read_csv(R/'models.csv')
f=pd.read_csv(R.parent/'fig2/figure2_model.csv')[['model','institution']]
keys=['mode','method','scale','cap','model']
assert len(d)==1664 and not d.duplicated(keys+['radius','scenario']).any()
np.testing.assert_allclose(d.fixed-d.loss,d.split+d.absent,atol=1e-12,rtol=0)
a=d.pivot(index=keys+['scenario'],columns='radius',values='split')
test=a.loc['equal'].join(pd.read_csv(R/'contrasts.csv').set_index(keys[1:]+['scenario']),validate='1:1')
assert len(test)==208
np.testing.assert_allclose(test[1000]-test[100],test.wide_minus_local_fraction,rtol=0,atol=1e-12)
z=(100*a).reset_index().merge(f,validate='m:1')
assert len(z)==416 and z.institution.nunique()==10
w=z.pivot(index=keys+['institution'],columns='scenario',values=[100,300,500,1000])
assert not w.isna().any().any()
w.columns=[s+'_'+str(r) for r,s in w.columns]
for s in ['ssp245','ssp585']:
 w[s+'_gap']=w[s+'_1000']-w[s+'_100']
w['difference_pp']=w.ssp585_gap-w.ssp245_gap
np.testing.assert_allclose(w.difference_pp,(w.ssp585_1000-w.ssp245_1000)-(w.ssp585_100-w.ssp245_100),atol=1e-12)
w=w.reset_index()
w.to_csv(R/'paired_scenarios.csv',index=False)
out=[]
for key,g in w.groupby(keys[:-1]):
 assert len(g)==13
 x=g.difference_pp
 inst=g.groupby('institution').difference_pp.mean()
 loo=(x.sum()-x)/12
 out.append([*key,g.ssp245_gap.mean(),g.ssp585_gap.mean(),x.mean(),x.median(),(x>1e-10).sum(),(x< -1e-10).sum(),inst.mean(),(inst>1e-10).sum(),loo.min(),loo.max()])
t=pd.DataFrame(out,columns=keys[:-1]+'gap245 gap585 difference_pp median_pp positive negative institution_equal_pp institutions_positive omit_min omit_max'.split())
t.to_csv(R/'paired_summary.csv',index=False)
print(t.round(3).to_string(index=False))
g=w.query("mode=='equal' and method=='annual_sd' and scale==1 and cap==100")
print(g.mean(numeric_only=True))
print(g[['model','difference_pp']])
# Post hoc influence diagnostic. Selection uses the observed primary contrasts.
print(g.nlargest(3,'difference_pp').model.tolist())
rest=g.nsmallest(10,'difference_pp')
print('Excluding the three largest positive differences',rest.difference_pp.mean(),(rest.difference_pp>0).sum())
print('Positive high-minus-moderate model counts by radius')
for r in ['100','300','500','1000']:
 x=g['ssp585_'+r]-g['ssp245_'+r]
 print(r,(x>1e-10).sum(),(x< -1e-10).sum(),x.median())

