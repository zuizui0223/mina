"""Independent V38 check from delivered derived panel. Native replay is in conversation ZIP."""
import sys
import numpy as np,pandas as pd
from scipy.stats import t
d=pd.read_csv(sys.argv[1]);R='source_region';Y='predicted_d15N_season_day_equal'
base=['mean_doy_centered','mean_doy_sq','GLORYS_NovFeb_thetao_C','author_SIC_150km_NovFeb_center_approx_fraction','GLORYS_NovFeb_salinity','p10']
def residual(d,cols):
    a=np.column_stack([pd.get_dummies(d.site_id,dtype=float),pd.get_dummies(d[R]+'__'+d.season.astype(str),dtype=float)])
    z=d[cols].to_numpy(float)
    return z-a@np.linalg.lstsq(a,z,rcond=1e-12)[0]
def solve(d,pred):
    z=residual(d,[Y]+pred);x=z[:,1:];s=np.linalg.norm(x,axis=0)
    return np.linalg.lstsq(x/s,z[:,0],rcond=1e-12)[0]/s
def evaluate(d,pred):
    j=pred.index('p10');z=residual(d,pred);o=np.delete(z,j,axis=1);p=z[:,j]-o@np.linalg.lstsq(o,z[:,j],rcond=None)[0]
    regs=[r for r in sorted(d[R].unique()) if (p[d[R]==r]**2).sum()>1e-12]
    b=solve(d,pred)[j];loo=np.array([solve(d[d[R]!=r],pred)[j] for r in regs])
    se=np.sqrt((len(regs)-1)/len(regs)*sum((loo-b)**2));ci=b+np.array([-1,1])*t.ppf(.975,len(regs)-1)*se
    return np.r_[b,ci],len(regs)
a=d.dropna(subset=['ow10','log_gap_all']);assert len(d)==439 and len(a)==399
for data,pred,expected in [(d,[x for x in base if x!='GLORYS_NovFeb_salinity'],[-1.003109,-1.675350,-.330869]),(d,base,[-.921609,-1.515075,-.328143]),(d,base+['ow10'],[-.785769,-1.471029,-.100508]),(a,base,[-.963399,-1.514809,-.411990]),(a,base+['ow10'],[-.838145,-1.233207,-.443084]),(a,base+['log_gap_all'],[-.995879,-1.654131,-.337626]),(a,base+['ow10','log_gap_all'],[-.832526,-1.316980,-.348071])]:
    v,g=evaluate(data,pred);assert g==8 and np.allclose(v,expected,atol=2e-6,rtol=0),(v,expected)
    print(len(data),pred[-3:],v)
print('PASS seven primary coefficients and CV3 intervals')
