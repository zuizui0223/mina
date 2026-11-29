"""Audit the combined Savelli ECCO-Darwin archive; retain original receipts and inspect baseline data shape."""
import sys,json,hashlib,zipfile,requests,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from scipy.io import whosmat,loadmat
import h5py
import numpy as np
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);raw=Path('eccoraw');raw.mkdir(exist_ok=True)
pins={'PP_Amazon_exp.mat':(483400162,'dd7d1829f134e88704ab6b23ac55a178'),'ECCO_V4r5.zip':(5144847,'5dca6a9d400bcfa5848ead1fa1259e34')}
r=requests.get('https://zenodo.org/api/records/20563987',timeout=45);r.raise_for_status();j=r.json();(out/'record.json').write_text(json.dumps(j,indent=2));files={f['key']:f for f in j['files']}
def fetch(k):
    n,md=pins[k];f=files[k];assert f['size']==n and f['checksum']=='md5:'+md
    url=f['links'].get('self') or f['links']['content'];p=raw/k
    with requests.get(url,stream=True,timeout=(30,150)) as r:
        r.raise_for_status()
        with p.open('wb') as w:
            for b in r.iter_content(1024*1024):
                if b:w.write(b)
    with p.open('rb') as f1: h=hashlib.file_digest(f1,'md5').hexdigest()
    assert h==md and p.stat().st_size==n
    with p.open('rb') as f1: s=hashlib.file_digest(f1,'sha256').hexdigest()
    receipt=dict(name=k,size=n,md5=h,sha256=s,url=url)
    (out/(k+'.receipt.json')).write_text(json.dumps(receipt,indent=2))
    print('VERIFIED',receipt,flush=True)
with ThreadPoolExecutor(max_workers=2) as ex:list(ex.map(fetch,pins))
p=raw/'PP_Amazon_exp.mat'
info={}
if h5py.is_hdf5(p):
    with h5py.File(p) as f:
        def visit(k,v):
            info[k]={'shape':list(v.shape),'dtype':str(v.dtype)} if isinstance(v,h5py.Dataset) else {'group':True}
        f.visititems(visit)
else:
    info={k:{'shape':s,'class':c} for k,s,c in whosmat(p)}
(out/'mat_inventory.json').write_text(json.dumps(info,indent=2))
print('MAT',json.dumps(info),flush=True)
with zipfile.ZipFile(raw/'ECCO_V4r5.zip') as z:
    assert z.testzip() is None
    inv={r.filename:r.file_size for r in z.infolist()}
    (out/'grid_inventory.json').write_text(json.dumps(inv,indent=2))
    print('GRID',json.dumps(inv),flush=True)
# Copy small original grid, not combined 483 MB file.
(out/'ECCO_V4r5.zip').write_bytes((raw/'ECCO_V4r5.zip').read_bytes())
# If a single named numeric baseline array is explicit, save it in lossless compressed form.
# Never infer experiment membership from array ordering or ambiguous keys.
candidates=[k for k,v in info.items() if re.search('psfresh',k,re.I) and 'shape' in v and len(v['shape'])>=2 and 372 in v['shape']]
if len(candidates)==1:
    k=candidates[0]
    if h5py.is_hdf5(p):
        with h5py.File(p) as f:a=np.asarray(f[k])
    else:a=np.asarray(loadmat(p,variable_names=[k])[k])
    if a.dtype.kind in 'fiu' and a.size<=100_000_000:
        # Keep original baseline array shape (and source name) for grid audit, no guessed axis order.
        np.savez_compressed(out/'baseline_pp.npz',pp=a)
        (out/'baseline_inventory.json').write_text(json.dumps(dict(variable=k,shape=list(a.shape),dtype=str(a.dtype),finite=int(np.isfinite(a).sum())),indent=2))
        print('BASELINE',k,a.shape,flush=True)
else:print('BASELINE_HOLD',candidates,flush=True)
