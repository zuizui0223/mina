"""Rebuild the December analogue index at published colony coordinates."""
import argparse
import hashlib
import io
import json
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import ModuleType

import h5py
import numpy as np
import pandas as pd
import requests
from numcodecs import get_codec
from pyproj import Geod
from scipy.spatial import cKDTree

STAGE_ID = "15983853453"
STAGE_HASH = "5477fad1ded600eeb71f0d25572f754eb80621d3066bfbda5f1558d527100b88"
REPO = "zuizui0223/mina"
REV = "2b6f93247611b3fe0cd271181cd20cb3bd1c8a47"
BASE = "research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/gcb_reproductive_bridge/multiregion_20261205/"
GEOD = Geod(ellps="WGS84")
YEARS = np.arange(1995, 2019)
SITES = {"Petrels": (-66.66, 140.01), "Hukuro": (-69.21, 39.63),
         "Petrels_2018_study": (-66 - 40/60, 140 + 1/60)}
def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def fetch(url, path):
    if not path.exists():
        for attempt in range(3):
            try:
                res = requests.get(url, timeout=(15, 90), headers={"User-Agent": "mina-climate-research/1.0"})
                res.raise_for_status()
                path.write_bytes(res.content)
                break
            except requests.RequestException:
                if attempt == 2:
                    raise
    return path.read_bytes()

