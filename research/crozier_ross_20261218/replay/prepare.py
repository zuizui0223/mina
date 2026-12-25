"""Rebuild public aggregate inputs from the four verified private tables."""
from pathlib import Path
import hashlib,sys,io,zipfile,json
import pandas as pd,numpy as np
root=Path(sys.argv[1])
for line in (root/'inputs.sha256').read_text().splitlines():
 h,f=line.split()
 assert hashlib.sha256((root/f).read_bytes()).hexdigest()==h
z=zipfile.ZipFile(sys.argv[2])
assert hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest()=='b3ad34be87450cafa8d925af7d8833441c9f7ca06748992cfcec5c54200f2876'
cfg=json.loads((root/'constants.json').read_text())
members=['vertical-local-'+m+'.zip' for m in cfg['LOCAL']]
manifest=pd.read_csv(z.open('input_manifest.csv'))
manifest[manifest.filename.isin(['original_surface_geometry.zip',*members])].iloc[:,:4].to_csv('archives.csv',index=False)
levels=[]
for f in members:
 with zipfile.ZipFile(io.BytesIO(z.read(f))) as a:
  levels.extend(np.load(io.BytesIO(a.read('vertical_fields.npz')))['depth_m'].astype(float))
cro=pd.read_csv(root/'crozier_anonymous_caps.csv')
sig=pd.read_csv(root/'Signy_q95.csv').query("species=='ADPE'")
caps={'Signy_time95':sig.cap_time,'Signy_dive95':sig.cap_dive,'Signy_dive95_QC':sig[sig.cap_time<=200].cap_dive}
for (kind,q),g in cro.groupby(['kind','quantile']):
 assert len(g)==g.anon.nunique()==39 and g.n.min()>=20
 assert g.n.sum()==(20322 if kind=='crozier_all' else 15219)
 caps[kind+str(round(100*q))]=g.cap
caps={k:np.minimum(v.to_numpy(),100) for k,v in caps.items()}
pd.DataFrame([(k,len(c),np.median(c),d,int((c<d).sum())) for k,c in caps.items() for d in sorted(set(levels))],columns=['group','n','median_m','level','below']).to_csv('limits.csv',index=False)
p=pd.read_csv(root/'paired.csv').query('lon>0')
p[['tile','model','block','lat','lon','ADPE_pct_ssp245','ADPE_pct_ssp585','to100_pct_ssp245','to100_pct_ssp585']].to_csv('benchmark.csv',index=False)
