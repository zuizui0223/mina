"""Independent all-period SIC product sensitivity; not a replacement selected by
behavioral outcome. Primary OSI CDR/ICDR analysis remains frozen. NSIDC v4 monthly
native EPSG:3412, nearest native centre mapped to the same fixed OSI EASE2
geometry (<=25 km; no nearest-wet rescue). Same EN4 and same observation support,
GPS cohort, radius, reference/target dates and statistical summaries.
Source route and grid dimensions previously verified on the DEEPAA branch.
No raw NetCDF redistributed. Source receipt and spatial mapping recorded.
"""
import datetime,hashlib,io,json,urllib.request,urllib.parse,time
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from pyproj import Transformer
from netCDF4 import Dataset,num2date
import petrel_longterm_response as response
import petrel_osi_continuation as cont
SOURCE="https://coastwatch.pfeg.noaa.gov/erddap/griddap/nsidcG02202v4shmday.nc"
CRS="EPSG:3412"
def download(k):
    y,m=divmod(k,100)
    query=("cdr_seaice_conc_monthly"
           f"[({y:04d}-{m:02d}-01T00:00:00Z)]"
           "[(4337500.0):1:(-3937500.0)]"
           "[(-3937500.0):1:(3937500.0)]")
    u=SOURCE+"?"+urllib.parse.quote(query,safe=":()/.-_?")
    err=None
    for i in range(3):
        try:
            req=urllib.request.Request(u,headers={"User-Agent":"Independent-Antarctic-Ecology-Open-Data/1.0","Accept":"application/x-netcdf,*/*"})
            with urllib.request.urlopen(req,timeout=100) as f:b=f.read(3_000_001)
            assert len(b)<=3_000_000 and b.startswith((b"CDF",b"\x89HDF"))
            return b,u
        except Exception as e:err=e;time.sleep(i+1)
    raise RuntimeError(repr(err))
def native(b,k):
    with Dataset("in-memory.nc",memory=b) as f:
        x=np.asarray(f.variables["xgrid"][:],float)
        y=np.asarray(f.variables["ygrid"][:],float)
        assert x.shape==(316,) and y.shape==(332,)
        assert np.allclose(np.diff(x),25000) and np.allclose(np.diff(y),-25000)
        t=f.variables["time"];date=num2date(t[:],t.units,getattr(t,"calendar","standard"))[0]
        assert (date.year,date.month)==divmod(k,100)
        v=f.variables["cdr_seaice_conc_monthly"]
        units=str(getattr(v,"units",""))
        assert units.lower().strip() in ("1","1.0","fraction","unitless","dimensionless"),units
        a=np.asarray(np.ma.filled(v[:],np.nan),float)
        assert a.shape==(1,332,316)
        return x,y,a[0].ravel(),units
def main():
    out=Path("out_response");out.mkdir(exist_ok=True)
    old=response.old
    u=old.BASE.format(year=2020,k=202012)
    g,r=cont.parse(cont.get(u),202012,"OSI-450-a1",u)
    assert r["sha256"]=="7844570ad9b516c193e978bc6bfa6a20095f94ca7f30dd31113433f60871138e"
    la,lo,_,_,fp=g
    keys=[y*100+12 for y in response.REF+response.YEARS]
    # Preflight boundary dates from the same product before opening response.
    x0=y0=None;mapping=None;receipts=[]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as ex:
        bb=list(ex.map(download,keys))
    cached={}
    for k,(b,url) in zip(keys,bb):
        x,y,v,units=native(b,k)
        if x0 is None:
            x0=x.copy();y0=y.copy()
            yy,xx=np.meshgrid(y,x,indexing="ij")
            lon,lat=Transformer.from_crs(CRS,4326,always_xy=True).transform(xx.ravel(),yy.ravel())
            ni=np.flatnonzero(np.isfinite(lat)&np.isfinite(lon)&(np.abs(lat)<=90))
            oi=np.flatnonzero(np.isfinite(la)&np.isfinite(lo)&(la>=-90)&(la<-50)&(lo>=-180)&(lo<=360))
            _,j=cKDTree(old.xyz(lat[ni],lon[ni])).query(old.xyz(la[oi],lo[oi]))
            j=ni[j]
            sep=old.GD.inv(lo[oi],la[oi],lon[j],lat[j])[2]/1000
            mapping=(oi,j,sep)
        else:assert np.array_equal(x,x0) and np.array_equal(y,y0),"native grid changed"
        oi,j,sep=mapping
        sic=np.full(len(la),np.nan)
        good=np.zeros(len(la),bool)
        sic[oi]=100*v[j]
        good[oi]=(sep<=25)&np.isfinite(v[j])&(v[j]>=0)&(v[j]<=1)
        rec=dict(month=k,status="VERIFIED",source="NOAA/NSIDC G02202 v4 monthly CDR",url=url,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),units=units,native_grid_sha256=hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest(),grid_sha256=fp,valid_mapped=int(good.sum()),native_crs=CRS)
        cached[k]=(k,(la,lo,sic,good,fp),rec);receipts.append(rec)
    (out/"nsidc_uniform_source_receipts.json").write_text(json.dumps(receipts,indent=2))
    print("NSIDC_UNIFORM_SOURCE_PASS",json.dumps({"n_months":len(cached),"geometry_sha256":fp,"native_grid_sha256":receipts[0]["native_grid_sha256"],"mapping_max_km":25}),flush=True)
    old.acquire=lambda k:cached[k]
    response.main(out)
if __name__=="__main__":main()
