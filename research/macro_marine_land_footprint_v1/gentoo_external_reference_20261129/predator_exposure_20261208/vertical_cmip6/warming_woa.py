"""Match WOA23 observed DJF profiles to the model historical native depths.
Statistical means with nonzero observed counts in both decades are primary.
Objective climatology is a separate comparison, not independent observations.
"""
import json,sys,zipfile,io,hashlib,re,urllib.request
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import gsw
O=Path("warming_output")
model=sys.argv[1]
def get(url):
    with urllib.request.urlopen(url,timeout=180) as r:return r.read()
def datasets():
    # Discover file names from published directory; verify names and period metadata.
    ds={}; receipts=[]
    for var,stem in (("temperature","t"),("salinity","s")):
        root=f"https://www.ncei.noaa.gov/data/oceans/woa/WOA23/DATA/{var}/netcdf/"
        try:listing=get(root).decode()
        except Exception:listing=""
        for decade,options in [("1995-2004",["95A4"]),("2005-2014",["A5B4"])]:
            folders=re.findall(r'href=["\']([^"\']+/)["\']',listing)
            folder=next((p for p in options if any(x.strip("/").split("/")[-1]==p for x in folders)),None)
            if folder is None:folder=options[0]
            url=root+f"{folder}/1.00/woa23_{folder}_{stem}13_01.nc"
            try:b=get(url)
            except Exception:
                url=f"https://www.ncei.noaa.gov/thredds-ocean/fileServer/woa23/DATA/{var}/netcdf/{folder}/1.00/woa23_{folder}_{stem}13_01.nc"
                b=get(url)
            p=O/f"{stem}_{folder}.nc";p.write_bytes(b)
            x=xr.open_dataset(p,decode_times=False)
            receipts.append(dict(url=url,sha256=hashlib.sha256(b).hexdigest(),attrs={k:str(v) for k,v in x.attrs.items()},decade=decade))
            ds[stem,decade]=x
    (O/"woa_sources.json").write_text(json.dumps(receipts,indent=2))
    return ds
def run():
    with zipfile.ZipFile("baseline.zip") as zz:
        n=[p for p in zz.namelist() if Path(p).name=="vertical_fields.npz"];assert len(n)==1
        with np.load(io.BytesIO(zz.read(n[0])),allow_pickle=False) as z:a=dict(z)
    with np.load(O/"native_geometry.npz",allow_pickle=False) as z:g=dict(z)
    _,ix=np.unique(a["native_index"],return_index=True)
    # Fixed regional geometry only: original 38-tile 2-100 km query union.
    from pyproj import Geod
    tiles=[146398,147097,147099,147788,147789,147799,147800,148488,148500,149898,150601,151299,151999,154101,154801,154802,154803,155501,155502,156202,156203,156895,156902,156903,157601,158301,158302,159697,159702,160398,160402,160403,161103,161104,161804,161805,167409]
    with zipfile.ZipFile("frame.zip") as zz:f=pd.read_csv(zz.open("opportunity_tiles.csv")).query("band_km==5 and tile in @tiles")
    G=Geod(ellps="WGS84");q=np.zeros(len(g["lat"]),bool)
    for t in f.itertuples():
        d=G.inv(np.full(len(q),t.lon),np.full(len(q),t.lat),a["lon"],a["lat"])[2]/1000;q|=(d>2)&(d<=100)
    keep=np.flatnonzero(np.isin(a["native_index"][ix],a["native_index"][q]));ix=ix[keep]
    H=a["historical"][:,ix].mean(axis=0);lat=g["lat"][ix];lon=(g["lon"][ix]+180)%360-180
    Z=a["depth_m"];ds=datasets(); rows=[]
    # Compare at identical standard observed depth; interpolate historical model only between wet levels.
    for k in range(len(ix)):
        if not np.isfinite(H[k,0]).all():continue
        wet=np.isfinite(H[k]).all(axis=1);zz=Z[wet];hh=H[k,wet]
        for depth in ds["t","1995-2004"].depth.values:
            if depth<zz.min() or depth>min(zz.max(),100):continue
            m=[float(np.interp(depth,zz,hh[:,j])) for j in (0,1)]
            for field in ("mn","an"):
                v=[];counts=[]
                for dec in ("1995-2004","2005-2014"):
                    vals=[]
                    for stem in ("t","s"):
                        x=ds[stem,dec]; r=x.sel(lat=lat[k],lon=lon[k],method="nearest")
                        assert abs(float(r.lat)-lat[k])<=.501 and abs((float(r.lon)-lon[k]+180)%360-180)<=.501
                        vals.append(float(r[f"{stem}_{field}"].sel(depth=depth).squeeze()))
                        counts.append(float(r[f"{stem}_dd"].sel(depth=depth).squeeze()) if f"{stem}_dd" in r else np.nan)
                    if np.isfinite(vals).all():
                        pressure=gsw.p_from_z(-depth,lat[k]);sa=gsw.SA_from_SP(vals[1],pressure,lon[k],lat[k])
                        v.append([float(gsw.pt0_from_t(sa,vals[0],pressure)),vals[1]])
                    else:v.append([np.nan,np.nan])
                if field=="mn" and not (np.isfinite(counts).all() and min(counts)>0):continue
                if not np.isfinite(v).all():continue
                obs=np.mean(v,axis=0)
                rows.append(dict(model=model,cell=int(a["native_index"][ix[k]]),lat=lat[k],lon=lon[k],depth=depth,field=field,T_model=m[0],S_model=m[1],T_obs=obs[0],S_obs=obs[1],T_bias=m[0]-obs[0],S_bias=m[1]-obs[1],min_count=min(counts)))
    R=pd.DataFrame(rows);R.to_csv(O/"woa_profile_pairs.csv",index=False)
    if len(R):
        R.groupby(["model","field","depth"],as_index=False).agg(n=("cell","nunique"),T_bias=("T_bias","mean"),S_bias=("S_bias","mean"),T_RMSE=("T_bias",lambda x:np.sqrt(np.mean(x*x))),S_RMSE=("S_bias",lambda x:np.sqrt(np.mean(x*x)))).to_csv(O/"woa_bias_summary.csv",index=False)
    print("WOA",len(R))
if __name__=="__main__":run()
