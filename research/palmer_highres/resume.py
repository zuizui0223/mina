"""Resume verified native DJF subsets from previous Actions artifacts.
Only retry transport errors; scientific assertions remain fatal.
"""
from pathlib import Path
import sys,json,time,random
from concurrent.futures import ProcessPoolExecutor,as_completed
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import source as s

_original_open=s.open_ds
def retry_open(p):
    for attempt in range(5):
        try:return _original_open(p)
        except (OSError,RuntimeError) as exc:
            if attempt==4:raise
            print("Open retry",attempt+1,p.split("/")[-1],str(exc),flush=True)
            time.sleep(3*2**attempt+random.random())
s.open_ds=retry_open

def expected(task):
    case,var,p,a,b,c,d=task
    lo,hi=s.CASES[case][2:]
    k=np.arange(a*12+b-1,c*12+d)
    return k[(k//12>=lo)&(k//12<=hi)&np.isin(k%12,[0,1,11])]
def name(task):
    return Path("highres_parts")/f"{task[0]}_{task[1]}_{int(expected(task).min())}.npz"
def verify(task,k,x,geom):
    np.testing.assert_array_equal(np.sort(k),expected(task))
    assert x.shape==(len(k),len(geom[4]),*geom[2].shape),x.shape
    native=geom[6][None,None,:,:]>=np.arange(1,len(geom[4])+1)[None,:,None,None]
    finite=np.isfinite(x)
    lo,hi=(-5,40) if task[1]=="TEMP" else (0,45)
    bad=finite & ((x<=lo)|(x>=hi))
    wet=finite&native
    assert wet.any()
    print("QC",task[0],task[1],int(np.min(k)), "raw min/max",float(x[finite].min()),float(x[finite].max()),
          "wet min/max",float(x[wet].min()),float(x[wet].max()),"bad dry/wet",int((bad&~native).sum()),int((bad&native).sum()),
          "missing wet",int((~finite&native).sum()),flush=True)
    if (bad&native).any():
        target=Path("quarantine")/name(task).name
        target.parent.mkdir(exist_ok=True)
        np.savez_compressed(target,month=k,data=x,kmt=geom[6],lat=geom[2],lon=geom[3],depth=geom[4])
        raise AssertionError("Range violation within authoritative KMT wet cells; quarantined, not used")
    # POP KMT is the native wet geometry; values outside it cannot enter matching.
    return np.where(native,x,np.nan)
def worker(task,geom):
    for attempt in range(3):
        try:
            c,v,k,x=s.fetch(task,geom)
            x=verify(task,k,x,geom)
            # Persist immediately, including tasks finishing after another task fails.
            target=name(task)
            tmp=target.with_suffix(".tmp.npz")
            np.savez_compressed(tmp,month=k,data=x)
            tmp.replace(target)
            return str(target)
        except (OSError,RuntimeError) as exc:
            if attempt==2:raise
            print("File retry",attempt+1,task[2].split("/")[-1],str(exc),flush=True)
            time.sleep(10*2**attempt+random.random())

def main():
    catalog=Path("highres_catalog.json")
    allfiles=json.loads(catalog.read_text()) if catalog.exists() else {case:s.catalog(case) for case in s.CASES}
    assert set(allfiles)==set(s.CASES)
    assert all(len(v)==6 for v in allfiles.values())
    catalog.write_text(json.dumps(allfiles,indent=2))
    geom=s.grid(next(x[1] for x in allfiles["historical"] if x[0]=="TEMP"))
    ys,xs,lat,lon,dep,area,kmt=geom
    # The prior run recorded these exact source slices; no cached data if crop changes.
    assert (ys.start,ys.stop,xs.start,xs.stop)==(297,351,433,488)
    tasks=[(c,*v) for c,vals in allfiles.items() for v in vals]
    Path("highres_parts").mkdir(exist_ok=True)
    todo=[]
    for task in tasks:
        p=name(task)
        if p.exists():
            with np.load(p,allow_pickle=False) as z:verify(task,z["month"],z["data"],geom)
            print("Reusing verified",p,flush=True)
        else:todo.append(task)
    print("Resume:",len(tasks)-len(todo),"cached;",len(todo),"remaining",flush=True)
    errors=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        fs={pool.submit(worker,t,geom):t for t in todo}
        for f in as_completed(fs):
            try:print("Saved",f.result(),flush=True)
            except Exception as exc:
                errors.append((fs[f][2],repr(exc)))
                print("FAILED",errors[-1],flush=True)
    if errors:raise RuntimeError(errors)
    final=dict(lat=lat,lon=lon,depth=dep,area=area,kmt=kmt)
    for c,(_,_,lo,hi) in s.CASES.items():
        for v in ("TEMP","SALT"):
            ks=[];xs1=[]
            for t in tasks:
                if t[:2]!=(c,v):continue
                with np.load(name(t),allow_pickle=False) as z:
                    k,x=z["month"],z["data"];x=verify(t,k,x,geom);ks.append(k);xs1.append(x)
            k=np.concatenate(ks);x=np.concatenate(xs1);idx=np.argsort(k)
            np.testing.assert_array_equal(k[idx],np.array([y*12+m for y in range(lo,hi+1) for m in [0,1,11]]))
            final[c+"_"+v]=x[idx].reshape(20,3,*x.shape[1:])
    np.savez_compressed("highres_fields.npz",**final)
    print("All 18 native climatology inputs verified",flush=True)
if __name__=="__main__":main()
