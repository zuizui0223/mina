"""Metadata-only vertical CMIP6 audit against original pinned members."""
import csv,io,json,hashlib,urllib.request,zipfile,sys,concurrent.futures
from pathlib import Path
O=Path("inventory");O.mkdir(exist_ok=True)
def get(u,n):
    with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"marine-climate-source-audit"}),timeout=30) as r:
        b=r.read(n+1);assert len(b)<=n;return b
def sha(b):return hashlib.sha256(b).hexdigest()
p=Path(sys.argv[1]);assert sha(p.read_bytes())=="eae51a0c9d9307654e95ba0feee5756095143970100715c6f15293a26f6bfc47"
with zipfile.ZipFile(p) as z:
    k=[n for n in z.namelist() if Path(n).name=="metadata_receipt.json"];assert len(k)==1
    old=json.loads(z.read(k[0]))
models=sorted({r["source_id"] for r in old["stores"] if r["status"]=="verified_metadata"});assert len(models)>=27
# Only the original 27 explicitly fixed by prior full paired workflow.
pins=[line.split()[0] for line in Path(sys.argv[2]).read_text().splitlines() if len(line.split())==3 and line.split()[1].isdigit() and len(line.split()[2])==64]
assert len(pins)==27 and len(set(pins))==27
raw=get("https://storage.googleapis.com/cmip6/pangeo-cmip6.csv",150000000)
rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
out=[];missing=[]
for model in sorted(pins):
    orig=[r for r in old["stores"] if r["source_id"]==model];assert len(orig)==9
    members={r["member_id"] for r in orig};insts={r["institution_id"] for r in orig};assert len(members)==len(insts)==1
    for e in ("historical","ssp245","ssp585"):
        for v in ("thetao","so"):
            c=[r for r in rows if r["source_id"]==model and r["institution_id"] in insts and r["member_id"] in members and r["grid_label"]=="gn" and r["table_id"]=="Omon" and r["experiment_id"]==e and r["variable_id"]==v]
            if c:out.append(max(c,key=lambda r:(r["version"],r["zstore"])))
            else:missing.append(dict(model=model,experiment=e,variable=v,member=next(iter(members))))
def inspect(r):
    a={k:r[k] for k in ("source_id","institution_id","member_id","experiment_id","variable_id","grid_label","version","table_id","zstore")}
    try:
        url=r["zstore"].replace("gs://","https://storage.googleapis.com/").rstrip("/");assert url.startswith("https://storage.googleapis.com/cmip6/")
        b=get(url+"/.zmetadata",10000000);m=json.loads(b)["metadata"];v=r["variable_id"];at=m[v+"/.zattrs"];ar=m[v+"/.zarray"];da=m.get(".zattrs",{})
        dims=at["_ARRAY_DIMENSIONS"];assert len(dims)==4 and dims[0]=="time"
        assert at["units"] in (("K","kelvin","degC","degrees_C","degree_Celsius","degrees_Celsius") if v=="thetao" else ("0.001","psu","1e-3","1.e-3","g kg-1","g/kg","1e-03"))
        for k,x in (("source_id",r["source_id"]),("experiment_id",r["experiment_id"]),("variant_label",r["member_id"])):
            if k in da:assert da[k]==x
        if r["experiment_id"]!="historical" and da.get("parent_variant_label"):assert da["parent_variant_label"]==r["member_id"]
        a.update(status="verified_metadata",metadata_sha256=sha(b),units=at["units"],dimensions=dims,shape=ar["shape"],chunks=ar["chunks"],dtype=ar["dtype"],depth_attrs=m.get(dims[1]+"/.zattrs",{}))
    except Exception as e:a.update(status="failed",error=repr(e))
    return a
with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:meta=list(ex.map(inspect,out))
roster=[]
for m in sorted(pins):
    k=[r for r in meta if r["source_id"]==m];roster.append(dict(model=m,catalog=len(k),verified=sum(x["status"]=="verified_metadata" for x in k),member=next(r["member_id"] for r in old["stores"] if r["source_id"]==m),errors=[r for r in missing if r["model"]==m]+[r for r in k if r["status"]!="verified_metadata"]))
receipt=dict(catalog_sha256=sha(raw),roster=roster,stores=meta,original_surface_stores=[r for r in old["stores"] if r["source_id"] in pins])
(O/"inventory.json").write_text(json.dumps(receipt,indent=2));print(json.dumps(roster),flush=True)
