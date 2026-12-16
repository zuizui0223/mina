import pandas as pd
d=pd.read_csv('B/input/Signy_q95.csv')
r=pd.read_csv('B/out/depth_emissions.csv').query("year=='pooled' & subset=='all' & species!='50m'").copy()
# A cap at 100 contributes exactly zero extra gain relative to the same 100 m search.
for i,z in r.iterrows():
 a=d[d.species==z.species];assert len(a)==z.deployments
 k=(a.cap_time>200).sum()
 r.loc[i,'excluded']=k
 for col in ['extra245','extra585','delta']:
  r.loc[i,col+'_sens']=z[col]*len(a)/(len(a)-k)
r[['species','deployments','excluded','extra245','extra585','delta','extra245_sens','extra585_sens','delta_sens']].to_csv('bio/cap_sensitivity.csv',index=False)
