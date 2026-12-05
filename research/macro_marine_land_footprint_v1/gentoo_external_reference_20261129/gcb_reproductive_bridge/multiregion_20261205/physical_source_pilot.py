"""Outcome-blind representative-site physical source pilot; no response data."""
import datetime,hashlib,io,json,sys
from pathlib import Path
from itertools import combinations
import numpy as np
import pandas as pd
import requests
import h5py
import xarray as xr
import fsspec
from pyproj import Geod
from scipy.spatial import cKDTree

CEMP="https://raw.githubusercontent.com/ccamlr/data/3338744cb222db75b35e147947f76dec198f2fe2/geographical_data/cemp/versions/v0.9/CCAMLR_CEMP.json"
OSI="https://thredds.met.no/thredds/fileServer/osisaf/met.no/reprocessed/ice/conc_450a1_files/monthly/{year}/ice_conc_sh_ease2-250_cdr-v3p1_{year}12.nc"
STORE="https://s3.waw3-1.cloudferro.com/mdl-arco-time-025/arco/GLOBAL_MULTIYEAR_PHY_001_030/cmems_mod_glo_phy_my_0.083deg_P1M-m_202311/timeChunked.zarr"
YEARS=(1995,2004,2005,2018)
GEOD=Geod(ellps="WGS84")
def sha(b):return hashlib.sha256(b).hexdigest()
def get(url,cap=5000000):
    with requests.get(url,timeout=(12,45),stream=True,headers={"User-Agent":"academic-source-feasibility/1.0"}) as r:
        r.raise_for_status()
        data=bytearray()
        for c in r.iter_content(65536):
            data.extend(c)
            if len(data)>cap:raise ValueError("source byte cap")
    b=bytes(data)
    return b,dict(url=url,bytes=len(b),sha256=sha(b))
def xyz(lat,lon):
    a,b=np.deg2rad(lat),np.deg2rad(lon)
    return np.column_stack((np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)))
def groups(anchors,distances,threshold):
    out=[{x} for x in anchors]
    for a,b,d in distances:
        if d>threshold:continue
        x=next(g for g in out if a in g);y=next(g for g in out if b in g)
        if x is not y: x.update(y);out.remove(y)
    return sorted([sorted(x) for x in out])
def geometry():
    raw,receipt=get(CEMP);j=json.loads(raw)
    props={p["properties"]["CES_Code"]:p["properties"] for p in j["features"]}
    codes=["BEE","SHI","PIS","ADB","SIO","ESP","LAO","SPS","EDP"]
    allpoints={c:(float(props[c]["CES_Latitude"]),float(props[c]["CES_Longitude"])) for c in codes}
    allpoints["HUM"]=(-64-45/60,-64-5/60)
    allpoints["CRO"]=(-77-27/60-15/3600,169+13/60+45/3600)
    anchors={c:allpoints[c] for c in ["BEE","SHI","PIS","CRO","HUM","SIO","ADB"]}
    dd=[]
    for a,b in combinations(allpoints,2):
        y,x=allpoints[a];z,w=allpoints[b]
        dd.append((a,b,float(GEOD.inv(x,y,w,z)[2])/1000))
    primary=[d for d in dd if d[0] in anchors and d[1] in anchors]
    g=dict(source=receipt,anchors=anchors,proxy_distances=dd,groups250=groups(anchors,primary,250),groups600=groups(anchors,primary,600),limits="Representative coordinates only; no exact block or final site-year eligibility.")
    return anchors,g
def ice():
    valid=[];lat=lon=None;finger=None;recs=[]
    for year in YEARS:
        raw,rec=get(OSI.format(year=year));recs.append(rec)
        with h5py.File(io.BytesIO(raw),"r") as f:
            ver=f.attrs["product_version"]
            if isinstance(ver,bytes):ver=ver.decode()
            assert ver=="3.1",str(ver)
            date=datetime.datetime(1978,1,1)+datetime.timedelta(seconds=float(f["time"][0]))
            assert (date.year,date.month)==(year,12),str(date)
            a=f["lat"][:].ravel();b=f["lon"][:].ravel()
            h=sha(np.ascontiguousarray(np.column_stack([a,b])).tobytes())
            if finger is None:lat,lon,finger=a,b,h
            assert h==finger
            x=f["ice_conc"][0].ravel();q=f["status_flag"][0].ravel()
            sic=x*float(f["ice_conc"].attrs["scale_factor"][0])
            good=(x!=int(f["ice_conc"].attrs["_FillValue"][0]))&(q!=int(f["status_flag"].attrs["_FillValue"][0]))&((q&3)==0)&(sic>=0)&(sic<=100)
            valid.append(good&np.isfinite(a)&np.isfinite(b))
        print("OSI_PILOT_MONTH",year,int(good.sum()),flush=True)
    return lat,lon,np.stack(valid),dict(release="3.1",grid_sha256=finger,files=recs)
