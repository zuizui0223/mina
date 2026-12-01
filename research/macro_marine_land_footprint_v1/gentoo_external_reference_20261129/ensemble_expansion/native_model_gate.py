"""Expanded native-grid historical mapping and observational diagnostics, then annual extraction.
No novelty endpoint evaluated here. All source and support failures remain explicit."""
import argparse, hashlib, json, math, sys, urllib.request, traceback
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import fsspec
from pyproj import Geod
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"diagnostics"))
from thermal_gap import source, AXES

OLD={"ACCESS-CM2":"r1i1p1f1","BCC-CSM2-MR":"r1i1p1f1","CESM2":"r4i1p1f1"}
EXPS=["historical","ssp245","ssp585"]
YEARS={"historical":range(1995,2015),"ssp245":range(2015,2101),"ssp585":range(2015,2101)}
MONTHS=(8,9,10,11)
GEOD=Geod(ellps="WGS84")

class GeometryHold(Exception):pass

def sha(a):return hashlib.sha256(a).hexdigest()
def arrayhash(a):return sha(np.ascontiguousarray(a,dtype="<f8").tobytes())
def xyz(lat,lon):
    a=np.deg2rad(lat);b=np.deg2rad(lon)
    return np.column_stack((np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)))
def normalize(a,v,units):
    a=np.array(a,dtype=np.float64,copy=True)
    if v=="siconc":
        assert units in ("%","percent","percentage","1","fraction")
        if units in ("1","fraction"):a*=100
        good=(a>=-.001)&(a<=100.001)
    elif v=="sos":
        assert units in ("0.001","psu","1e-3","1.e-3","g kg-1","g/kg")
        good=(a>0)&(a<=50)
    else:
        assert units in ("K","kelvin","degC","degrees_C","degree_Celsius","degrees_Celsius")
        if units in ("K","kelvin"):a-=273.15
        good=(a>=-5)&(a<=45)
    return np.where(np.isfinite(a)&good,a,np.nan)
def open_store(meta):
    url=meta["zstore"].replace("gs://","https://storage.googleapis.com/").rstrip("/")
    assert url.startswith("https://storage.googleapis.com/cmip6/")
    with urllib.request.urlopen(url+"/.zmetadata",timeout=60) as f:raw=f.read(10_000_001)
    assert len(raw)<=10_000_000 and sha(raw)==meta["metadata_sha256"],("metadata changed",url)
    ds=xr.open_zarr(fsspec.get_mapper(url,client_kwargs={"trust_env":True}),consolidated=True,chunks=None,decode_times=xr.coders.CFDatetimeCoder(use_cftime=True))
    for k,val in [("source_id",meta["source_id"]),("experiment_id",meta["experiment_id"]),("variant_label",meta["member_id"])]:
        if k in ds.attrs:assert ds.attrs[k]==val,(k,ds.attrs[k],val)
    if meta["experiment_id"]!="historical" and ds.attrs.get("parent_variant_label"):assert ds.attrs["parent_variant_label"]==meta["member_id"]
    return ds
def geometry(ds,v):
    da=ds[v];dims=tuple(d for d in da.dims if d!="time")
    if len(dims)!=2 or da.dims[0]!="time":raise GeometryHold(("not two spatial dimensions",da.dims))
    def find(axis):
        preferred={"latitude":["latitude","lat","nav_lat","geolat","TLAT"],"longitude":["longitude","lon","nav_lon","geolon","TLONG"]}[axis]
        valid=[k for k in ds.variables if ds[k].ndim in (1,2) and set(ds[k].dims)<=set(dims)]
        for k in preferred:
            if k in valid:return k
        hits=[k for k in valid if ds[k].attrs.get("standard_name")==axis]
        if len(hits)==1:return hits[0]
        raise GeometryHold(("coordinate unresolved",axis,valid,hits))
    la,lo=find("latitude"),find("longitude")
    lat,lon=xr.broadcast(ds[la],ds[lo])
    lat=np.asarray(lat.transpose(*dims).values,float);lon=np.asarray(lon.transpose(*dims).values,float)
    if lat.shape!=lon.shape or lat.shape!=tuple(da.shape[1:]):raise GeometryHold(("coordinate shape",lat.shape,lon.shape,da.shape))
    good=np.isfinite(lat)&(abs(lat)<=90)&np.isfinite(lon)&(abs(lon)<=360)
    return np.where(good,lat,np.nan),np.where(good,(lon+180)%360-180,np.nan),dims
