"""Warming-level extensions of original frozen 13-model analysis."""
import sys,json,hashlib,zipfile,base64,zlib,io,traceback
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"ecological_connection"))
import cmip6_offshore_accessibility as c
native=c.native
O=Path("warming_output");O.mkdir(exist_ok=True)
MODEL=sys.argv[1]
SURFACE_PIN=sys.argv[2]
SCEN=sys.argv[3]
BASE_PIN=sys.argv[4]
EXPS=("historical","ssp245","ssp585")
VARS=("thetao","so")
TILES=[146398,147097,147099,147788,147789,147799,147800,148488,148500,149898,150601,151299,151999,154101,154801,154802,154803,155501,155502,156202,156203,156895,156896,156902,156903,157601,158301,158302,159697,159702,160398,160402,160403,161103,161104,161804,161805,167409]
MASK="eJztVkEOgjAQXOKBZ/QpPA0SHwY3jz4BjQePkngoxlosHGR32yAVbEzsHEhnutNZApR2XUREREQolG75ErSJv4P2tzxWzvNab88FlfMEMY7lcN1yT8WFA1tEAytoNtMFKmEJdMGC0DZFRhMuSC1hmjXmxm5O0RogjyrF5BqqhQhfyHF4RDL+KvALpBaFlYvcEfhpmW0nI3MAlLcA5CMcFMipVBmJZRgFBJUasMu6AiDhmrYy+1hhSRG/DNepqg7dxByUH/qsG6zfOe6+0dwgGWf+G5vOKc0IY5uwnJik7IwJOT0Qgn/X+ASl3DUadSdcxvEHcnqNcN4XoZ9Rh2ep"
def sha(b):return hashlib.sha256(b).hexdigest()
def readzip(path,pin):
    assert sha(Path(path).read_bytes())==pin,(path,"hash")
    return zipfile.ZipFile(path)

import xarray as xr
import fsspec
from pyproj import Geod
def open_tas(r):
    url=r["zstore"].replace("gs://","https://storage.googleapis.com/").rstrip("/")
    try:
        return xr.open_zarr(fsspec.get_mapper(url),consolidated=True,decode_times=True,use_cftime=True)
    except ValueError as e:
        if "cannot reshape" not in str(e):raise
        # Same pinned store, direct array metadata rather than stale consolidated index.
        import urllib.request
        direct={}
        for key in (".zattrs","time/.zarray","time/.zattrs","tas/.zarray","tas/.zattrs"):
            with urllib.request.urlopen(url+"/"+key,timeout=60) as f:direct[key]=sha(f.read())
        print("Direct metadata fallback",json.dumps(dict(store=url,hashes=direct,error=str(e))),flush=True)
        return xr.open_zarr(fsspec.get_mapper(url),consolidated=False,decode_times=True,use_cftime=True)
