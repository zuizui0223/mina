"""Prepare a two-anchor pilot from authenticated Copernicus Marine Toolbox downloads."""
import argparse,sys,subprocess,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('B',type=Path)
p.add_argument('output',type=Path)
p.add_argument('--download',action='store_true')
a=p.parse_args()
dataset='cmems_mod_glo_phy_my_0.083deg_P1M-m'
params={}
for site,(w,e,s,n) in {'GOPT':(-47.7,-43.4,-61.8,-59.6),'BISC':(-66.2,-61.3,-65.9,-63.7)}.items():
 params[site]=dict(dataset_id=dataset,variables=['thetao','so'],minimum_longitude=w,maximum_longitude=e,minimum_latitude=s,maximum_latitude=n,minimum_depth=0,maximum_depth=100,start_datetime='1993-12-01T00:00:00',end_datetime='2023-02-28T23:59:59',output_directory=str(a.output),output_filename=site+'.nc')
print(json.dumps(params,indent=2))
if not a.download:sys.exit(0)
import copernicusmarine
a.output.mkdir(exist_ok=True,parents=True)
for site,kw in params.items():
 f=a.output/(site+'.nc')
 if not f.exists():copernicusmarine.subset(**kw)
 if not f.is_file():raise FileNotFoundError(f)
subprocess.run([sys.executable,str(a.B/'history/history.py'),'--gopt',str(a.output/'GOPT.nc'),'--bisc',str(a.output/'BISC.nc'),'--out',str(a.output/'history_out')],check=True)
