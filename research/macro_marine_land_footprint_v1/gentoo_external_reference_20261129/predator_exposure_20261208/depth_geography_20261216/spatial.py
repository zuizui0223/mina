"""Post-hoc spatial sensitivity. No fitted geographic gradients or significance tests."""
import numpy as np, pandas as pd, sys
from pathlib import Path
R=Path(__file__).resolve().parent
D=R/(sys.argv[1] if len(sys.argv)>1 else 'out')
s=pd.read_csv(D/'scores_model.csv',float_precision='round_trip').query('radius==100 and group!="anchor"')
s['tile']=s.site.astype(int)
r=pd.read_csv(D/'coverage_by_tile.csv').query('radius==100 and n_valid==13')
s=s.merge(r[['tile','block','recorded_ADPE','recorded_CHPE','recorded_GEPE']],validate='many_to_one')
i=pd.read_csv(R/'input/TableS6_CMIP6_model_roster.csv').set_index('source_id').institution_id
s['institute']=s.model.map(i)
assert s.institute.notna().all() and s.groupby(['scenario','tile']).size().eq(13).all()
keys=['to100_pct','ADPE_pct','ADPE_extra_pp','CHPE_extra_pp','GEPE_extra_pp']
rows=[]
def add(df,name,excluded='',units='model'):
    a=df.groupby(['tile','block',units])[keys].mean().groupby(['tile','block']).mean().reset_index()
    b=a.groupby('block')[keys].mean()
    for k in keys:
        rows.append(dict(scenario=ssp,spec=name,omitted=excluded,n_tiles=len(a),n_blocks=len(b),metric=k,mean=a[k].mean(),min_tile=a[k].min(),max_tile=a[k].max(),span_tile=a[k].max()-a[k].min(),min_block=b[k].min(),max_block=b[k].max(),span_block=b[k].max()-b[k].min(),sd_block=b[k].std(ddof=0)))
for ssp,u in s.groupby('scenario'):
    add(u,'all')
    add(u,'institution_equal',units='institute')
    for a in ['ADPE','CHPE','GEPE']:add(u[u['recorded_'+a]==1],'recorded_'+a)
    for k in ['model','institute','block']:
        for val in u[k].unique():add(u[u[k]!=val],'omit_'+k,val)
o=pd.DataFrame(rows);o.to_csv(D/'geographic_sensitivity.csv',index=False)
print(s.institute.nunique())
print(o.query('scenario=="ssp585" and metric in ["ADPE_extra_pp","to100_pct"]').groupby(['spec','metric'])[['mean','span_tile','span_block','sd_block']].agg(['min','max']).round(2).to_string())