def time_ix(ds,e):
    expect=[(y,m) for y in YEARS[e] for m in MONTHS]; wanted=set(expect)
    t=list(ds.time.values);ix=[i for i,x in enumerate(t) if (int(x.year),int(x.month)) in wanted]
    got=[(int(t[i].year),int(t[i].month)) for i in ix]
    assert got==expect and len(set(got))==len(expect),("time coverage",e,len(got),len(expect))
    return ix
def extract_points(ds,v,e,py,px):
    da=ds[v];dims=da.dims[1:];ix=time_ix(ds,e)
    assert len(py)==len(px)
    # Vectorized paired-cell indexing, not Cartesian lat/lon expansion. Bounded
    # batches avoid materializing full native time × globe arrays for fine grids.
    vals=[]
    for i in range(0,len(ix),80):
        q=da.isel(time=xr.DataArray(ix[i:i+80],dims="season_month"),**{dims[0]:xr.DataArray(py,dims="native_cell"),dims[1]:xr.DataArray(px,dims="native_cell")})
        val=normalize(q.transpose("season_month","native_cell").values,v,da.attrs["units"])
        assert val.shape==(len(ix[i:i+80]),len(py))
        vals.append(val)
    return np.concatenate(vals)
def frame(root):
    f=source(root,"frame","opportunity_tiles.csv").query("band_km==5").copy()
    assert len(f)==1722 and f.tile.is_unique
    p=source(root,"future","primary_tile_scenarios.csv")
    b=p.query("model=='ACCESS-CM2' and experiment=='ssp245' and period=='2041-2060'").sort_values("tile").reset_index(drop=True)
    assert len(b)==1401 and b.tile.is_unique and b.block.nunique()==56
    labels=["recorded_ADPE","recorded_CHPE","recorded_GEPE"]
    b=b.merge(f[["tile","block"]+labels],on=["tile","block"],validate="one_to_one")
    b["recorded_any"]=b[labels].any(axis=1)
    assert b.recorded_any.sum()==108
    return f,b
def map_new(stores,f,b):
    geos={};wet={};checks=[]
    for v in AXES:
        meta=stores[v,"historical"]
        with open_store(meta) as ds:
            la,lo,dims=geometry(ds,v)
            ix=time_ix(ds,"historical")
            a=normalize(ds[v].isel(time=[ix[0],ix[3]]).values,v,ds[v].attrs["units"])
            assert a.shape==(2,*la.shape)
            geos[v]=(la,lo);wet[v]=np.isfinite(a).all(axis=0)
    lat,lon=geos[AXES[0]]
    valid=np.isfinite(lat)&np.isfinite(lon)&(lat<-45)
    for v in AXES:
        la,lo=geos[v]
        if la.shape!=lat.shape:raise GeometryHold(("cross-variable grid shape",v,la.shape,lat.shape))
        south=(np.isfinite(la)&(la<-45))|(np.isfinite(lat)&(lat<-45))
        same=south&np.isfinite(la)&np.isfinite(lo)&np.isfinite(lat)&np.isfinite(lon)
        if same.sum()<100:raise GeometryHold(("common southern centers",v,int(same.sum())))
        _,_,delta=GEOD.inv(lon[same],lat[same],lo[same],la[same])
        if not np.isfinite(delta).all() or delta.max()>100:raise GeometryHold(("cross-variable displacement m",v,float(np.nanmax(delta))))
        for aa,bb in [(lat,lon),(la,lo)]:
            u=xyz(aa[same],bb[same]);d=cKDTree(u).query(u,k=2)[0][:,1]
            sep=float(np.min(2*6371000*np.arcsin(np.clip(d/2,0,1))))
            if sep<200:raise GeometryHold(("ambiguous centers m",v,sep))
        valid&=np.isfinite(la)&np.isfinite(lo)&(la<-45)&wet[v]
        checks.append(dict(variable=v,common_centers=int(same.sum()),max_displacement_m=float(delta.max()),min_center_separation_m=sep,valid_wet=int(wet[v].sum())))
    iy,ix=np.where(valid)
    if len(iy)<100:raise GeometryHold(("too few joint wet cells",len(iy)))
    la,lo=lat[iy,ix],lon[iy,ix];tree=cKDTree(xyz(la,lo));co=xyz(f.lat.to_numpy(float),f.lon.to_numpy(float));near=tree.query(co,k=1)[1]
    mapping=[]
    for row,z,j in zip(f.itertuples(),co,near):
        x,y=float(row.lon),float(row.lat)
        d0=float(GEOD.inv(x,y,float(lo[j]),float(la[j]))[2])
        radius=2*math.sin(min(math.pi,(d0+1)/6300000)/2)+1e-12
        cand=np.array(tree.query_ball_point(z,radius),int)
        assert len(cand)>0 and j in cand
        dd=GEOD.inv(np.full(len(cand),x),np.full(len(cand),y),lo[cand],la[cand])[2]
        k=int(cand[np.lexsort((ix[cand],iy[cand],dd))[0]])
        km=float(GEOD.inv(x,y,float(lo[k]),float(la[k]))[2]/1000)
        assert km<=d0/1000+1e-8
        mapping.append(dict(tile=row.tile,block=row.block,grid_y=int(iy[k]),grid_x=int(ix[k]),grid_lat=float(la[k]),grid_lon=float(lo[k]),distance_km=km))
    mapping=pd.DataFrame(mapping)
    ref=b[["tile","block"]].merge(mapping,on=["tile","block"],validate="one_to_one")
    assert len(ref)==1401
    cells=sorted(set(zip(ref.grid_y,ref.grid_x)));py,px=np.array(cells,dtype=int).T
    return ref,py,px,geos,dict(checks=checks,joint_wet_cells=int(valid.sum()),grid_shape=list(lat.shape),distinct_cells=len(cells),matched_le100=int((ref.distance_km<=100).sum()),median_distance_km=float(ref.distance_km.median()),maximum_distance_km=float(ref.distance_km.max()))
