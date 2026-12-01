"""Original-provider retrieval and outcome-blind source support. No reproductive responses read out."""
import argparse,csv,hashlib,io,json,re,tarfile,zipfile
from pathlib import Path
from urllib.parse import urljoin, urlparse, quote
import requests
from bs4 import BeautifulSoup
from openpyxl import load_workbook
import pandas as pd

WINDOW=set(range(2004,2011))|set(range(2013,2019))
SOURCES={
 "noaa":["https://www.ncei.noaa.gov/archive/accession/download/171619","https://www.ncei.noaa.gov/archive/accession/oas/171619","https://www.ncei.noaa.gov/data/oceans/archive/arc0118/0171619/","https://doi.org/10.7289/V5Z036F7"],
 "signy_adelie":["https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=daf2c4fd-c1e3-4e65-851f-d11f02c5b69d&output=zip.tree"],
 "signy_chinstrap":["https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=d0633a9b-8c56-4ae5-88bf-6ec6ba9017b9&output=zip.tree"],
 "dryad":["https://datadryad.org/downloads/file_stream/342675","https://datadryad.org/api/v2/datasets/doi%3A10.5068%2FD1MX0Z","https://datadryad.org/dataset/doi:10.5068/D1MX0Z"]
}
MAX=80_000_000
def norm(x):return re.sub(r"[^a-z0-9]+","_",str(x or "").lower()).strip("_")
def year(x):
    if x is None:return None
    if hasattr(x,"year"):return int(x.year)-(int(x.month)<7)
    s=str(x).strip()
    m=re.match(r"^(19\d{2}|20\d{2})(?:\s*[-/]\s*\d{2,4})?(?:\.0)?$",s)
    if m:return int(m.group(1))
    return None
def date_year(x):
    if x is None or str(x).strip()=="":return None
    try:
        z=pd.to_datetime(x,dayfirst=True,errors="raise")
        return int(z.year)-(int(z.month)<7)
    except (ValueError,TypeError,OverflowError,AttributeError):return None
def present(x):return x is not None and str(x).strip().lower() not in ("","na","nan","n/a","none","null")
def archive(b):
    if zipfile.is_zipfile(io.BytesIO(b)):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            assert z.testzip() is None
            return [(n,z.read(n)) for n in z.namelist() if not n.endswith("/") and z.getinfo(n).file_size<MAX]
    try:
        with tarfile.open(fileobj=io.BytesIO(b),mode="r:*") as t:
            return [(m.name,t.extractfile(m).read()) for m in t.getmembers() if m.isfile() and m.size<MAX]
    except tarfile.TarError:return None
def get(url):
    with requests.get(url,headers={"User-Agent":"research-source-audit/1.0 (academic reproducibility)"},timeout=(12,35),stream=True) as r:
        rec={"url":url,"final_url":r.url.split("?")[0] if "X-Amz-Signature" in r.url else r.url,"http":r.status_code,"content_type":r.headers.get("Content-Type")}
        if r.status_code!=200:return None,rec
        chunks=[];n=0
        for c in r.iter_content(65536):
            n+=len(c)
            if n>MAX:raise ValueError("byte cap")
            chunks.append(c)
        b=b"".join(chunks);rec.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
        return b,rec
def discover(b,url,source):
    s=b.decode("utf-8",errors="replace")
    soup=BeautifulSoup(s,"html.parser")
    links=[urljoin(url,a.get("href")) for a in soup.find_all("a",href=True)]
    links+=re.findall(r"https?://[^\s<>\"]+",s)
    if source=="dryad":
        # HAL JSON links are often relative. Follow only public API metadata links.
        try:
            obj=json.loads(s)
            def walk(x):
                if isinstance(x,dict):
                    if isinstance(x.get("href"),str):links.append(urljoin(url,x["href"]))
                    for v in x.values():walk(v)
                elif isinstance(x,list):
                    for v in x:walk(v)
            walk(obj)
        except (ValueError,TypeError):pass
    # Limit to provider download/metadata links, no arbitrary external traversal.
    out=[]
    for l in links:
        l=l.replace("&amp;","&").rstrip("',);")
        h=urlparse(l).hostname or ""
        if source=="noaa" and h.endswith("noaa.gov") and (re.search(r"0171619|171619",l) and re.search(r"archive|data/|download|\.tar|\.zip|\.xlsx",l,re.I)):
            if not any(x in l for x in ["?C=","?sort=","?order="]):out.append(l)
        elif source=="dryad" and h.endswith("datadryad.org") and re.search(r"/api/v2/(?:versions|files)/|downloads/file_stream/342675",l):
            out.append(l)
    return list(dict.fromkeys(out))
