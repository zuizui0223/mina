"""Acquire the actual ensuing summer SIC for the original frozen coastal tiles."""
import sys,math,hashlib,json,zipfile,io,datetime,urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np,pandas as pd,xarray as xr
from scipy.spatial import cKDTree
from pyproj import Geod
frame,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True);raw=out/'raw';raw.mkdir(exist_ok=True)
assert hashlib.sha256(frame.read_bytes()).hexdigest()=='13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060'
with zipfile.ZipFile(frame) as z:
    assert z.testzip() is None
    f=pd.read_csv(z.open('opportunity_tiles.csv')).query('band_km==5').sort_values('tile')
assert len(f)==1722 and f.block.nunique()==60
Y=list(range(2004,2011))+list(range(2013,2019))
keys=[(y if m==12 else y+1,m) for y in Y for m in [12,1,2]]
BASE='https://thredds.met.no/thredds/fileServer/osisaf/met.no/reprocessed/ice/conc_450a1_files/monthly'
def get(k):
    y,m=k;name=f'ice_conc_sh_ease2-250_cdr-v3p1_{y:04d}{m:02d}.nc'; p=raw/name
    urls=[f'{BASE}/{y}/{name}',f'ftp://osisaf.met.no/reprocessed/ice/conc/v3p1/monthly/{y}/{name}']
    errors=[]
    for url in urls:
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'mina-source-audit/1.0'}),timeout=45) as r:
                b=r.read(25000001)
            assert len(b)<25000001
            p.write_bytes(b)
            return dict(year=y,month=m,file=name,url=url,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),errors=errors)
        except Exception as e:errors.append(str(e)[:300])
    return dict(year=y,month=m,errors=errors)
with ThreadPoolExecutor(max_workers=5) as ex:rs=list(ex.map(get,keys))
(out/'receipts.json').write_text(json.dumps(rs,indent=2))
assert all('sha256' in r for r in rs),'SOURCE_HOLD: missing summer months'
values=[];valids=[];fingerprint=None
for r in rs:
    with xr.open_dataset(raw/r['file']) as ds:
        assert ds.attrs['product_version']=='3.1'
        la=np.asarray(ds.lat).ravel();lo=np.asarray(ds.lon).ravel()
        flag=np.asarray(ds.status_flag.values[0]).ravel();sic=np.asarray(ds.ice_conc.values[0]).ravel()
        tt=pd.Timestamp(ds.time.values[0]);assert (tt.year,tt.month)==(r['year'],r['month']),str(tt)
        assert len(la)==len(lo)==len(flag)==len(sic)==432*432
        fp=hashlib.sha256(np.ascontiguousarray(np.column_stack((la,lo))).tobytes()).hexdigest()
        if fingerprint is None: fingerprint=fp;lat=la;lon=lo
        assert fp==fingerprint
        fi=np.where(np.isfinite(flag),flag,32767).astype(np.int64)
        ok=np.isfinite(sic)&np.isfinite(flag)&((fi&3)==0)&(sic>=0)&(sic<=100)
        values.append(sic);valids.append(ok)
V=np.asarray(values);G=np.asarray(valids)
def xyz(lo,la):
    a,b=np.deg2rad(lo),np.deg2rad(la)
    return np.column_stack((np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)))
flat=np.flatnonzero(np.isfinite(lat)&np.isfinite(lon));tree=cKDTree(xyz(lon[flat],lat[flat]));gd=Geod(ellps='WGS84')
cand=tree.query_ball_point(xyz(f.lon.to_numpy(),f.lat.to_numpy()),2*math.sin(101/(2*6371)))
rr=[];support=[]
for r,ix in zip(f.itertuples(),cand):
    ids=flat[np.array(ix,dtype=int)]
    if len(ids):
        _,_,d=gd.inv(np.full(len(ids),r.lon),np.full(len(ids),r.lat),lon[ids],lat[ids]);ids=ids[np.isfinite(d)&(d<=100000)]
    for mask,good in [('ever',G.any(axis=0)),('always',G.all(axis=0))]:
        j=ids[good[ids]];support.append(dict(tile=r.tile,block=r.block,mask=mask,wet_pixels=len(j)))
        for k,(yy,mm) in enumerate(keys):
            ok=G[k,j];n=int(ok.sum());cov=n/len(j) if len(j) else np.nan
            ow=float(100-V[k,j[ok]].mean()) if len(j)>=3 and cov>=.8 else np.nan
            rr.append(dict(tile=r.tile,block=r.block,year=Y[k//3],month=mm,mask=mask,wet_pixels=len(j),valid_pixels=n,coverage=cov,open_water_pp=ow))
pd.DataFrame(rr).to_csv(out/'summer_open_water_monthly.csv',index=False)
pd.DataFrame(support).to_csv(out/'support.csv',index=False)
(out/'qa.json').write_text(json.dumps(dict(tiles=len(f),months=len(keys),native_grid_sha256=fingerprint,records=len(rr),sources=len(rs)),indent=2))
print('QA', (out/'qa.json').read_text(),flush=True)
