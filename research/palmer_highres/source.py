"""Read native POP monthly columns from public GDEX OPeNDAP; no interpolation."""
from pathlib import Path
import re, json
import xml.etree.ElementTree as ET
import requests
import numpy as np
from netCDF4 import Dataset, num2date
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import time
BASE="https://tds.gdex.ucar.edu/thredds/"
CASES={
 "historical":("d651007","b.e13.BHISTC5.ne120_t12.cesm-ihesp-hires1.0.30-1920-2005.003",1986,2005),
 "rcp45":("d651043","b.e13.BRCP45C5.ne120_t12.cesm-ihesp-hires1.0.42.003",2081,2100),
 "rcp85":("d651009","b.e13.BRCP85C5.ne120_t12.cesm-ihesp-hires1.0.31-2006-2100.003",2081,2100)}
ANCHOR=(-64.79,-63.93)
def distance(lat,lon):
    a,b=np.radians(ANCHOR)
    lat,lon=np.radians(lat),np.radians(lon)
    return 6371.0088*2*np.arcsin(np.sqrt(np.clip(np.sin((lat-a)/2)**2+np.cos(lat)*np.cos(a)*np.sin((lon-b)/2)**2,0,1)))
def arr(v): return np.ma.asarray(v).astype(float).filled(np.nan)
def catalog(case):
    d,c,y0,y1=CASES[case]
    path=f"files/{d}/{c}/ocn/proc/tseries/month_1/"
    r=requests.get(BASE+"catalog/"+path+"catalog.xml",timeout=60);r.raise_for_status()
    out=[]
    for x in ET.fromstring(r.content).iter():
        p=x.get("urlPath","")
        m=re.search(r'\.pop\.h\.(TEMP|SALT)\.(\d{4})(\d{2})-(\d{4})(\d{2})\.nc$',p)
        if m and int(m[2])<=y1 and int(m[4])>=y0:out.append((m[1],p,int(m[2]),int(m[3]),int(m[4]),int(m[5])))
    assert len(out)>=4,(case,len(out))
    return sorted(set(out))
def open_ds(p):
    u=BASE+"dodsC/"+p
    print("Opening",u,flush=True)
    return Dataset(u)
def grid(p):
    with open_ds(p) as ds:
        print("Metadata",[(n,v.dimensions,v.shape,getattr(v,"units","")) for n,v in ds.variables.items() if n in ("TEMP","SALT","TLAT","TLONG","TAREA","z_t","KMT","time")],flush=True)
        v=ds["TLAT"]
        lat=arr(v[::20,::20]);lon=arr(ds["TLONG"][::20,::20])
        y,x=np.where(distance(lat,lon)<300)
        assert len(y)>0
        ys=slice(max(0,y.min()*20-25),min(v.shape[0],y.max()*20+26))
        xs=slice(max(0,x.min()*20-25),min(v.shape[1],x.max()*20+26))
        lat=arr(v[ys,xs]);lon=arr(ds["TLONG"][ys,xs])
        d=distance(lat,lon)
        assert np.nanmin(d)<15
        y,x=np.where(d<=130)
        assert len(y)>20 and y.min()>0 and y.max()<d.shape[0]-1 and x.min()>0 and x.max()<d.shape[1]-1
        ys=slice(ys.start+y.min(),ys.start+y.max()+1);xs=slice(xs.start+x.min(),xs.start+x.max()+1)
        lat=arr(v[ys,xs]);lon=arr(ds["TLONG"][ys,xs])
        dep=arr(ds["z_t"][:]); assert ds["z_t"].units.lower() in ("centimeters","cm","centimeter"),ds["z_t"].units
        dep=dep/100; nz=int((dep<=100).sum()); assert nz>=5
        area=arr(ds["TAREA"][ys,xs])
        kmt=np.nan_to_num(arr(ds["KMT"][ys,xs]),nan=0.0)
        assert np.isfinite(kmt).all() and (kmt>=-1).all() and (kmt<=len(dep)).all() and np.all(kmt==np.floor(kmt)), (kmt.min(),kmt.max())
        kmt=kmt.astype(np.int16)
        print("Native KMT metadata",getattr(ds["KMT"],"long_name",""),"nonpositive sentinel counts",[(int(i),int((kmt==i).sum())) for i in [-1,0]],flush=True)
        print("KMT native wet columns by layer",[(int(i+1),int((kmt>=i+1).sum())) for i in range(nz)],flush=True)
        print("Grid",ys,xs,"depth",dep[:nz],"cells within 10,20,100km",[(distance(lat,lon)<=r).sum() for r in (10,20,100)],flush=True)
        return ys,xs,lat,lon,dep[:nz],area,kmt
