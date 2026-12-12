"""Acquire primary-production data and public source metadata only."""
from pathlib import Path
import urllib.request, urllib.parse, json,csv,io,hashlib,concurrent.futures
O=Path("primary_production_source");O.mkdir(exist_ok=True)
E="https://pallter-data.marine.rutgers.edu/erddap/"
def get(name,url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"marine ecology research data audit"}),timeout=30) as r:
            b=r.read(30000001);assert len(b)<=30000000
            rec=dict(name=name,url=r.geturl(),bytes=len(b),type=r.headers.get("Content-Type"),sha256=hashlib.sha256(b).hexdigest())
        (O/name).write_bytes(b);print(json.dumps(rec),flush=True);return rec
    except Exception as e:
        rec=dict(name=name,url=url,error=repr(e));print(json.dumps(rec),flush=True);return rec
r=get("catalog.csv",E+"search/index.csv?page=1&itemsPerPage=1000&searchFor=primary%20production")
ids=["CruisePrimaryProduction","StationPrimaryProduction"]
if "error" not in r:
    for x in csv.DictReader((O/"catalog.csv").open(encoding="latin1")):
        n=x.get("Dataset ID","");t=x.get("Title","").lower()
        if n and "primary production" in t and "inorganic carbon uptake" in t:ids.append(n)
ids=list(dict.fromkeys(ids))
res=[r]
for n in ids:
    a=get(n+"_info.csv",E+"info/"+n+"/index.csv");res.append(a)
    if "error" not in a:
        p=list(csv.DictReader((O/(n+"_info.csv")).open(encoding="latin1")))
        print(json.dumps({"id":n,"variables":[x.get("Variable Name") for x in p if x.get("Row Type")=="variable"],"identifiers":[x for x in p if x.get("Attribute Name") in ["doi","title","summary"]]},ensure_ascii=False)[:15000],flush=True)
        res.append(get(n+".csv",E+"tabledap/"+n+".csv"))
(O/"receipt.json").write_text(json.dumps(res,indent=2,ensure_ascii=False))