def metrics(b,ref,annual):
    cells=list(zip(annual["grid_y"],annual["grid_x"]));lookup={c:i for i,c in enumerate(cells)}
    ix=[lookup[c] for c in zip(ref.grid_y,ref.grid_x)]
    cols=[v+"_observed" for v in AXES]
    x=b[cols].to_numpy(float);hist=np.stack([annual[v+"__historical"][:,ix] for v in AXES],axis=-1)
    native=hist.mean(axis=0);ok=(ref.distance_km.to_numpy()<=100)&np.isfinite(native).all(axis=1)
    weights={"tile":np.ones(len(b)),"rock_area":b.rock_area_m2.to_numpy(float)}
    for k,g in [("equal_block",ref.block),("equal_native_cell",pd.Series(list(zip(ref.grid_y,ref.grid_x))))]:
        counts=g[ok].value_counts();w=np.zeros(len(g));w[ok]=1/g[ok].map(counts).to_numpy(float);weights[k]=w
    rows=[]
    for k,w in weights.items():
        for j,v in enumerate(AXES):
            if not ok.any():continue
            d=native[ok,j]-x[ok,j];u=w[ok];u=u/u.sum()
            a=native[ok,j];c=x[ok,j];ac=a-np.dot(u,a);cc=c-np.dot(u,c)
            denom=np.sqrt(np.dot(u,ac**2)*np.dot(u,cc**2))
            rows.append(dict(weighting=k,variable=v,n=int(ok.sum()),signed_bias=float(np.dot(u,d)),mae=float(np.dot(u,np.abs(d))),rmse=float(np.sqrt(np.dot(u,d*d))),spatial_r=float(np.dot(u,ac*cc)/denom) if denom>0 else None))
    support=pd.DataFrame(dict(tile=b.tile,block=b.block,rock_area_m2=b.rock_area_m2,recorded_any=b.recorded_any,distance_km=ref.distance_km,historical_complete=ok))
    return rows,support
