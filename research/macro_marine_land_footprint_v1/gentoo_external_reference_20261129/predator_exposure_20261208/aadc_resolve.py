"""Resolve the public AADC download application's documented dataset ID.
No private access, no climate outcomes. Log schema/links for inspection.
"""
import urllib.request, urllib.parse, json, re, hashlib, concurrent.futures
from pathlib import Path
out=Path("aadc_resolve");out.mkdir(exist_ok=True)
ROOT="https://data.aad.gov.au"
def get(u):
    req=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0 research data audit","Accept":"*/*"})
    with urllib.request.urlopen(req,timeout=20) as r:
        b=r.read(100_000_001)
        assert len(b)<=100_000_000
        return b,r.geturl(),r.headers.get("Content-Type","")
def fetch(name,u):
    try:
        b,v,ct=get(u);(out/name).write_bytes(b)
        rec=dict(name=name,url=v,content_type=ct,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
        if "json" in ct or b[:1] in (b"{",b"["):
            x=json.loads(b)
            if name!="catalog.json":rec["data"]=x
            else:rec["catalog_hits"]=[a for a in x if "5959"==str(a.get("eds_id")) or "seabird breeding occupancy" in json.dumps(a).lower()]
        print(json.dumps(rec,ensure_ascii=False)[:16000],flush=True);return rec
    except Exception as e:
        rec=dict(name=name,url=u,error=repr(e));print(json.dumps(rec),flush=True);return rec
urls={"dataset_5959.json":ROOT+"/eds/api/dataset/5959","objects_5959.json":ROOT+"/eds/api/dataset/5959/objects?recursive=true&removeBasePath=true","download.js":ROOT+"/assets/Download-BzctVwkO.js","catalog.json":ROOT+"/eds/api/dataset?size=10000"}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(lambda x:fetch(*x),urls.items()))
ids=set()
for rec in results:
    for x in ([rec.get("data",{})] if isinstance(rec.get("data"),dict) else [])+rec.get("catalog_hits",[]):
        if isinstance(x,dict) and x.get("uuid"):ids.add(str(x["uuid"]))
for uid in sorted(ids):
    for tail,n in [("", "dataset"),("/objects?recursive=true&removeBasePath=true","objects")]:
        results.append(fetch(n+"_"+uid+".json",ROOT+"/eds/api/dataset/"+uid+tail))
(out/"receipt.json").write_text(json.dumps(results,indent=2,ensure_ascii=False))