def acquire(source):
    todo=list(SOURCES[source]);seen=set();receipts=[];files=[]
    while todo and len(seen)<10:
        u=todo.pop(0)
        if u in seen:continue
        seen.add(u)
        try:
            b,rec=get(u);receipts.append(rec)
            if b is None:continue
            members=archive(b)
            if members is not None:
                # XLSX is itself ZIP; distinguish from an outer archive.
                if any(n=="[Content_Types].xml" for n,_ in members):
                    if source=="noaa":files.append((Path(urlparse(u).path).name,b))
                else:
                    files.extend(members)
                if source!="noaa" and any(n.lower().endswith((".xlsx",".csv",".rds",".rdata")) for n,_ in files):break
                if source=="noaa" and any("repro" in n.lower() and n.lower().endswith(".xlsx") for n,_ in files) and any("validation" in n.lower() and n.lower().endswith(".xlsx") for n,_ in files):break
            else:
                for l in discover(b,rec["final_url"],source):
                    if l not in seen and l not in todo:todo.insert(0,l)
        except Exception as exc:receipts.append({"url":u,"error":str(exc)[:400]})
    return receipts,files
def inspect_table(name,rows):
    # Only first row header names and metadata fields are reported; no response values.
    rows=iter(rows)
    try:header=next(rows)
    except StopIteration:return {"table":name,"status":"empty"},[]
    cols=[norm(c) for c in header]
    role={}
    aliases={"season":["year","season","breeding_season","season_year","split_year","yr"],
      "rookery":["rookery","site","location","site_name","siteid","site_id","colony_name","colony"],
      "colony":["colony","colony_id","subcolony","colony_code"],
      "species":["spp","species","species_code","sp"],
      "camera":["camera","camera_id","camera_name","cam"],
      "nest":["nest","nest_id","nestid","nest_number"],
      "date":["date","obs_date","observation_date","date_time"],
      "pair_date":["date_pair_count","date_of_nest_count"],
      "fledge_date":["date_fledgling_count","date_of_fledgling_count"],
      "latitude":["lat","latitude","site_lat"],
      "longitude":["lon","long","longitude","site_lon"],
      "method":["method","observation_method","survey_method"]}
    for k,names in aliases.items():
        for a in names:
            if a in cols:role[k]=cols.index(a);break
    fields=[c for c in cols if re.search(r"chick|crech|fledg|eggs|pairs|success|hatch|maxc|maxe",c) and "date" not in c]
    fi={c:cols.index(c) for c in fields}
    support={};n=0;unresolved=0
    def v(r,k):
        i=role.get(k)
        return r[i] if i is not None and i<len(r) else None
    for r in rows:
        if not any(present(x) for x in r):continue
        n+=1
        season=year(v(r,"season"))
        if season is None:
            candidates={date_year(v(r,k)) for k in ["date","pair_date","fledge_date"] if present(v(r,k))}
            candidates.discard(None)
            season=next(iter(candidates)) if len(candidates)==1 else None
        rook=v(r,"rookery")
        if not present(rook) or season is None:
            unresolved+=1;continue
        sp=v(r,"species")
        key=(str(rook).strip(),str(sp).strip() if present(sp) else "",season,str(v(r,"method") or "").strip())
        g=support.setdefault(key,{"rows":0,"nests":set(),"cameras":set(),"colonies":set(),"field_present":{c:0 for c in fields},"date_min":None,"date_max":None,"coordinates":set()})
        g["rows"]+=1
        co=str(v(r,"colony") or "").strip();cam=str(v(r,"camera") or "").strip();nest=str(v(r,"nest") or "").strip()
        if nest:g["nests"].add((co,cam,nest))
        if cam:g["cameras"].add(cam)
        if co:g["colonies"].add(co)
        for c,i in fi.items():g["field_present"][c]+=int(i<len(r) and present(r[i]))
        dt=v(r,"date")
        if present(dt):
            dt=str(dt)
            g["date_min"]=min(g["date_min"] or dt,dt);g["date_max"]=max(g["date_max"] or dt,dt)
        try:
            la,lo=float(v(r,"latitude")),float(v(r,"longitude"))
            if -90<=la<=90 and -180<=lo<=180:g["coordinates"].add((la,lo))
        except (TypeError,ValueError):pass
    detail=[]
    for (rook,sp,y,m),g in sorted(support.items()):
        detail.append({"table":name,"rookery":rook,"species":sp,"season_start":y,"method":m,"physical_year_candidate":y in WINDOW,"rows":g["rows"],"unique_nest_keys":len(g["nests"]),"cameras":sorted(g["cameras"]),"colonies":sorted(g["colonies"]),"field_present":g["field_present"],"date_min":g["date_min"],"date_max":g["date_max"],"coordinates":sorted(g["coordinates"])})
    summary={"table":name,"columns":cols,"roles":{k:cols[i] for k,i in role.items()},"outcome_fields_missingness_only":fields,"rows":n,"unresolved_key_rows":unresolved,"rookery_species_seasons":len(detail),"candidate_keys":sum(d["physical_year_candidate"] for d in detail),"candidate_rookeries":sorted({d["rookery"] for d in detail if d["physical_year_candidate"]}),"season_start_years":sorted({d["season_start"] for d in detail})}
    return summary,detail