def run(root,receipt,out,model,old_root):
    out.mkdir(parents=True,exist_ok=True)
    f,b=frame(root)
    meta=json.loads(receipt.read_text());assert model in meta["complete_models"]
    stores={(r["variable_id"],r["experiment_id"]):r for r in meta["stores"] if r["source_id"]==model}
    assert len(stores)==9 and all(r["status"]=="verified_metadata" for r in stores.values())
    info={"model":model,"member":stores["siconc","historical"]["member_id"],"institution":stores["siconc","historical"]["institution_id"],"status":"STARTED"}
    if model in OLD:
        # Previous 27-store extraction and exact period replay are retained.
        d=old_root/("annual-native-"+model)
        r=json.loads((d/"receipt.json").read_text());assert r["status"]=="ALL_NINE_SOURCE_REPLAYED" and r["member"]==OLD[model]
        for q in r["stores"]:assert q["metadata_sha256"]==stores[q["variable"],q["experiment"]]["metadata_sha256"]
        ref=pd.read_csv(d/"mapping.csv").sort_values("tile").reset_index(drop=True)
        annual=dict(np.load(d/"annual_native.npz"))
        info.update(original_reused=True,geometry=dict(distinct_cells=len(annual["grid_y"]),matched_le100=int((ref.distance_km<=100).sum()),median_distance_km=float(ref.distance_km.median()),maximum_distance_km=float(ref.distance_km.max())))
        geos=None
    else:
        ref,py,px,geos,geom=map_new(stores,f,b)
        annual={"grid_y":py,"grid_x":px}
        info.update(original_reused=False,geometry=geom)
        print("GEOMETRY_PASS",model,json.dumps(geom),flush=True)
        for v in AXES:
            with open_store(stores[v,"historical"]) as ds:
                la,lo,_=geometry(ds,v)
                assert np.allclose(la,geos[v][0],rtol=0,atol=1e-6,equal_nan=True) and np.allclose(lo,geos[v][1],rtol=0,atol=1e-6,equal_nan=True)
                data=extract_points(ds,v,"historical",py,px)
                annual[v+"__historical"]=data.reshape(20,4,len(py)).mean(axis=1)
        annual["historical_years"]=np.arange(1995,2015)
    assert np.array_equal(ref.tile,b.tile) and np.array_equal(ref.block,b.block)
    hist,support=metrics(b,ref,annual)
    pd.DataFrame(hist).to_csv(out/"historical_diagnostics.csv",index=False)
    support.to_csv(out/"historical_support.csv",index=False)
    info["historical_complete_tiles"]=int(support.historical_complete.sum())
    print("HISTORICAL_DIAGNOSTICS",model,json.dumps(hist),flush=True)
    ref.to_csv(out/"mapping.csv",index=False)
    (out/"historical_receipt.json").write_text(json.dumps(info,indent=2))
    if model not in OLD:
        for e in EXPS[1:]:
            for v in AXES:
                with open_store(stores[v,e]) as ds:
                    la,lo,_=geometry(ds,v)
                    if la.shape!=geos[v][0].shape or not np.allclose(la,geos[v][0],rtol=0,atol=1e-6,equal_nan=True) or not np.allclose(lo,geos[v][1],rtol=0,atol=1e-6,equal_nan=True):raise GeometryHold(("within-variable grid differs by experiment",v,e))
                    val=extract_points(ds,v,e,py,px)
                    annual[v+"__"+e]=val.reshape(86,4,len(py)).mean(axis=1)
                    print("ANNUAL_SOURCE_PASS",model,v,e,"valid",int(np.isfinite(annual[v+"__"+e]).sum()),flush=True)
            annual[e+"_years"]=np.arange(2015,2101)
    n=len(annual["grid_y"]);lookup={c:i for i,c in enumerate(zip(annual["grid_y"],annual["grid_x"]))}
    ix=[lookup[c] for c in zip(ref.grid_y,ref.grid_x)]
    ok=(ref.distance_km.to_numpy()<=100)
    for e in EXPS:
        assert np.array_equal(annual[e+"_years"],list(YEARS[e]))
        for v in AXES:
            a=annual[v+"__"+e]
            assert a.shape==(len(YEARS[e]),n)
            ok&=np.isfinite(a[:,ix]).all(axis=0)
    info.update(status="COMPLETE_ANNUAL_EXTRACTION",complete_tiles=int(ok.sum()),complete_recorded=int((ok&b.recorded_any).sum()),complete_area_pct=float(100*b.rock_area_m2[ok].sum()/b.rock_area_m2.sum()))
    np.savez_compressed(out/"annual_native.npz",**annual)
    (out/"receipt.json").write_text(json.dumps(info,indent=2))
    print("MODEL_GATE",json.dumps(info),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("receipt",type=Path);p.add_argument("out",type=Path);p.add_argument("model");p.add_argument("--old-root",type=Path,default=Path("old"));a=p.parse_args()
    try:run(a.root,a.receipt,a.out,a.model,a.old_root)
    except Exception as e:
        a.out.mkdir(parents=True,exist_ok=True)
        status="GEOMETRY_HOLD" if isinstance(e,GeometryHold) else "TECHNICAL_HOLD"
        record=dict(model=a.model,status=status,error=repr(e),traceback=traceback.format_exc())
        (a.out/"failure.json").write_text(json.dumps(record,indent=2))
        print("MODEL_GATE",json.dumps(record),flush=True)
        raise
