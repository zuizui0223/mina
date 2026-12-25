from pathlib import Path
from zipfile import ZipFile
import pandas as pd, re,hashlib
import sys
p=Path(sys.argv[1])
assert hashlib.sha256(p.read_bytes()).hexdigest()=='55ffd3493ff1a924aca1122f37dc8b5faf1f8dbcf1bcfc827b3fa5267810dbba'
with ZipFile(p) as z:
 d=pd.read_csv(z.open('deployment_audit.csv'),usecols=['species','season','stage','status','site','q90_km','max_km','within50','within100','within150','n_hours'])
 d=d[d.status=='ELIGIBLE'].copy()
 assert d.site.str.contains('Signy').all()
 q=d.groupby('species').agg(n=('species','size'),median_q90_km=('q90_km','median'),median_max_km=('max_km','median'),first_quartile_max_km=('max_km',lambda x:x.quantile(.25)),third_quartile_max_km=('max_km',lambda x:x.quantile(.75)),mean_share_in50=('within50','mean'),mean_share_in100=('within100','mean'),mean_share_in150=('within150','mean'))
 print(q.to_string())
 q.to_csv('Signy_GPS_species_footprints.csv',float_format='%.9f')
 st=d.groupby(['species','stage','season']).agg(n=('species','size'),median_q90_km=('q90_km','median'),median_max_km=('max_km','median'))
 print(st.to_string())
 st.to_csv('Signy_GPS_stage_footprints.csv',float_format='%.9f')
 print(hashlib.sha256(p.read_bytes()).hexdigest())
