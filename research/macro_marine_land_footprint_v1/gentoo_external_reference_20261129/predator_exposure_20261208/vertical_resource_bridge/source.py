"""Retrieve official wider CTD profile and AUV catalog; do not fit outcomes."""
import urllib.request,urllib.parse,hashlib,json,concurrent.futures
from pathlib import Path
O=Path("vertical_source");O.mkdir(exist_ok=True)
E="https://pallter-data.marine.rutgers.edu/erddap/"
V="study_name,time,latitude,longitude,depth,temperature,salinity,event,grid_line,grid_station"
query=urllib.parse.quote(V+"&depth>=0&depth<=125",safe=",=&")
def get(name,u,limit):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"marine ecology research data audit"}),timeout=45) as r:
            b=r.read(limit+1);assert len(b)<=limit
            rec=dict(name=name,url=r.geturl(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),type=r.headers.get("Content-Type"))
        (O/name).write_bytes(b);print(json.dumps(rec),flush=True);return rec
    except Exception as e:
        rec=dict(name=name,url=u,error=repr(e));print(json.dumps(rec),flush=True);return rec
urls=[("ctd_upper125.csv",E+"tabledap/CruiseCTDProfiles.csv?"+query,100000000),("auv_catalog.html","https://www.usap-dc.org/view/dataset/602056",2000000),("auv_datacite.json","https://api.datacite.org/dois/10.15784/602056",2000000)]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:res=list(ex.map(lambda x:get(*x),urls))
(O/"receipt.json").write_text(json.dumps(res,indent=2))
