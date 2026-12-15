"""One-model full-DJF feasibility extraction. Read each original time chunk once."""
import sys,json,hashlib,zipfile,base64,zlib,io,traceback
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"ecological_connection"))
import cmip6_offshore_accessibility as c
native=c.native
O=Path("vertical_pilot");O.mkdir(exist_ok=True)
MODEL=sys.argv[1]
SURFACE_PIN=sys.argv[2]
EXPS=("historical","ssp245","ssp585")
VARS=("thetao","so")
TILES=[146398,147097,147099,147788,147789,147799,147800,148488,148500,149898,150601,151299,151999,154101,154801,154802,154803,155501,155502,156202,156203,156895,156896,156902,156903,157601,158301,158302,159697,159702,160398,160402,160403,161103,161104,161804,161805,167409]
MASK="eJztVkEOgjAQXOKBZ/QpPA0SHwY3jz4BjQePkngoxlosHGR32yAVbEzsHEhnutNZApR2XUREREQolG75ErSJv4P2tzxWzvNab88FlfMEMY7lcN1yT8WFA1tEAytoNtMFKmEJdMGC0DZFRhMuSC1hmjXmxm5O0RogjyrF5BqqhQhfyHF4RDL+KvALpBaFlYvcEfhpmW0nI3MAlLcA5CMcFMipVBmJZRgFBJUasMu6AiDhmrYy+1hhSRG/DNepqg7dxByUH/qsG6zfOe6+0dwgGWf+G5vOKc0IY5uwnJik7IwJOT0Qgn/X+ASl3DUadSdcxvEHcnqNcN4XoZ9Rh2ep"
def sha(b):return hashlib.sha256(b).hexdigest()
def readzip(path,pin):
    assert sha(Path(path).read_bytes())==pin,(path,"hash")
    return zipfile.ZipFile(path)
