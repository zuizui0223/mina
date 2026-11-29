'''V37 primary coefficient replay from audited derived panels (not raw grid extraction).'''
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t
root=Path(sys.argv[1]);Y=list(range(2004,2011))+list(range(2013,2019))
P=['p100','sic_pp','sss','sst_C'];ice=pd.read_csv(root/'ice/ever_panel.csv');npp=pd.read_csv(root/'dbpm/panel.csv');opt=pd.read_csv(root/'inputs/primary_all_tile_years.csv')
assert len(ice)==19825 and ice.tile.nunique()==1525 and ice.block.nunique()==57
assert not ice.duplicated(['tile','year']).any() and set(ice.year)==set(Y)
full=npp[npp.cohort=='cells3_full'].merge(ice[['tile','year','open_water_pp']],on=['tile','year'],validate='one_to_one');shared=npp[npp.cohort=='cells3_obs0.5'];o=ice.merge(opt.loc[opt.n_coverage==3,['tile','year','mean_coverage']],on=['tile','year'],validate='one_to_one')
assert len(full)==14664 and full.tile.nunique()==1128 and len(o)==19825 and len(shared)==7751 and shared.tile.nunique()==670
# Equal total weight per tile; eliminate tile fixed effects exactly, then include year dummies.
def fit(d,outcome,predictors):
 d=d.sort_values(['tile','year']).reset_index(drop=True);a=pd.concat([d[[outcome]+predictors],pd.get_dummies(d.year,drop_first=True,dtype=float)],axis=1).astype(float);a=a-a.groupby(d.tile).transform('mean');x=a.to_numpy();w=1/d.tile.map(d.tile.value_counts()).to_numpy(float);u=np.stack([(x[d.block==b]*w[d.block==b,None]).T@x[d.block==b] for b in sorted(d.block.unique())]);total=u.sum(0)
 def solve(m):return np.linalg.lstsq(m[1:,1:],m[1:,0],rcond=1e-11)[0][0]
 beta=solve(total);loo=np.array([solve(total-v) for v in u]);se=np.sqrt((len(loo)-1)/len(loo)*np.sum((loo-loo.mean())**2));ci=beta+np.array([-1,1])*t.ppf(.975,len(loo)-1)*se
 return np.array([beta,*ci])
cases=[('open water',ice,'open_water_pp',P,[1.2007734464913613,.8704830759584117,1.531063817024311]),('coverage',o,'mean_coverage',P,[.010378756339881662,.006788358704000372,.013969153975762951]),('coverage adjusted',o,'mean_coverage',P+['open_water_pp'],[-.0008172858171721882,-.0027425207128577837,.0011079490785134076]),('NPP gap',full,'log_gap_all',P,[.0044074517323358375,.0007522081305839259,.008062695334087749]),('NPP gap adjusted',full,'log_gap_all',P+['open_water_pp'],[-.002317129802787166,-.004921316751077908,.00028705714550357605]),('NPP original shared',shared,'log_original',P,[.0013648465155483,-.004137296644938685,.006866989676035401]),('NPP gap shared',shared,'log_gap_all',P,[.0022135025115285,-.0013907329576174094,.005817737980674559])]
for label,d,outcome,pred,expected in cases:
 a=fit(d,outcome,pred);assert np.allclose(a,expected,atol=1e-10,rtol=0),(label,a,expected);print(label,len(d),d.tile.nunique(),d.block.nunique(),a.tolist())
print('PASS: seven primary estimates and deletion-jackknife intervals')