def fetch(task,geom):
    case,var,p,a,b,c,d=task
    ys,xs,lat,lon,dep,area,kmt=geom
    with open_ds(p) as ds:
        np.testing.assert_allclose(arr(ds["TLAT"][ys,xs]),lat)
        np.testing.assert_allclose(arr(ds["TLONG"][ys,xs]),lon)
        np.testing.assert_allclose(arr(ds["z_t"][:len(dep)])/100,dep)
        np.testing.assert_array_equal(np.nan_to_num(arr(ds["KMT"][ys,xs]),nan=0.0),kmt)
        v=ds[var]; assert v.dimensions[:2]==("time","z_t"),v.dimensions
        unit=getattr(v,"units","")
        if var=="TEMP":assert unit.lower() in ("degc","degrees c","degrees_celsius","degree_celsius","celsius","degree c","degrees celsius","deg c"),unit
        else: assert unit.lower() in ("g/kg","psu","ppt","1","gram/kilogram","grams/kilogram","g kg-1","g/kg (salt)","g kg^-1"),unit
        # filenames specify monthly periods; POP timestamps mark end of averaging interval.
        months=np.arange(a*12+b-1,c*12+d)
        assert len(months)==v.shape[0],(p,len(months),v.shape)
        time=ds["time"]; dates=num2date(time[:],time.units,calendar=getattr(time,"calendar","standard"))
        actual=np.array([q.year*12+q.month-1 for q in dates])
        assert np.all(actual==months) or np.all(actual==months+1),(p,str(dates[0]),str(dates[-1]))
        lo,hi=CASES[case][2:]
        idx=np.flatnonzero((months//12>=lo)&(months//12<=hi))
        # Read only DJF, at most five same-calendar-month records per DAP request.
        # Whole-decade slices previously failed on the remote server.
        chunks=[]
        for m in (0,1,11):
            ii=idx[months[idx]%12==m]
            for start in range(0,len(ii),5):
                jj=ii[start:start+5]
                if not len(jj):continue
                sl=slice(int(jj[0]),int(jj[-1])+1,12)
                try:
                    sub=arr(v[sl,:len(dep),ys,xs])
                except (RuntimeError,OSError) as err:
                    print("Retry as individual monthly requests",p.split("/")[-1],jj.tolist(),str(err),flush=True)
                    parts=[]
                    for k in jj:
                        last=None
                        for attempt in range(3):
                            try:
                                with open_ds(p) as retry:
                                    parts.append(arr(retry[var][int(k):int(k)+1,:len(dep),ys,xs]))
                                break
                            except (RuntimeError,OSError) as exc:
                                last=exc;time.sleep(2**attempt)
                        else:raise last
                    sub=np.concatenate(parts,axis=0)
                assert len(sub)==len(jj)
                chunks.append((months[jj],sub))
        key=np.concatenate([q[0] for q in chunks]);sel=np.concatenate([q[1] for q in chunks])
        print("Read DJF",case,var,p.split("/")[-1],sel.shape,unit,flush=True)
        return case,var,key,sel
def main():
    allfiles={case:catalog(case) for case in CASES}
    Path("highres_catalog.json").write_text(json.dumps(allfiles,indent=2))
    print("Source file counts",{k:len(v) for k,v in allfiles.items()},flush=True)
    geom=grid(next(x[1] for x in allfiles["historical"] if x[0]=="TEMP"))
    ys,xs,lat,lon,dep,area,kmt=geom
    tasks=[(c,*v) for c,vals in allfiles.items() for v in vals]
    data={}
    # Separate processes to avoid netCDF C library thread-safety issues.
    # Bound concurrency; persist verified public subsets to the artifact on failure.
    Path("highres_parts").mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=3) as pool:
        for c,v,k,x in pool.map(partial(fetch,geom=geom),tasks):
            data.setdefault((c,v),[]).append((k,x))
            np.savez_compressed(f"highres_parts/{c}_{v}_{int(k.min())}.npz",month=k,data=x)
    final=dict(lat=lat,lon=lon,depth=dep,area=area,kmt=kmt)
    for case,(_,_,lo,hi) in CASES.items():
        for var in ("TEMP","SALT"):
            rows=data[(case,var)]
            k=np.concatenate([x[0] for x in rows]); a=np.concatenate([x[1] for x in rows])
            idx=np.argsort(k); k=k[idx];a=a[idx]
            expect=np.array([y*12+m for y in range(lo,hi+1) for m in [0,1,11]])
            np.testing.assert_array_equal(k,expect)
            final[case+"_"+var]=a.reshape(20,3,*a.shape[1:])
    np.savez_compressed("highres_fields.npz",**final)
    print("All native climatology samples verified",flush=True)
if __name__=="__main__":main()