def gmst(row):
    url=row["zstore"].replace("gs://","https://storage.googleapis.com/").rstrip("/")
    import urllib.request
    with urllib.request.urlopen(url+"/.zmetadata",timeout=60) as res: assert sha(res.read())==row["metadata_sha256"]
    with open_tas(row) as ds:
        assert ds.attrs.get("variant_label")==row["member_id"] and ds.attrs.get("experiment_id")==row["experiment_id"]
        x=ds.tas
        assert set(x.dims)=={"time","lat","lon"} and x.attrs["units"] in ("K","kelvin")
        lat=ds.lat.values; lon=ds.lon.values
        assert len(lat)>2 and np.all(np.diff(lat)>0) and len(lon)>2
        dl=np.diff(np.sort(lon%360));assert np.allclose(dl,dl[0]) and np.isclose(dl[0]*len(lon),360)
        # Gaussian latitude weights are exact quadrature on sin(latitude).
        from scipy.special import roots_legendre
        nodes,gauss=roots_legendre(len(lat))
        if np.allclose(np.sin(np.deg2rad(lat)),nodes,atol=2e-6,rtol=0):
            weights=gauss
            print("GMST Gaussian grid",row["source_id"],len(lat),flush=True)
        else:
            b=ds.lat.attrs.get("bounds")
            if b in ds:
                bound=ds[b]
                print("Latitude bounds",row["source_id"],row["experiment_id"],bound.dims,bound.shape,flush=True)
                assert "lat" in bound.dims
                bdim=[d for d in bound.dims if d!="lat" and bound.sizes[d]==2]
                assert len(bdim)==1,(bound.dims,bound.shape)
                extra=[d for d in bound.dims if d not in ("lat",bdim[0])]
                z=bound.transpose(*extra,"lat",bdim[0]).values
                z=z.reshape(-1,len(lat),2)
                assert np.isfinite(z).all() and np.allclose(z,z[0],rtol=0,atol=1e-7),"time-varying latitude bounds"
                bounds=np.sort(z[0],axis=1)
                assert bounds.shape==(len(lat),2)
            else:
                assert np.allclose(np.diff(lat),np.diff(lat)[0])
                mid=(lat[1:]+lat[:-1])/2; bounds=np.stack([np.r_[-90,mid],np.r_[mid,90]],1)
            assert np.isclose(bounds[0,0],-90,atol=1e-4) and np.isclose(bounds[-1,1],90,atol=1e-4) and np.allclose(bounds[:-1,1],bounds[1:,0],atol=1e-4,rtol=0)
            assert np.all((lat>=bounds[:,0])&(lat<=bounds[:,1]))
            weights=np.diff(np.sin(np.deg2rad(bounds)),axis=1).ravel()
        assert np.all(weights>0) and np.isclose(weights.sum(),2,atol=1e-6)
        w=xr.DataArray(weights,dims="lat",coords={"lat":ds.lat})
        out=[]
        for start in range(0,ds.sizes["time"],120):
            chunk=x.isel(time=slice(start,start+120)).load()
            assert np.isfinite(chunk).all()
            vals=chunk.weighted(w).mean(("lat","lon")).values
            out.extend((int(t.year),int(t.month),int(t.daysinmonth),float(v)) for t,v in zip(chunk.time.values,vals))
    df=pd.DataFrame(out,columns=["year","month","days","tas"])
    assert not df.duplicated(["year","month"]).any()
    return df
def windows(rows):
    h=gmst(rows["historical"]); f=gmst(rows[SCEN])
    def avg(d,l,u):
        q=d.query("@l<=year<=@u"); assert len(q)==12*(u-l+1)
        return float(np.average(q.tas,weights=q.days))
    baseline=avg(h,1850,1900)
    all_years=pd.concat([h[h.year<=2014],f[f.year>=2015]])
    candidates={start:avg(all_years,start,start+19)-baseline for start in range(2015,2082)}
    w=[dict(start=l,end=l+19,warming=candidates[l],label=f"calendar_{l}") for l in (2021,2041,2061,2081)]
    for level in (1.5,2,3,4):
        cross=next((s for s,v in candidates.items() if v>=level),None)
        if cross is not None:w.append(dict(start=cross,end=cross+19,warming=candidates[cross],label="gwl_"+str(level)))
        else:w.append(dict(start=None,end=None,warming=None,label="gwl_"+str(level)))
    (O/"warming_windows.json").write_text(json.dumps(dict(model=MODEL,scenario=SCEN,baseline=baseline,windows=w,annual_running=candidates),indent=2))
    return w
