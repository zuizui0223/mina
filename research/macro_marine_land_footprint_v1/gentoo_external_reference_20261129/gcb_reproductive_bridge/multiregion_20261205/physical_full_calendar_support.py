"""Stage 4 exact stage-3 replay, full-calendar source feasibility, missing-mask diagnosis.
Usage: python physical_full_calendar_support.py STAGE3.zip OUT
No reproductive data or physical predictor values exported.
"""
import json,sys,zipfile,hashlib
from pathlib import Path
import numpy as np,pandas as pd,xarray as xr,fsspec
from scipy.spatial import cKDTree
import physical_source_pilot as old
PIN="a973ecdf4aec3e0a68ef0867b26921ab88e3cb57bc3e664c376c96c5cfa53f5f"
YEARS=tuple(range(1995,2019))
PILOT=(1995,2004,2005,2018)
def prior(p):
    assert old.sha(p.read_bytes())==PIN
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        for line in z.read("SHA256SUMS").decode().splitlines():
            h,n=line.split(maxsplit=1);assert old.sha(z.read(n.strip().removeprefix("./")))==h
        return json.loads(z.read("physical_pilot.json"))
def evaluate(anchors,lat,lon,V,ref):
    ds=xr.open_zarr(fsspec.get_mapper(old.STORE),consolidated=True)
    assert all(k in ds.variables for k in ("latitude","longitude","elevation","time","so","thetao"))
    y=np.asarray(ds.latitude.values);x=np.asarray(ds.longitude.values)
    assert y.ndim==x.ndim==1 and np.all(np.diff(y)>0)
    t=pd.DatetimeIndex(ds.time.values)
    depth=int(np.argmin(abs(ds.elevation.values)));assert abs(float(ds.elevation.values[depth])+0.49402499198913574)<1e-5
    ti={yr:np.flatnonzero((t.year==yr)&(t.month==12)) for yr in YEARS}
    assert all(len(v)==1 for v in ti.values())
    sept=np.flatnonzero((t.year==2011)&(t.month==9));assert len(sept)==1
    imax=int(np.flatnonzero(y<=-50)[-1])
    def field(name,i):
        return np.asarray(ds[name].isel(time=int(i),elevation=depth,latitude=slice(0,imax+1)).load().values,dtype=float)
    a=field("so",sept[0]);assert a.shape==(imax+1,len(x))
    iy,ix=np.nonzero(np.isfinite(a)&(a>=20)&(a<=42))
    assert len(iy)==ref["marine"]["wet_mask_cells"]
    universe=np.flatnonzero(V.any(0)&np.isfinite(lat)&np.isfinite(lon)&(lat<-50))
    radii={};sel=np.zeros(len(universe),bool)
    for name,(a,b) in anchors.items():
        d=old.GEOD.inv(np.full(len(universe),b),np.full(len(universe),a),lon[universe],lat[universe])[2]/1000
        radii[name]=d;sel|=(d>2)&(d<=1000)
    ids=universe[sel];radii={k:d[sel] for k,d in radii.items()}
    tree=cKDTree(old.xyz(y[iy],x[ix]))
    _,near=tree.query(old.xyz(lat[ids],lon[ids]),k=12)
    cy,cx=iy[near],ix[near]
    dd=old.GEOD.inv(np.repeat(lon[ids],12),np.repeat(lat[ids],12),x[cx].ravel(),y[cy].ravel())[2].reshape(-1,12)
    j=np.argmin(dd,axis=1);row=np.arange(len(ids));gy=cy[row,j];gx=cx[row,j];dist=dd[row,j]/1000
    mapped=dist<=25
    sal=np.zeros((len(YEARS),len(ids)),bool);sst=sal.copy()
    for i,year in enumerate(YEARS):
        sv=field("so",ti[year][0])[gy,gx];tv=field("thetao",ti[year][0])[gy,gx]
        sal[i]=np.isfinite(sv)&(sv>=20)&(sv<=42)
        sst[i]=np.isfinite(tv)&(tv>=-4)&(tv<=25)
        print("MONTH_SUPPORT",year,int((V[i,ids]&mapped&sal[i]&sst[i]).sum()),flush=True)
    ice=V[:,ids]
    pidx=np.array([YEARS.index(yr) for yr in PILOT]);fidx=np.arange(len(YEARS))
    rows=[];months=[];missing=[]
    oldrows={(v["anchor"],v["radius_km"]):v for v in ref["marine"]["support"]}
    for label,ii in [("pilot4",pidx),("full24",fidx)]:
        un=ice[ii].any(0)
        I=ice[ii].all(0);S=sal[ii].all(0);T=sst[ii].all(0)
        common=mapped&I&S&T
        categories={"mapping_gt25":~mapped,"ice_invalid":mapped&~I,
            "salinity_only_invalid":mapped&I&~S&T,
            "temperature_only_invalid":mapped&I&S&~T,
            "both_ocean_invalid":mapped&I&~S&~T,"valid":common}
        assert np.all(np.stack(list(categories.values())).sum(0)==1)
        for name,d in radii.items():
            for R,nmin in [(100,5),(1000,20)]:
                z=(d>2)&(d<=R)&un;good=z&common
                den=int(z.sum());n=int(good.sum());distinct=len(set(zip(gy[good],gx[good])))
                frac=n/den if den else 0
                counts={k:int((z&a).sum()) for k,a in categories.items()};assert sum(counts.values())==den
                rec=dict(calendar=label,anchor=name,radius_km=R,union_osi_centres=den,common_centres=n,distinct_glorys_cells=distinct,fraction=frac,passes=bool(n>=nmin and distinct>=nmin and frac>=.8),**counts,
                    any_mapping_failure=int((z&~mapped).sum()),any_ice_invalid=int((z&~I).sum()),any_salinity_invalid=int((z&~S).sum()),any_temperature_invalid=int((z&~T).sum()))
                if label=="pilot4":
                    v=oldrows[(name,R)]
                    assert (den,n,distinct)==(v["union_osi_centres"],v["common_four_month_centres"],v["distinct_glorys_cells"]),(rec,v)
                    assert rec["passes"]==v["passes_pilot"]
                rows.append(rec)
                if label=="full24":
                    for i,year in enumerate(YEARS):
                        months.append(dict(anchor=name,radius_km=R,year=year,union_osi_centres=den,month_common=int((z&mapped&ice[i]&sal[i]&sst[i]).sum())))
                if name=="CRO" and R==100:
                    for k in np.flatnonzero(z&~good):
                        hits=tree.query_ball_point(old.xyz(np.array([lat[ids[k]]]),np.array([lon[ids[k]]]))[0],r=2*np.sin(30/(2*6371)))
                        h=np.array(hits,dtype=int)
                        within=0
                        if len(h):
                            dv=old.GEOD.inv(np.full(len(h),lon[ids[k]]),np.full(len(h),lat[ids[k]]),x[ix[h]],y[iy[h]])[2]/1000
                            within=int((dv<=25).sum())
                        if not mapped[k]:assert within==0
                        missing.append(dict(calendar=label,osi_index=int(ids[k]),lat=float(lat[ids[k]]),lon=float(lon[ids[k]]),radius_km=float(d[k]),selected_mapping_km=float(dist[k]),wet_cells_within25=within,failed_mapping=bool(not mapped[k]),failed_ice_years=[YEARS[i] for i in ii if not ice[i,k]],failed_salinity_years=[YEARS[i] for i in ii if not sal[i,k]],failed_temperature_years=[YEARS[i] for i in ii if not sst[i,k]]))
    assert len(rows)==28 and len(months)==336
    return rows,months,missing
