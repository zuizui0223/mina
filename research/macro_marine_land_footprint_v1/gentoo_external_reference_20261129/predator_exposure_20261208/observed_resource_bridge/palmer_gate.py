"""Follow public Palmer ERDDAP metadata to observed CTD, pigment and net haul data; source-only."""
import urllib.request,urllib.parse,json,csv,io,hashlib,re,concurrent.futures
from pathlib import Path
O=Path("palmer_source");O.mkdir(exist_ok=True)
E="https://pallter-data.marine.rutgers.edu/erddap/"
def get(name,u,limit=60000000):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"marine-ecology-reproducibility"}),timeout=35) as r:
            b=r.read(limit+1);assert len(b)<=limit
            rec=dict(name=name,url=r.geturl(),bytes=len(b),type=r.headers.get("Content-Type"),sha256=hashlib.sha256(b).hexdigest())
        (O/name).write_bytes(b)
        print(json.dumps(rec),flush=True);return rec
    except Exception as ex:
        rec=dict(name=name,url=u,error=repr(ex));print(json.dumps(rec),flush=True);return rec
res=[get("catalog.csv",E+"search/index.csv?page=1&itemsPerPage=1000&searchFor=CTD")]
ids=["ZooplanktonDensityHistorical","ZooplanktonDensityCurrent","CruiseChlorophyll"]
if (O/"catalog.csv").exists():
    for r in csv.DictReader((O/"catalog.csv").open()):
        if "CTD" in r.get("Title","") and ("cruise" in r["Title"].lower() or "PAL LTER" in r["Title"]):
            ident=r.get("Dataset ID","")
            if ident:ids.append(ident)
ids=list(dict.fromkeys(ids))
def meta(ident):
    return get(ident+"_info.csv",E+"info/"+ident+"/index.csv")
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:res.extend(ex.map(meta,ids))
# Metadata-only inspection of variable names and units. Retrieve all variables only for modest station/net tables.
for i in ids:
    p=O/(i+"_info.csv")
    if not p.exists():continue
    rows=list(csv.DictReader(p.open()))
    names=[r.get("Variable Name") for r in rows if r.get("Row Type")=="variable"]
    print(json.dumps(dict(id=i,variables=names)),flush=True)
    if i in ids[:3]:
        res.append(get(i+".csv",E+"tabledap/"+i+".csv",limit=40000000))
    else:
        # Select just the documented depth/position/time/identifier and primary hydrographic variables.
        need=[v for v in names if v and re.search(r"^(time|latitude|longitude|depth|pressure|altitude|cruise|cruise_id|event|event_number|station|nominal_station|cast|cast_number|temperature|temperature_1|salinity|salinity_1|sea_water_temperature|sea_water_practical_salinity)$",v,re.I)]
        depths=[v for v in need if v.lower() in {"depth","pressure","altitude"}]
        if len(depths)!=1 or len(need)<5:continue
        dep=depths[0];flt=dep+"<=30" if dep!="altitude" else dep+">=-30"
        query=urllib.parse.quote(",".join(need)+"&"+flt,safe=",=&")
        res.append(get(i+"_upper30.csv",E+"tabledap/"+i+".csv?"+query,limit=60000000))
(O/"receipt.json").write_text(json.dumps(res,indent=2))
