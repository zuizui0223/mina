"""Independent xarray/Zarr decoder check against manual native-chunk decoding."""
import argparse
import json
from pathlib import Path
import numpy as np
import xarray as xr
import zarr
from audit_environment import Fetch,NativeGlorys,STORE,sha

p=argparse.ArgumentParser();p.add_argument('--cache',required=True);p.add_argument('--out',required=True)
a=p.parse_args();f=Fetch(a.cache);n=NativeGlorys(f)
store={'.zmetadata':n.meta_bytes}
for key,value in n.meta.items():
    store[key]=json.dumps(value).encode()
for name in ('latitude','longitude','elevation','time'):
    m=n.meta[name+'/.zarray']
    for j in range(int(np.ceil(m['shape'][0]/m['chunks'][0]))):
        k=f'{name}/{j}';store[k]=f.get(STORE+'/'+k)
checked=[]
for name,ym in [('so',(2011,9)),('thetao',(2008,1)),('so',(2018,12))]:
    m=n.meta[name+'/.zarray']
    for j in range(int(np.ceil(len(n.lon)/m['chunks'][3]))):
        k=f'{name}/{n.time_index[ym]}.{n.depth}.0.{j}';store[k]=f.get(STORE+'/'+k)
    group=zarr.open_consolidated(store,mode='r')
    raw_zarr=group[name][n.time_index[ym],n.depth,:n.nlat,:]
    # Standard Zarr handles chunks; xarray's independent CF decoder handles
    # packing and missing values without relying on its evolving Zarr backend.
    variable=xr.Variable(('latitude','longitude'),raw_zarr,dict(group[name].attrs))
    variable.attrs['_FillValue']=group[name].fill_value
    ds=xr.decode_cf(xr.Dataset({name:variable}))
    lib=np.asarray(ds[name].values,dtype=float)
    raw=n.surface(name,ym)
    assert lib.shape==raw.shape
    assert np.array_equal(np.isfinite(lib),np.isfinite(raw))
    good=np.isfinite(lib)
    error=float(np.max(np.abs(lib[good]-raw[good])))
    assert error<1e-6,(name,ym,error)
    checked.append({'variable':name,'year':ym[0],'month':ym[1],'shape':list(raw.shape),
                    'valid_cells':int(good.sum()),'missingness_identical':True,'maximum_absolute_difference':error})
    ds.close()
result={'status':'PASS','decoder':'zarr.open_consolidated + xarray.decode_cf compared against published-metadata chunk decoder',
        'metadata_sha256':sha(n.meta_bytes),'checks':checked}
Path(a.out).write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