def open_ocean(r):
    try:return native.open_store(r)
    except ValueError as e:
        if MODEL!="CanESM5" or SCEN!="ssp126" or "cannot reshape" not in str(e):raise
        # Diagnose the same pinned store; do not reshape a malformed time chunk.
        # Direct metadata can supersede the consolidated index only if all actual
        # coordinate and data shapes, chunks, identity, and calendar validate.
        import urllib.request
        url=r["zstore"].replace("gs://","https://storage.googleapis.com/").rstrip("/")
        def fetch(k):
            with urllib.request.urlopen(url+"/"+k,timeout=60) as response:return response.read()
        raw=fetch(".zmetadata");assert sha(raw)==r["metadata_sha256"]
        m=json.loads(raw);direct={}
        for k in m["metadata"]:
            q=fetch(k);direct[k]=sha(q);m["metadata"][k]=json.loads(q)
        v=r["variable_id"];vmeta=m["metadata"][v+"/.zarray"];tmeta=m["metadata"]["time/.zarray"]
        print("Direct ocean metadata",v,vmeta["shape"],vmeta["chunks"],tmeta["shape"],tmeta["chunks"],flush=True)
        (O/("direct_"+v+"_metadata.json")).write_text(json.dumps(dict(store=url,original_sha=r["metadata_sha256"],direct_hashes=direct,variable_metadata=vmeta,time_metadata=tmeta),indent=2))
        assert vmeta["shape"][0]==tmeta["shape"][0] and vmeta["shape"][1:]==r["shape"][1:]
        from collections.abc import MutableMapping
        class Overlay(MutableMapping):
            def __init__(self,base,m):self.base=base;self.shadow={".zmetadata":json.dumps(m).encode()}
            def __getitem__(self,k):return self.shadow[k] if k in self.shadow else self.base[k]
            def __setitem__(self,k,v):raise TypeError("read only")
            def __delitem__(self,k):raise TypeError("read only")
            def __iter__(self):return iter(self.base)
            def __len__(self):return len(self.base)
            def __contains__(self,k):return k in self.shadow or k in self.base
        ds=xr.open_zarr(Overlay(fsspec.get_mapper(url,client_kwargs={"trust_env":True}),m),consolidated=True,chunks=None,decode_times=xr.coders.CFDatetimeCoder(use_cftime=True))
        for k,val in (("source_id",r["source_id"]),("experiment_id",r["experiment_id"]),("variant_label",r["member_id"])):assert ds.attrs.get(k)==val
        assert ds.attrs.get("parent_variant_label",r["member_id"])==r["member_id"]
        assert list(ds[v].shape)==vmeta["shape"] and len(ds.time)==tmeta["shape"][0]
        r.update(shape=vmeta["shape"],chunks=vmeta["chunks"],dtype=vmeta["dtype"])
        return ds