def main():
    path,out=map(Path,sys.argv[1:3]);out.mkdir(exist_ok=True,parents=True)
    ref=prior(path)
    anchors,g=old.geometry();assert g["source"]["sha256"]==ref["geometry"]["source"]["sha256"]
    assert json.loads(json.dumps(anchors))==ref["geometry"]["anchors"]
    old.YEARS=YEARS
    lat,lon,V,receipt=old.ice()
    assert receipt["grid_sha256"]==ref["osi"]["grid_sha256"]
    pins={v["url"]:v["sha256"] for v in ref["osi"]["files"]}
    assert sum(v["url"] in pins for v in receipt["files"])==4
    assert all(pins.get(v["url"],v["sha256"])==v["sha256"] for v in receipt["files"])
    rows,months,missing=evaluate(anchors,lat,lon,V,ref)
    pd.DataFrame(rows).to_csv(out/"calendar_support.csv",index=False)
    pd.DataFrame(months).to_csv(out/"monthly_support.csv",index=False)
    (out/"crozier_missing_centres.json").write_text(json.dumps(missing,indent=2)+"\n")
    full=[v for v in rows if v["calendar"]=="full24"]
    passed=sorted(a for a in anchors if all(v["passes"] for v in full if v["anchor"]==a))
    g600=[sorted(set(a)&set(passed)) for a in g["groups600"] if set(a)&set(passed)]
    result=dict(status="FULL_CALENDAR_PROXY_SUPPORT_EXECUTED",prior_sha256=PIN,pilot_replayed=True,months=24,source_receipt=receipt,geometry=g,full_support=full,passing_proxies=passed,passing_600km_proxy_groups=g600,eligible_matched_regions_verified=0,biological_values_read=False,models_fitted=False,limits="Fixed proxy geometry, union OSI denominator; no actual footprint or annual reproductive support, direct salinity observations, or biological response.")
    (out/"receipt.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("FULL_CALENDAR_RESULT",json.dumps({k:v for k,v in result.items() if k not in ("geometry","source_receipt")}),flush=True)
    print("CROZIER_MISSING",json.dumps(missing),flush=True)
if __name__=="__main__":main()
