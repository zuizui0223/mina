"""Outcome-free raw-grid diagnostic, before model-specific wet and native checks.
Run with original_surface_geometry ZIP and regional_frame ZIP and constants JSON.
"""
import sys, numpy as np,pandas as pd,zipfile,io,base64,zlib,json,hashlib
from pathlib import Path
from pyproj import Geod
def verify(p,digest):
 assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==digest
verify(sys.argv[1],'8d92c9a1a63f979853906767124fc18663396afbc9de963fc0805f7cae7d20fc')
verify(sys.argv[2],'13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060')
with zipfile.ZipFile(sys.argv[1]) as z:
 a=np.load(io.BytesIO(z.read('offshore_fields.npz')));lat=a['lat'];lon=a['lon']
 s=pd.read_csv(z.open('tile_support.csv')).query('eligible==True')[['tile']]
with zipfile.ZipFile(sys.argv[2]) as z:p=pd.read_csv(z.open('opportunity_tiles.csv')).query('band_km==5 and recorded_modern==1').merge(s,on='tile',validate='1:1')
cfg=json.load(open(sys.argv[3]))
m=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(cfg['MASK'])),np.uint8))[:34135].astype(bool)
assert len(p)==108
geo=Geod(ellps='WGS84')
def ds(y,x):
 d=geo.inv(np.full(len(lat),x),np.full(len(lat),y),lon,lat)[2]/1000
 return np.sort(d[m&(d>2)&(d<=100)])
r=np.stack([ds(v.lat,v.lon)[:5] for v in p.itertuples()]);r5=r[:,4]
anchor=ds(*cfg['ANCHORS']['GOPT'])
out={'n_tiles_upper_bound':len(p),'radius_to_5_grid_columns_km':{'min':float(np.min(r5)),'median':float(np.median(r5)),'max':float(np.max(r5))},'anchor_radius_to_5_km':float(anchor[4]),'tiles_at_time_radius_quantiles':[dict(radius=i,tiles=int((r5<=i).sum()),anchor_columns=int((anchor<=i).sum())) for i in [11.253648439216775,14.312251170632052,19.88570506240149,25,30,40,50]]}
print(json.dumps(out,indent=2))
