import copernicusmarine as cm,os,hashlib,xarray as xr
from pathlib import Path
key='cmems_mod_glo_phy_my_0.083deg_P1D-m'
for name in ['COPERNICUSMARINE_SERVICE_USERNAME','COPERNICUSMARINE_SERVICE_PASSWORD']:
 if not os.getenv(name):os.environ.pop(name,None)
print('Credentials configured',all(os.getenv('COPERNICUSMARINE_SERVICE_'+k) for k in ['USERNAME','PASSWORD']),flush=True)
try:
 r=cm.subset(dataset_id=key,variables=['mlotst'],minimum_latitude=-61.3,maximum_latitude=-60.2,minimum_longitude=-46.7,maximum_longitude=-44.4,start_datetime='2018-12-15',end_datetime='2018-12-17T23:59:59',output_filename='sample.nc',disable_progress_bar=True)
except Exception as e:
 print('B access not established',type(e).__name__,flush=True)
 if os.getenv('COPERNICUSMARINE_SERVICE_USERNAME'): raise
else:
 f=Path('sample.nc')
 d=xr.open_dataset(f)
 print(d.mlotst.attrs,d.time.values,hashlib.sha256(f.read_bytes()).hexdigest())
 assert d.mlotst.attrs['units']=='m' and len(d.time)==3 and d.mlotst.notnull().any()
