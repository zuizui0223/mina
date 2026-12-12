"""Exact public CTD upper ocean and observed monthly SIC retrieval."""
from pathlib import Path
import urllib.request,urllib.parse,zipfile,json,hashlib,concurrent.futures,io,csv
O=Path("palmer_hydro_ice");O.mkdir(exist_ok=True)
E="https://pallter-data.marine.rutgers.edu/erddap/"
V="study_name,time,latitude,longitude,depth,temperature,salinity,event,grid_line,grid_station"
query=urllib.parse.quote(V+"&depth>=0&depth<=30",safe=",=&")
def fetch(name,url,limit):
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"marine ecology source audit"}),timeout=45) as r:
            b=r.read(limit+1);assert len(b)<=limit
            rec=dict(name=name,url=r.geturl(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),type=r.headers.get("Content-Type"))
        (O/name).write_bytes(b)
        print(json.dumps(rec),flush=True);return rec
    except Exception as e:
        rec=dict(name=name,requested=url,error=repr(e));print(json.dumps(rec),flush=True);return rec
r=fetch("ctd_upper30.csv",E+"tabledap/CruiseCTDProfiles.csv?"+query,90000000)
months=set()
if (O/"ctd_upper30.csv").exists():
    rows=csv.DictReader((O/"ctd_upper30.csv").open(encoding="latin1"))
    next(rows,None)  # units row
    for a in rows:
        t=a.get("time","")
        if len(t)>=10 and t[:4].isdigit() and t[5:7] in {"12","01","02"} and 1993<=int(t[:4])<=2017:months.add(t[:4]+t[5:7])
base="https://thredds.met.no/thredds/fileServer/osisaf/met.no/reprocessed/ice/conc_450a1_files/monthly/{year}/ice_conc_sh_ease2-250_cdr-v3p1_{month}.nc"
def ice(k):return fetch("ice_"+k+".nc",base.format(year=k[:4],month=k),4000000)
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:res=list(ex.map(ice,sorted(months)))
(O/"receipt.json").write_text(json.dumps([r]+res,indent=2))