def run(repo, scratch, out):
    scratch.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    archive = scratch / "stage13.zip"
    if not archive.exists():
        archive.write_bytes(subprocess.check_output(["gh","api",f"repos/{REPO}/actions/artifacts/{STAGE_ID}/zip"]))
    assert sha(archive.read_bytes()) == STAGE_HASH
    with zipfile.ZipFile(archive) as z:
        receipt = json.loads(z.read("receipt.json"))
    source = subprocess.check_output(["git","-C",str(repo),"show",REV+":"+BASE+"stage13_compound_diagnostic.py"])
    diagnostic = ModuleType("stage13_compound_diagnostic")
    exec(compile(source,"pinned_compound_diagnostic.py","exec"), diagnostic.__dict__)
    assert diagnostic.selftest() == 8
    def load_ice(rec):
        raw = fetch(rec["url"], scratch / rec["url"].split("/")[-1])
        assert sha(raw) == rec["sha256"]
        with h5py.File(io.BytesIO(raw),"r") as f:
            lat,lon = [f[k][:].ravel() for k in ("lat","lon")]
            assert sha(np.ascontiguousarray(np.column_stack([lat,lon])).tobytes()) == receipt["source_receipt"]["grid_sha256"]
            ice,flag = f["ice_conc"],f["status_flag"]
            x,q = ice[0].ravel(),flag[0].ravel()
            frac = x.astype(float)*float(np.ravel(ice.attrs["scale_factor"])[0])/100
            good = (x!=int(np.ravel(ice.attrs["_FillValue"])[0])) & (q!=int(np.ravel(flag.attrs["_FillValue"])[0])) & ((q&3)==0) & (frac>=0) & (frac<=1)
            return int(rec["url"].split("/")[-2]),lat,lon,frac,good
    with ThreadPoolExecutor(3) as pool:
        layers = sorted(pool.map(load_ice,receipt["source_receipt"]["files"]),key=lambda a:a[0])
    assert np.array_equal([a[0] for a in layers],YEARS)
    _,lat,lon,_,_ = layers[0]
    ice = np.stack([a[3] for a in layers])
    valid = np.stack([a[4] for a in layers])
    del layers
    store = receipt["glorys_store"]
    md = json.loads(fetch(store+"/.zmetadata",scratch/"glorys.zmetadata"))["metadata"]
    def cached_chunk(name, indices):
        config = md[name+"/.zarray"]
        suffix = ".".join(map(str, indices))
        blob = fetch(f"{store}/{name}/{suffix}",scratch/f"{name}-{suffix}.chunk")
        body = get_codec(config["compressor"]).decode(blob) if config["compressor"] else blob
        return np.frombuffer(body,dtype=config["dtype"]).reshape(config["chunks"])
    def axis(name):
        cfg=md[name+"/.zarray"]
        n,k=cfg["shape"][0],cfg["chunks"][0]
        return np.concatenate([cached_chunk(name,[i]) for i in range((n+k-1)//k)])[:n]
    y,x,t,e=[axis(k) for k in ("latitude","longitude","time","elevation")]
    print("Downloaded December ice and native axes.",flush=True)
    attr=md["time/.zattrs"]["units"]
    unit,origin=attr.split(" since ")
    dates=pd.DatetimeIndex(pd.Timestamp(origin)+pd.to_timedelta(t,unit={"hours":"h","days":"D","seconds":"s","minutes":"m"}[unit]))
    dep=int(np.argmin(abs(e)))
    assert np.isclose(e[dep], receipt["glorys_surface_elevation"])
    assert md["thetao/.zattrs"]["units"]=="degrees_C" and md["so/.zattrs"]["units"]==receipt["glorys_units"]["so"]
    physical={}
    annual=[]
    for site,(slat,slon) in SITES.items():
        keep=valid.any(0)&np.isfinite(lat)&np.isfinite(lon)&(lat < -50)
        universe=np.flatnonzero(keep)
        d=GEOD.inv(np.full(len(universe),slon),np.full(len(universe),slat),lon[universe],lat[universe])[2]/1000
        sel=(d>2)&(d<=1000)
        ids=universe[sel]; d=d[sel]
        # A generous rectangular margin includes every wet cell within the 25-km mapping limit.
        # Both study areas are far from the longitude discontinuity.
        yy=np.flatnonzero((y>=lat[ids].min()-2)&(y<=lat[ids].max()+2))
        xx=np.flatnonzero((x>=lon[ids].min()-6)&(x<=lon[ids].max()+6))
        assert len(yy)>0 and len(xx)>0 and np.all(np.diff(yy)==1) and np.all(np.diff(xx)==1)
        def field(name,it):
            cfg=md[name+"/.zarray"];tc,dc,ny,nx=cfg["chunks"]; assert (tc,dc)==(1,1)
            values=np.empty((len(yy),len(xx)))
            for row in range(yy[0]//ny,yy[-1]//ny+1):
                a=yy[yy//ny==row]
                for col in range(xx[0]//nx,xx[-1]//nx+1):
                    b=xx[xx//nx==col];chunk=cached_chunk(name,[it,dep,row,col])[0,0]
                    v=chunk[np.ix_(a%ny,b%nx)].astype(float)
                    v[v==cfg["fill_value"]]=np.nan
                    na=md[name+"/.zattrs"]
                    values[np.ix_(a-yy[0],b-xx[0])]=v*na.get("scale_factor",1)+na.get("add_offset",0)
            return values
        def month(year,month):
            matches=np.flatnonzero((dates.year==year)&(dates.month==month))
            assert len(matches)==1
            return int(matches[0])
        wet=field("so",month(2011,9))
        iy,ix=np.nonzero(np.isfinite(wet)&(wet>=20)&(wet<=42))
        def xyz(la,lo):
            a,b=np.deg2rad(la),np.deg2rad(lo)
            return np.column_stack([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)])
        _,near=cKDTree(xyz(y[yy[iy]],x[xx[ix]])).query(xyz(lat[ids],lon[ids]),k=12)
        by,bx=iy[near],ix[near]
        dd=GEOD.inv(np.repeat(lon[ids],12),np.repeat(lat[ids],12),x[xx[bx]].ravel(),y[yy[by]].ravel())[2].reshape(-1,12)/1000
        nearest=np.argmin(dd,axis=1); ind=np.arange(len(ids))
        by,bx=by[ind,nearest],bx[ind,nearest]
        def annual_field(yr):
            i=month(yr,12)
            return np.stack([field("thetao",i)[by,bx],field("so",i)[by,bx]],axis=1)
        with ThreadPoolExecutor(5) as pool:
            ocean=np.stack(list(pool.map(annual_field,YEARS)))
        temp,salt=ocean[:,:,0],ocean[:,:,1]
        valid_ocean=((salt>=20)&(salt<=42)&(temp>=-4)&(temp<=25)).all(0)
        common=valid[:,ids].all(0)&valid_ocean&(dd[ind,nearest]<=25)
        local=d<=100; support={}
        for R in (100,1000):
            mask=d<=R; selected=mask&common
            distinct=len(set(zip(by[selected],bx[selected])))
            n=int(selected.sum()); den=int(mask.sum()); minimum=5 if R==100 else 20
            support[str(R)]={"n_common":n,"n_union":den,"distinct_native_cells":distinct,"coverage":n/den,"pass":n>=minimum and distinct>=minimum and n/den>=.8}
        physical[site]=support
        print(site,support,flush=True)
        if not all(z["pass"] for z in support.values()):
            continue
        values=np.dstack([ice[:,ids],temp,salt])
        rows=diagnostic.series(values,local&common,common,YEARS,site,site)
        for row in rows:
            i=int(row["year"])-int(YEARS[0])
            row.update(zip(("local_sic","local_temperature","local_salinity"),values[i,local&common,:].mean(0).tolist()))
        annual.extend(rows)
    (out/"physical_support.json").write_text(json.dumps({"stage_archive_sha256":STAGE_HASH,"origins":SITES,"grids":physical,"source_hashes":{f.name:sha(f.read_bytes()) for f in sorted(scratch.glob("*.chunk"))},"osi_release":receipt["source_receipt"]["release"],"glorys_store":store},indent=2)+"\n",encoding="utf-8")
    pd.DataFrame(annual).to_csv(out/"physical_seasons.csv",index=False)
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("repo","scratch","out"):
        parser.add_argument(arg,type=Path)
    args=parser.parse_args()
    run(args.repo,args.scratch,args.out)
