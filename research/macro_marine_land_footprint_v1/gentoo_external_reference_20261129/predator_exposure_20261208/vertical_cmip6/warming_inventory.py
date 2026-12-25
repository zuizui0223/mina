"""Exact-member inventory for SSP126 ocean and Amon tas; original stores unchanged."""
import csv,io,json,hashlib,urllib.request,zipfile,sys,concurrent.futures
from pathlib import Path
def get(u,n):
    with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"marine-climate-source-audit"}),timeout=30) as r:
        b=r.read(n+1);assert len(b)<=n;return b
def sha(b):return hashlib.sha256(b).hexdigest()

p=Path("inventory.zip");assert sha(p.read_bytes())=="7cde44d958bf402e0abd06b23e6a7b817d717330e145a83020536fbd0084a3d1"
with zipfile.ZipFile(p) as z:old=json.loads(z.read("inventory.json"))
models=["BCC-CSM2-MR","CESM2","CIESM","EC-Earth3","EC-Earth3-Veg-LR","FGOALS-g3","MPI-ESM1-2-LR","MRI-ESM2-0","CanESM5","CanESM5-CanOE","CESM2-WACCM","CMCC-CM2-SR5","HadGEM3-GC31-LL"]
raw=get("https://storage.googleapis.com/cmip6/pangeo-cmip6.csv",150000000)
rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
out=[];missing=[]
for model in models:
    original=[r for r in old["stores"] if r["source_id"]==model]
    members={r["member_id"] for r in original};insts={r["institution_id"] for r in original}
    assert len(members)==len(insts)==1 and len(original)==6
    for e,v in [(e,"tas") for e in ("historical","ssp126","ssp245","ssp585")]+[("ssp126",v) for v in ("thetao","so")]:
        cand=[r for r in rows if r["source_id"]==model and r["institution_id"] in insts and r["member_id"] in members and r["experiment_id"]==e and r["variable_id"]==v and r["table_id"]==("Amon" if v=="tas" else "Omon") and r["grid_label"]=="gn"]
        if not cand and v=="tas":
            cand=[r for r in rows if r["source_id"]==model and r["institution_id"] in insts and r["member_id"] in members and r["experiment_id"]==e and r["variable_id"]==v and r["table_id"]=="Amon" and r["grid_label"]=="gr"]
        if cand:out.append(max(cand,key=lambda r:(r["version"],r["zstore"])))
        else:missing.append(dict(model=model,experiment=e,variable=v,member=next(iter(members))))
def inspect(r):
    a={k:r[k] for k in ("source_id","institution_id","member_id","experiment_id","variable_id","grid_label","version","table_id","zstore")}
    try:
        url=r["zstore"].replace("gs://","https://storage.googleapis.com/").rstrip("/");assert url.startswith("https://storage.googleapis.com/cmip6/")
        b=get(url+"/.zmetadata",10000000);m=json.loads(b)["metadata"];v=r["variable_id"];at=m[v+"/.zattrs"];ar=m[v+"/.zarray"];da=m.get(".zattrs",{})
        dims=at["_ARRAY_DIMENSIONS"];assert len(dims)==(3 if v=="tas" else 4) and dims[0]=="time"
        assert at["units"] in (("K","kelvin","degC","degrees_C","degree_Celsius","degrees_Celsius") if v in ("thetao","tas") else ("0.001","psu","1e-3","1.e-3","g kg-1","g/kg","1e-03"))
        for k,x in (("source_id",r["source_id"]),("experiment_id",r["experiment_id"]),("variant_label",r["member_id"])):
            if k in da:assert da[k]==x
        if r["experiment_id"]!="historical" and da.get("parent_variant_label"):assert da["parent_variant_label"]==r["member_id"]
        a.update(status="verified_metadata",metadata_sha256=sha(b),units=at["units"],dimensions=dims,shape=ar["shape"],chunks=ar["chunks"],dtype=ar["dtype"],depth_attrs=m.get(dims[1]+"/.zattrs",{}))
    except Exception as e:a.update(status="failed",error=repr(e))
    return a

with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:meta=list(ex.map(inspect,out))
Path("catalog_rows.json").write_text(json.dumps(meta,indent=2))
Path("catalog_receipt.json").write_text(json.dumps(dict(catalog_sha256=sha(raw),models=models,missing=missing,verified=sum(r["status"]=="verified_metadata" for r in meta),failed=[r for r in meta if r["status"]!="verified_metadata"]),indent=2))
print(Path("catalog_receipt.json").read_text())
