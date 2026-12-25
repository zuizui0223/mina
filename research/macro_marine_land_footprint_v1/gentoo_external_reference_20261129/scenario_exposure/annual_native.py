"""Annual native extraction: exact archived mapping, metadata and overlapping monthly replay."""
import argparse, hashlib, io, json, sys, urllib.request, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import fsspec
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"diagnostics"))
from thermal_gap import source, AXES
from polynya_future_overlap import PINS

MODELS={"ACCESS-CM2":"r1i1p1f1","BCC-CSM2-MR":"r1i1p1f1","CESM2":"r4i1p1f1"}
EXPS=["historical","ssp245","ssp585"]
YEARS={"historical":range(1995,2015),"ssp245":range(2015,2101),"ssp585":range(2015,2101)}
MONTHS=(8,9,10,11)

def member(z,name):
    names=[n for n in z.namelist() if Path(n).name==name]
    assert len(names)==1,(name,names)
    return z.read(names[0])

def hash_array(a):
    return hashlib.sha256(np.ascontiguousarray(a,dtype="<f8").tobytes()).hexdigest()

def normalize(a,v,units):
    a=np.asarray(a,dtype=np.float64)
    if v=="siconc":
        assert units in ("%","percent","percentage","1","fraction"),units
        if units in ("1","fraction"):a*=100
        good=(a>=-.001)&(a<=100.001)
    elif v=="sos":
        assert units in ("0.001","psu","1e-3","1.e-3","g kg-1","g/kg"),units
        good=(a>0)&(a<=50)
    else:
        assert units in ("K","kelvin","degC","degrees_C","degree_Celsius","degrees_Celsius"),units
        if units in ("K","kelvin"):a-=273.15
        good=(a>=-5)&(a<=45)
    return np.where(np.isfinite(a)&good,a,np.nan)

def check_metadata(meta):
    url=meta["url"].rstrip("/")
    assert url.startswith("https://storage.googleapis.com/cmip6/"),url
    with urllib.request.urlopen(url+"/.zmetadata",timeout=60) as f:raw=f.read(10000001)
    assert len(raw)<=10000000 and hashlib.sha256(raw).hexdigest()==meta["metadata_sha256"],("Metadata mismatch",url)
    return url

def extract(meta,model,v,e,py,px):
    url=check_metadata(meta)
    expected=[(y,m) for y in YEARS[e] for m in MONTHS]
    with xr.open_zarr(fsspec.get_mapper(url,client_kwargs={"trust_env":True}),consolidated=True,chunks=None,decode_times=xr.coders.CFDatetimeCoder(use_cftime=True)) as ds:
        da=ds[v];dims=tuple(d for d in da.dims if d!="time")
        assert len(dims)==2 and da.dims[0]=="time"
        assert ds.attrs.get("source_id",model)==model
        assert ds.attrs.get("experiment_id",e)==e
        assert ds.attrs.get("variant_label",MODELS[model])==MODELS[model]
        if e!="historical" and ds.attrs.get("parent_variant_label"):
            assert ds.attrs["parent_variant_label"]==MODELS[model]
        la=next(k for k in ("latitude","lat","nav_lat") if k in ds)
        lo=next(k for k in ("longitude","lon","nav_lon") if k in ds)
        lat,lon=xr.broadcast(ds[la],ds[lo])
        lat=np.asarray(lat.transpose(*dims).values,float)
        rawlon=np.asarray(lon.transpose(*dims).values,float)
        if model=="CESM2":
            valid=np.isfinite(lat)&(abs(lat)<=90)&np.isfinite(rawlon)&(abs(rawlon)<=360)
            lat=np.where(valid,lat,np.nan);lon=np.where(valid,(rawlon+180)%360-180,np.nan)
        else:lon=(rawlon+180)%360-180
        assert list(lat.shape)==meta["shape"]
        assert hash_array(lat)==meta["lat_sha256"] and hash_array(lon)==meta["lon_sha256"],("Geometry mismatch",model,v,e)
        times=list(ds.time.values)
        wanted=set(expected)
        ix=[i for i,t in enumerate(times) if (int(t.year),int(t.month)) in wanted]
        got=[(int(times[i].year),int(times[i].month)) for i in ix]
        assert got==expected and len(set(got))==len(expected),(model,v,e,"Time support")
        units=da.attrs.get("units","")
        assert units==meta["units"]
        # Original V31 extraction used full native spatial grids for the selected seasonal months.
        # Read in 20-year batches to bound memory, then retain the pre-existing cell indices only.
        arrays=[]
        for start in range(0,len(ix),80):
            val=da.isel(time=ix[start:start+80]).values[:,py,px]
            arrays.append(normalize(val,v,units))
        data=np.concatenate(arrays,axis=0)
        assert data.shape==(len(expected),len(py))
        return data,expected