def main():
    with readzip("inventory.zip","7cde44d958bf402e0abd06b23e6a7b817d717330e145a83020536fbd0084a3d1") as z:inv=json.loads(z.read("inventory.json"))
    with readzip("surface.zip",SURFACE_PIN) as z:
        rec=json.loads(z.read("receipt.json"))
        with np.load(io.BytesIO(z.read("offshore_fields.npz")),allow_pickle=False) as a:old={k:a[k] for k in a.files}
    with readzip("frame.zip","13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060") as z:
        f=pd.read_csv(z.open("opportunity_tiles.csv")).query("band_km==5")
    tiles=f[f.tile.isin(TILES)].sort_values("tile");assert len(tiles)==38 and tiles.block.nunique()==4
    common=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(MASK)),np.uint8))[:34135].astype(bool)
    assert common.sum()==33711 and sha(common.tobytes())=="9f6c0b291ad4bfa823e172a940c9b3cf8b431ecc8a3b8c322935cd31d7087d13"
    assert np.all(old["valid"][common]) and len(old["sample_id"])==34135
    needed=np.zeros(len(common),bool)
    for t in tiles.itertuples():
        d=c.geo_radius(t.lat,t.lon,old["lat"],old["lon"]);needed|=(d>2)&(d<=1000)&common
    use=np.flatnonzero(needed)

    with readzip("baseline.zip",BASE_PIN) as z:
        n=[p for p in z.namelist() if Path(p).name=="vertical_fields.npz"]; assert len(n)==1
        with np.load(io.BytesIO(z.read(n[0])),allow_pickle=False) as x: base=dict(x)
    assert np.array_equal(base["raw_index"],use) and np.array_equal(base["native_index"],old["native_index"][use])
    # Rebuild the original 9-surface mapping exactly, no wet/deep rescue.
    surface={(r["variable_id"],r["experiment_id"]):r for r in inv["original_surface_stores"] if r["source_id"]==MODEL}
    assert len(surface)==9
    prev={(r["variable"],r["experiment"]):r for r in rec["sources"]}
    for k,r in surface.items():assert prev[k]["metadata_sha256"]==r["metadata_sha256"] and prev[k]["zstore"]==r["zstore"]
    gs={};maps={};surface_base=("siconc","historical")
    for key in [surface_base]+sorted(set(surface)-{surface_base}):
        v,e=key
        with native.open_store(surface[key]) as ds:
            la,lo,_=native.geometry(ds,v);g=c.unique_centers(la,lo);c.timeindices(ds,e)
        gs[key]=g
        if key==surface_base:ref=g;maps[key]=np.arange(len(g["y"]));continue
        m,stat=c.correspondence(ref,g);assert stat["match_fraction"]>=.95;maps[key]=m
    wet=np.logical_and.reduce([x>=0 for x in maps.values()])
    for v in c.AXES:
        key=(v,"historical");g=gs[key];sel=np.flatnonzero(wet);j=maps[key][sel]
        with native.open_store(surface[key]) as ds:
            ii=c.timeindices(ds,"historical")
            a=native.normalize(ds[v].isel(time=ii[:3]).values,v,ds[v].attrs["units"])
        wet[sel[~np.isfinite(a[:,g["y"][j],g["x"][j]]).all(0)]]=False
    ids=np.flatnonzero(wet);tree=cKDTree(ref["xyz"][ids]);_,j=tree.query(native.xyz(old["lat"],old["lon"]));mapped=ids[j]
    md=native.GEOD.inv(old["lon"],old["lat"],ref["lon"][mapped],ref["lat"][mapped])[2]/1000
    ok=np.isfinite(md)&(md<=100);selected=np.unique(mapped[ok]);back=np.searchsorted(selected,mapped);back[~ok]=0
    assert np.array_equal(back,old["native_index"])
    assert np.allclose(md,old["mapping_km"],atol=1e-7,rtol=0,equal_nan=True)
    basecells=mapped[use]
    np.savez_compressed(O/"native_geometry.npz",lat=ref["lat"][basecells],lon=ref["lon"][basecells])
    print("Original native geometry verified",MODEL,len(basecells),flush=True)
    new=json.loads(Path("catalog_rows.json").read_text()); rows=[r for r in new if r["source_id"]==MODEL]
    tas={r["experiment_id"]:r for r in rows if r["variable_id"]=="tas" and r["status"]=="verified_metadata"}
    assert {"historical",SCEN}<=set(tas), "missing same-member tas"
    w=windows(tas); periods=sorted({(j["start"],j["end"]) for j in w if j["start"] is not None})
    stores={(r["variable_id"],r["experiment_id"]):r for r in inv["stores"] if r["source_id"]==MODEL and r["experiment_id"]==SCEN}
    if SCEN=="ssp126":stores={(r["variable_id"],SCEN):r for r in rows if r["experiment_id"]==SCEN and r["variable_id"] in VARS and r["status"]=="verified_metadata"}
    assert len(stores)==2 and all(r["status"]=="verified_metadata" for r in stores.values()),"missing exact original member ocean store"
    levels=base["depth_m"]; vd={};depth={};timeids={};budget=[]
    for key,r in stores.items():
        v,e=key
        with open_ocean(r) as ds:
            dim=r["dimensions"][1];z=ds[dim];assert z.ndim==1 and z.attrs.get("positive")=="down"
            zz=np.asarray(z.values,float);u=z.attrs["units"]
            if u in ("cm","centimeter","centimeters"):zz/=100
            else:assert u in ("m","meter","meters")
            assert np.all(np.diff(zz)>0) and all(np.min(abs(zz-j))<=1e-4 for j in levels)
            depth[key]=zz
            all_t=[(int(t.year),int(t.month)) for t in ds.time.values]
            ids={}
            for l,h in periods:
                wanted=[(y,m) for y in range(l,h+1) for m in (1,2,12)]
                ix=np.array([i for i,t in enumerate(all_t) if l<=t[0]<=h and t[1] in (1,2,12)])
                assert [all_t[i] for i in ix]==wanted,(MODEL,SCEN,l,h,"calendar")
                ids[l]=ix
            timeids[key]=ids
            la,lo,_=native.geometry(ds.isel({dim:0},drop=True),v);vd[key]=c.unique_centers(la,lo)
            chunks=np.array(r["chunks"]);shape=np.array(r["shape"]);assert np.all(chunks[1:]==shape[1:])
            ch=np.unique(np.concatenate(list(ids.values()))//chunks[0])
            one=int(np.prod(chunks))*np.dtype(r["dtype"]).itemsize
            assert one<=1e9
            budget.append(dict(variable=v,decoded_bytes=int(len(ch)*one),chunks=len(ch)))
    total=sum(j["decoded_bytes"] for j in budget)
    (O/"budget.json").write_text(json.dumps(dict(model=MODEL,scenario=SCEN,decoded_bytes=total,items=budget),indent=2))
    assert total<=100e9,("scenario decoded budget",total)
    valid=np.ones(len(use),bool);vmap={};stats=[]
    for key,g in vd.items():
        mm,stat=c.correspondence(ref,g);assert stat["match_fraction"]>=.95,stat
        a=mm[basecells];valid&=a>=0;vmap[key]=a;stats.append(dict(variable=key[0],experiment=key[1],**stat))

    assert np.all(valid[np.isfinite(base["historical"]).all(axis=(0,2,3))]),"geometry missing originally complete column"
    np.savez_compressed(O/"native_geometry.npz",lat=ref["lat"][basecells],lon=ref["lon"][basecells])
    fields={}
    for key,r in stores.items():
        v,e=key;g=vd[key];j=vmap[key][valid];unique,rev=np.unique(j,return_inverse=True)
        iz=np.array([np.argmin(abs(depth[key]-z)) for z in levels]);ct=r["chunks"][0]
        ii=timeids[key]; arrays={l:np.full((60,len(levels),len(unique)),np.nan) for l in ii}
        with open_ocean(r) as ds:
            for k in np.unique(np.concatenate(list(ii.values()))//ct):
                start=int(k*ct);stop=min(start+ct,r["shape"][0]);block=ds[v].isel(time=slice(start,stop)).values
                for l,it in ii.items():
                    pos=np.flatnonzero(it//ct==k)
                    if len(pos):
                        a=block[(it[pos]-start)[:,None,None],iz[None,:,None],g["y"][unique][None,None,:],g["x"][unique][None,None,:]]
                        arrays[l][pos]=native.normalize(a,"tos" if v=="thetao" else "sos","0.001" if r["units"] in ("1e-03","1e-3","1.e-3") else r["units"])
                del block
            print("EXTRACTED",MODEL,SCEN,v,flush=True)
        for l,arr in arrays.items():
            x=arr.reshape(20,3,len(levels),len(unique)).mean(0);y=np.full((3,len(use),len(levels)),np.nan)
            y[:,valid,:]=x[:,:,rev].transpose(0,2,1);fields[v,l]=y
    out={str(l):np.stack([fields[v,l] for v in VARS],-1) for l,h in periods}
    if SCEN in ("ssp245","ssp585"):
        np.testing.assert_allclose(out["2081"],base[SCEN],atol=1e-10,rtol=0,equal_nan=True)
    np.savez_compressed(O/"future_fields.npz",**out)
    np.savez_compressed(O/"native_geometry.npz",lat=ref["lat"][basecells],lon=ref["lon"][basecells])
    (O/"receipt.json").write_text(json.dumps(dict(status="EXTRACTED",model=MODEL,scenario=SCEN,decoded_bytes=total,late_replay=SCEN!="ssp126",n_periods=len(periods)),indent=2))
if __name__=="__main__":
    try:main()
    except Exception as e:
        (O/"failure.json").write_text(json.dumps(dict(error=repr(e),traceback=traceback.format_exc()),indent=2));raise