def marine(anchors,lat,lon,V):
    ds=xr.open_zarr(fsspec.get_mapper(STORE),consolidated=True)
    for k in ("latitude","longitude","elevation","time","so","thetao"):assert k in ds.variables,k
    y=np.asarray(ds.latitude.values);x=np.asarray(ds.longitude.values)
    assert y.ndim==x.ndim==1 and np.all(np.diff(y)>0)
    t=pd.DatetimeIndex(ds.time.values)
    depth=int(np.argmin(abs(ds.elevation.values)));assert abs(float(ds.elevation.values[depth])+0.49402499198913574)<1e-5
    ti={year:np.flatnonzero((t.year==year)&(t.month==12)) for year in range(1995,2019)}
    extent={str(k):int(len(v)) for k,v in ti.items()}
    assert all(v==1 for v in extent.values()),extent
    sept=np.flatnonzero((t.year==2011)&(t.month==9));assert len(sept)==1
    # All 1000-km discs are south of -51 degrees, plus 25-km mapping margin.
    imax=int(np.flatnonzero(y<=-50)[-1])
    def field(name,i):return np.asarray(ds[name].isel(time=int(i),elevation=depth,latitude=slice(0,imax+1)).load().values,dtype=float)
    a=field("so",sept[0])
    assert a.shape==(imax+1,len(x))
    iy,ix=np.nonzero(np.isfinite(a)&(a>=20)&(a<=42))
    assert len(iy)>500
    print("GLORYS_WET_MASK",len(iy),flush=True)
    union=V.any(0)
    idx=np.flatnonzero(union&np.isfinite(lat)&np.isfinite(lon)&(lat<-50))
    radii={}
    sel=np.zeros(len(idx),bool)
    for name,(a,b) in anchors.items():
        d=GEOD.inv(np.full(len(idx),b),np.full(len(idx),a),lon[idx],lat[idx])[2]/1000
        radii[name]=d
        sel|=(d>2)&(d<=1000)
    ids=idx[sel];assert len(ids)>20
    radii={k:v[sel] for k,v in radii.items()}
    tree=cKDTree(xyz(y[iy],x[ix]))
    _,near=tree.query(xyz(lat[ids],lon[ids]),k=12)
    cand_y=iy[near];cand_x=ix[near]
    dd=GEOD.inv(np.repeat(lon[ids],12),np.repeat(lat[ids],12),x[cand_x].ravel(),y[cand_y].ravel())[2].reshape(-1,12)
    best=np.argmin(dd,axis=1);row=np.arange(len(ids));gy=cand_y[row,best];gx=cand_x[row,best];dist=dd[row,best]/1000
    mapped=dist<=25
    valid=np.zeros((len(YEARS),len(ids)),bool)
    for i,year in enumerate(YEARS):
        sal=field("so",ti[year][0])[gy,gx];sst=field("thetao",ti[year][0])[gy,gx]
        valid[i]=np.isfinite(sal)&np.isfinite(sst)&(sal>=20)&(sal<=42)&(sst>=-4)&(sst<=25)&mapped
        print("GLORYS_PILOT_MONTH",year,int(valid[i].sum()),flush=True)
    common=(V[:,ids]&valid).all(0)
    support=[]
    for name,d in radii.items():
        for R,nmin in [(100,5),(1000,20)]:
            z=(d>2)&(d<=R);good=z&common
            denominator=int(z.sum());n=int(good.sum())
            distinct=len(set(zip(gy[good],gx[good])))
            frac=n/denominator if denominator else 0.
            support.append(dict(anchor=name,radius_km=R,union_osi_centres=denominator,common_four_month_centres=n,distinct_glorys_cells=distinct,fraction=frac,passes_pilot=(n>=nmin and distinct>=nmin and frac>=.8)))
    return dict(status="FOUR_MONTH_PILOT_COMPLETE",store=STORE,december_metadata_counts=extent,depth_m=float(ds.elevation.values[depth]),wet_mask_cells=len(iy),support=support,limits="Pilot union mask; only four field months, not complete 24-month common support or predictor extraction. Proxy positions, reanalysis not direct observation.")
def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    result=dict(status="OUTCOME_BLIND_PHYSICAL_PILOT",eligible_matched_regions_verified=0,biological_values_read=False,models_fitted=False)
    try:
        anchors,g=geometry();result["geometry"]=g
        print("PILOT_GEOGRAPHY",json.dumps(g),flush=True)
    except Exception as e:
        result["geometry"]=dict(status="HOLD",error_type=type(e).__name__,error=str(e)[:200]);anchors=None
    if anchors:
        try:
            lat,lon,V,rec=ice();result["osi"]=rec
            result["marine"]=marine(anchors,lat,lon,V)
        except Exception as e:
            result["marine"]=dict(status="SOURCE_OR_SUPPORT_HOLD",error_type=type(e).__name__,error=str(e)[:250])
    (out/"physical_pilot.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("PILOT_RESULT",json.dumps(result),flush=True)
if __name__=="__main__":main()
