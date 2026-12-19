"""B: catalogue check, then actual authenticated daily data (no slopes)."""
import copernicusmarine as cm,os,hashlib,xarray as xr,json
from pathlib import Path
import pandas as pd
key='cmems_mod_glo_phy_my_0.083deg_P1D-m'
def report(msg):
 print(msg,flush=True)
 with open(os.environ.get('GITHUB_STEP_SUMMARY','summary.md'),'a') as f: print(msg,file=f)
catalog=cm.describe(dataset_id=key)
meta=json.loads(catalog.model_dump_json())
ds=next(x for p in meta['products'] for x in p['datasets'] if x['dataset_id']==key)
assert 'mlotst' in json.dumps(ds)
versions=[v['label'] for v in ds['versions']]
report(f'GLORYS daily mlotst listed in {key}, versions {versions}')
if not all(os.getenv('COPERNICUSMARINE_SERVICE_'+k) for k in ['USERNAME','PASSWORD']):
 report('B BLOCKED — missing Copernicus Marine credentials. No daily files obtained.')
 raise SystemExit(0)
for year in [2011,2013,2015,2018]:
 start=f'{year}-11-01'
 end=f'{year+1}-03-31'
 f=Path(f'signy{year}.nc')
 r=cm.subset(dataset_id=key,dataset_version='202311',variables=['mlotst'],minimum_latitude=-61.3,maximum_latitude=-60.2,minimum_longitude=-46.7,maximum_longitude=-44.4,start_datetime=start,end_datetime=end+'T23:59:59',output_filename=str(f),disable_progress_bar=True)
 assert f.is_file()
 d=xr.open_dataset(f)
 assert d.mlotst.attrs['units']=='m' and d.mlotst.notnull().any()
 assert pd.DatetimeIndex(d.time.values).normalize().equals(pd.date_range(start,end))
 report(f'{year} verified {len(d.time)} dates, SHA256 {hashlib.sha256(f.read_bytes()).hexdigest()}, attributes {d.mlotst.attrs}, version {getattr(r,"dataset_version",None)}')