def inspect(files):
    # Dryad version ZIP contains a second archive, data_files.zip. Unpack in
    # memory, with bounded depth and aggregate size, without redistributing data.
    expanded=[]
    def add(name,b,depth):
        expanded.append((name,b))
        if depth<2 and name.lower().endswith((".zip",".tar.gz",".tgz")):
            for n,raw in archive(b) or []:
                add(name+"::"+n,raw,depth+1)
    for name,b in files:add(name,b,0)
    assert sum(len(b) for _,b in expanded)<MAX*3
    summaries=[];details=[];inventory=[]
    for name,b in expanded:
        inventory.append({"member":name,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()})
        try:
            if name.lower().endswith(".xlsx"):
                wb=load_workbook(io.BytesIO(b),read_only=True,data_only=True)
                for ws in wb.worksheets:
                    s,d=inspect_table(name+"::"+ws.title,ws.iter_rows(values_only=True));summaries.append(s);details.extend(d)
                wb.close()
            elif name.lower().endswith(".csv"):
                txt=b.decode("utf-8-sig",errors="replace")
                s,d=inspect_table(name,csv.reader(io.StringIO(txt)));summaries.append(s);details.extend(d)
        except Exception as e:summaries.append({"table":name,"status":"unresolved","error_type":type(e).__name__})
    return inventory,summaries,details
def main():
    p=argparse.ArgumentParser();p.add_argument("source",choices=SOURCES);p.add_argument("out",type=Path);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    rec,files=acquire(a.source)
    inventory,summaries,details=inspect(files)
    result={"source":a.source,"status":"SOURCE_SCHEMA_INSPECTED" if summaries else "SOURCE_OR_SCHEMA_BLOCKED","effects_computed":False,"receipts":rec,"members":inventory,"tables":summaries,"support":details}
    (a.out/"audit.json").write_text(json.dumps(result,indent=2,ensure_ascii=False))
    print("SOURCE",a.source,"STATUS",result["status"])
    for x in rec:print("RECEIPT",json.dumps(x))
    for x in summaries:print("TABLE",json.dumps(x))
    print("MEMBERS",json.dumps([x["member"] for x in inventory]))
    print("SUPPORT_CANDIDATES",json.dumps([{"table":s["table"],"site":s["rookery"],"species":s["species"],"year":s["season_start"],"nest_keys":s["unique_nest_keys"],"rows":s["rows"]} for s in details if s["physical_year_candidate"]][:120]))
if __name__=="__main__":main()
