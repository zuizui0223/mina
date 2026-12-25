"""Stage 2 metadata only; no climate-variable values read."""
import sys,json,zipfile,hashlib,collections,traceback
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"ecological_connection"))
import cmip6_offshore_accessibility as c
O=Path("vertical_gate");O.mkdir(exist_ok=True)
model=sys.argv[1]
p=Path("inventory.zip")
assert hashlib.sha256(p.read_bytes()).hexdigest()=="7cde44d958bf402e0abd06b23e6a7b817d717330e145a83020536fbd0084a3d1"
with zipfile.ZipFile(p) as z: inv=json.loads(z.read("inventory.json"))
rows=[r for r in inv["stores"] if r["source_id"]==model]
assert len(rows)==6 and all(r["status"]=="verified_metadata" for r in rows)
out=[];levels=[]
for r in rows:
    a=dict(variable=r["variable_id"],experiment=r["experiment_id"],store=r["zstore"],metadata_sha256=r["metadata_sha256"])
    try:
        with c.native.open_store(r) as ds:
            t=ds.time.values
            lo,hi=(1995,2014) if r["experiment_id"]=="historical" else (2081,2100)
            want=[(y,m) for y in range(lo,hi+1) for m in (1,2,12)]
            ids=[i for i,x in enumerate(t) if lo<=int(x.year)<=hi and int(x.month) in (1,2,12)]
            actual=[(int(t[i].year),int(t[i].month)) for i in ids]
            cc=collections.Counter(actual)
            a.update(calendar=str(getattr(t[0],"calendar",ds.time.encoding.get("calendar","unknown"))),first=str(t[0]),last=str(t[-1]),wanted=len(want),actual=len(actual),missing=[x for x in want if not cc[x]],duplicates=[(x,n) for x,n in cc.items() if n>1],ordered_exact=actual==want,
              selected_boundary=[str(t[i]) for i in ids[:3]+ids[-3:]],actual_yearmonths=actual)
            d=ds[r["dimensions"][1]];zz=np.asarray(d.values,float);u=d.attrs.get("units","")
            if u in ("cm","centimeter","centimeters"):zz/=100
            depth_ok=d.ndim==1 and d.attrs.get("positive")=="down" and u in ("cm","centimeter","centimeters","m","meter","meters") and np.isfinite(zz).all() and np.all(np.diff(zz)>0) and zz.min()>=0
            a.update(depth_ok=bool(depth_ok),depth_units=u,depths_m=zz.tolist(),depth_positive=d.attrs.get("positive"))
            if depth_ok:levels.append(zz)
            ch=np.array(r["chunks"]);shape=np.array(r["shape"]);layout=bool(np.all(ch[1:]==shape[1:]));size=int(np.prod(ch))*np.dtype(r["dtype"]).itemsize
            cost=int(len(np.unique(np.array(ids,int)//ch[0]))*size)
            a.update(layout_ok=layout,chunk_bytes=size,decoded_bytes=cost)
    except Exception as e:
        a.update(error=repr(e),traceback=traceback.format_exc())
    out.append(a)
common=[float(z) for z in levels[0] if z<=100 and all(np.min(abs(x-z))<=1e-4 for x in levels)] if len(levels)==6 else []
total=sum(a.get("decoded_bytes",0) for a in out)
depth_gate=len(common)>=3 and common[0]<=10 and sum(z<=50 for z in common)>=2 and any(z>50 for z in common)
gate=all(a.get("ordered_exact") and a.get("depth_ok") and a.get("layout_ok") and a.get("chunk_bytes",1e99)<=1e9 for a in out) and total<=36e9 and depth_gate
report=dict(model=model,status="METADATA_PASS" if gate else "METADATA_HOLD",decoded_bytes=total,common_depths_m=common,depth_gate=depth_gate,stores=out,no_climate_values_read=True)
(O/"report.json").write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