def run(root,out,model):
    out.mkdir(parents=True,exist_ok=True)
    f=root/(model+".zip")
    assert hashlib.sha256(f.read_bytes()).hexdigest()==PINS[model],f
    with zipfile.ZipFile(f) as z:
        assert z.testzip() is None
        receipt=json.loads(member(z,"source_metadata.json"))
        result=json.loads(member(z,"result.json"))
        mapping=pd.read_csv(io.BytesIO(member(z,"mapping.csv")))
        old=np.load(io.BytesIO(member(z,"native_monthly.npz")))
        assert result["model"]==model and result["member"]==MODELS[model] and result["source_stores_verified"]==9
        assert len(mapping)==1722 and not mapping.tile.duplicated().any()
        stores={(m["variable"],m["experiment"]):m for m in receipt["stores"]}
        assert set(stores)=={(v,e) for v in AXES for e in EXPS}
        panel=source(root,"future","primary_tile_scenarios.csv")
        base=panel.query("model==@model and experiment=='ssp245' and period=='2041-2060'").sort_values("tile")
        base=base[["tile","block","distance_km"]].merge(mapping,on=["tile","block"],how="left",validate="one_to_one",suffixes=("_panel",""))
        assert len(base)==1401 and base.block.nunique()==56 and np.allclose(base.distance_km,base.distance_km_panel,atol=1e-9,rtol=1e-10)
        assert (base.distance_km<=100).all()
        cells=sorted(set(zip(base.grid_y,base.grid_x)))
        assert len(cells)=={"ACCESS-CM2":183,"BCC-CSM2-MR":143,"CESM2":156}[model]
        original=list(zip(old["grid_y"],old["grid_x"]))
        assert len(set(original))==len(original)
        lookup={cell:i for i,cell in enumerate(original)}
        take=[lookup[cell] for cell in cells]
        py,px=np.array(cells,dtype=int).T
        report=[]; annual={"grid_y":py,"grid_x":px}
        for v in AXES:
            for e in EXPS:
                key=v+"__"+e
                meta=stores[v,e]
                print("OPEN",model,key,meta["url"],flush=True)
                # Historical monthly source is already complete and independently archived.
                # Recheck its metadata and re-read all months, as for the future paths.
                data,keys=extract(meta,model,v,e,py,px)
                oldkeys=[tuple(k) for k in receipt["keys"][key]]
                oldvals=old[key][:,take]
                pos={k:i for i,k in enumerate(keys)}
                assert len(set(oldkeys))==len(oldkeys) and all(k in pos for k in oldkeys)
                overlap=data[[pos[k] for k in oldkeys]]
                assert np.array_equal(np.isfinite(overlap),np.isfinite(oldvals)),(model,key,"Missingness mismatch")
                assert np.allclose(overlap,oldvals,rtol=0,atol=1e-10,equal_nan=True),(model,key,"Old monthly mismatch")
                delta=float(np.max(np.abs(overlap[np.isfinite(overlap)]-oldvals[np.isfinite(oldvals)])))
                a=data.reshape(len(YEARS[e]),4,len(cells))
                # A missing seasonal month invalidates the annual seasonal mean.
                annual[key]=a.mean(axis=1)
                annual[e+"_years"]=np.array(list(YEARS[e]))
                report.append(dict(variable=v,experiment=e,metadata_sha256=meta["metadata_sha256"],source_url=meta["url"],years=len(YEARS[e]),cells=len(cells),months=len(keys),matched_old_values=int(np.isfinite(overlap).sum()),max_old_monthly_error=delta,valid_annual=int(np.isfinite(annual[key]).sum()),total_annual=annual[key].size))
                print("PASS",json.dumps(report[-1]),flush=True)
        np.savez_compressed(out/"annual_native.npz",**annual)
        base[["tile","block","grid_y","grid_x","grid_lat","grid_lon","distance_km"]].to_csv(out/"mapping.csv",index=False)
        (out/"receipt.json").write_text(json.dumps({"model":model,"member":MODELS[model],"archive_sha256":PINS[model],"stores":report,"status":"ALL_NINE_SOURCE_REPLAYED"},indent=2))
        print("SOURCE_GATE_PASS",model,len(report),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("out",type=Path);p.add_argument("model",choices=MODELS);a=p.parse_args()
    run(a.root,a.out,a.model)