def ix(ds,e):
    lo,hi=(1995,2014) if e=="historical" else (2081,2100)
    want=[(y,m) for y in range(lo,hi+1) for m in (1,2,12)]
    ids=[i for i,t in enumerate(ds.time.values) if lo<=int(t.year)<=hi and int(t.month) in (1,2,12)]
    assert [(int(ds.time.values[i].year),int(ds.time.values[i].month)) for i in ids]==want
    return np.array(ids,int)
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
    # Inspect all vertical stores and EXACT chunk budget before reading climate values.
    stores={(r["variable_id"],r["experiment_id"]):r for r in inv["stores"] if r["source_id"]==MODEL}
    assert len(stores)==6 and all(r["status"]=="verified_metadata" for r in stores.values())
    vd={};depth={};timeids={};budget=[]
    for key,r in stores.items():
        v,e=key
        with native.open_store(r) as ds:
            dim=r["dimensions"][1];z=ds[dim]
            assert z.ndim==1 and z.attrs.get("positive")=="down"
            zz=np.asarray(z.values,float);u=z.attrs["units"]
            if u in ("cm","centimeter","centimeters"):zz/=100
            else:assert u in ("m","meter","meters")
            assert np.all(np.isfinite(zz)) and np.all(np.diff(zz)>0) and zz.min()>=0
            depth[key]=zz;timeids[key]=ix(ds,e)
            la,lo,_=native.geometry(ds.isel({dim:0},drop=True),v);vd[key]=c.unique_centers(la,lo)
            chunks=np.array(r["chunks"]);shape=np.array(r["shape"]);assert np.all(chunks[1:]==shape[1:]),("chunk layout changed",key)
            n=len(np.unique(timeids[key]//chunks[0]))
            cost=int(n*np.prod(chunks)*np.dtype(r["dtype"]).itemsize)
            budget.append(dict(variable=v,experiment=e,depths_m=zz.tolist(),time_chunks=n,decoded_bytes=cost))
    total=sum(a["decoded_bytes"] for a in budget)
    (O/"budget.json").write_text(json.dumps(dict(model=MODEL,decoded_bytes=total,entries=budget),indent=2));print("BUDGET",total,flush=True)
    assert total<=36000000000,("decoded budget HOLD",total)
    assert max(int(np.prod(r["chunks"]))*np.dtype(r["dtype"]).itemsize for r in stores.values())<=1000000000, "individual chunk memory HOLD"
    bkey=("thetao","historical")
    zs=depth[bkey];levels=np.array([z for z in zs if z<=100 and all(np.min(abs(w-z))<=1e-4 for w in depth.values())])
    assert len(levels)>=3 and levels[0]<=10 and np.sum(levels<=50)>=2 and np.any(levels>50),("depth gate",levels)
    # Rebuild the original 9-surface mapping exactly, no wet/deep rescue.
    surface={(r["variable_id"],r["experiment_id"]):r for r in inv["original_surface_stores"] if r["source_id"]==MODEL}
    assert len(surface)==9
    prev={(r["variable"],r["experiment"]):r for r in rec["sources"]}
    for k,r in surface.items():assert prev[k]["metadata_sha256"]==r["metadata_sha256"] and prev[k]["zstore"]==r["zstore"]
    gs={};maps={};base=("siconc","historical")
    for key in [base]+sorted(set(surface)-{base}):
        v,e=key
        with native.open_store(surface[key]) as ds:
            la,lo,_=native.geometry(ds,v);g=c.unique_centers(la,lo);c.timeindices(ds,e)
        gs[key]=g
        if key==base:ref=g;maps[key]=np.arange(len(g["y"]));continue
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
    basecells=mapped[use];valid=np.ones(len(use),bool);vmap={};stats=[]
    for key,g in vd.items():
        mm,stat=c.correspondence(ref,g);assert stat["match_fraction"]>=.95,stat
        a=mm[basecells];valid&=a>=0;vmap[key]=a;stats.append(dict(variable=key[0],experiment=key[1],**stat))
    # No reassignment: unmatched original centers retained as missing.
    fields={}
    for key,r in stores.items():
        v,e=key;g=vd[key];j=vmap[key][valid];unique,rev=np.unique(j,return_inverse=True)
        iz=np.array([np.argmin(abs(depth[key]-z)) for z in levels]);assert np.all(abs(depth[key][iz]-levels)<=1e-4)
        it=timeids[key];ct=r["chunks"][0];arr=np.full((60,len(levels),len(unique)),np.nan)
        with native.open_store(r) as ds:
            for k in np.unique(it//ct):
                start=int(k*ct);stop=min(start+ct,r["shape"][0]);pos=np.flatnonzero(it//ct==k)
                # Read exactly one contiguous native time chunk. Select paired cells in RAM.
                block=ds[v].isel(time=slice(start,stop)).values
                assert block.shape[1:]==tuple(r["shape"][1:])
                a=block[(it[pos]-start)[:,None,None],iz[None,:,None],g["y"][unique][None,None,:],g["x"][unique][None,None,:]]
                arr[pos]=native.normalize(a,"tos" if v=="thetao" else "sos","0.001" if r["units"]=="1e-03" else r["units"])
                del block,a
            print("EXTRACTED",v,e,arr.shape,flush=True)
        x=arr.reshape(20,3,len(levels),len(unique)).mean(0)
        y=np.full((3,len(use),len(levels)),np.nan);y[:,valid,:]=x[:,:,rev].transpose(0,2,1);fields[key]=y
    a={e:np.stack([fields[v,e] for v in VARS],-1) for e in EXPS}
    np.savez_compressed(O/"vertical_fields.npz",sample_id=old["sample_id"][use],raw_index=use,lat=old["lat"][use],lon=old["lon"][use],native_index=old["native_index"][use],depth_m=levels,**a)
    report=dict(status="EXTRACTED",model=MODEL,depth_m=levels.tolist(),original_common=int(common.sum()),selected_centers=len(use),geometry_matches=int(valid.sum()),all_depth_complete=int(np.logical_and.reduce([np.isfinite(v).all(axis=(0,2,3)) for v in a.values()]).sum()),decoded_bytes=total,original_native_replay=True,geometry=stats)
    (O/"receipt.json").write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
try:main()
except Exception as e:
    (O/"failure.json").write_text(json.dumps(dict(error=repr(e),traceback=traceback.format_exc()),indent=2));raise
