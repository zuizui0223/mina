#!/usr/bin/env python3
"""Inspect author-published 2020 Palmer penguin CSVs, no response fitting."""
import json,sys,hashlib,io,re
from pathlib import Path,PurePosixPath
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit,unquote,urlunsplit
import requests
import pandas as pd
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
base="https://modata.ceoe.udel.edu/public/Antarctica_2020/SWARM_Penguin_CSVs/"
prefix="/public/Antarctica_2020/SWARM_Penguin_CSVs/"
def safe_url(url):
    u=urlsplit(url)
    return urlunsplit((u.scheme,u.netloc,u.path,"",""))
def log(k,v):print(k+" "+json.dumps(v,separators=(",",":"),ensure_ascii=False),flush=True)
def get(url,limit):
    with requests.get(url,timeout=(15,45),stream=True,headers={"User-Agent":"Academic Antarctic source audit/1.0"}) as r:
        r.raise_for_status();b=bytearray()
        for ch in r.iter_content(65536):
            b.extend(ch)
            if len(b)>limit:raise ValueError("byte cap exceeded")
        return bytes(b),{"url":safe_url(url),"final_url":safe_url(r.url),"http_status":r.status_code,
                         "content_type":r.headers.get("Content-Type"),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
class Links(HTMLParser):
    def __init__(self):super().__init__();self.urls=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a" and dict(attrs).get("href"):self.urls.append(dict(attrs)["href"])
receipts=[];listing=None
for u in (base,base.replace("https:","http:")):
    try:
        listing,rec=get(u,2_000_000);receipts.append(rec);break
    except Exception as ex:
        receipts.append({"url":u,"hold":str(ex)[:250]})
files=[];total=0;doc=[]
if listing is not None:
    p=Links();p.feed(listing.decode("utf-8",errors="replace"))
    urls=[]
    for x in p.urls:
        u=urljoin(receipts[-1]["final_url"],x);v=urlsplit(u)
        if v.hostname!="modata.ceoe.udel.edu" or not unquote(v.path).startswith(prefix):continue
        name=PurePosixPath(unquote(v.path)).name
        if not name or not re.search(r"\.(csv|txt|md|pdf|xlsx)$",name,re.I):continue
        urls.append((name,u))
    urls=sorted(set(urls))
    log("PENGUIN_ARCHIVE_LIST",{"entries":[n for n,_ in urls],"n":len(urls)})
    for name,u in urls:
        if not re.search(r"\.(csv|txt|md)$",name,re.I):
            files.append({"name":name,"status":"LISTED_NOT_ACQUIRED"});continue
        if len(files)>=40 or total>=300_000_000:
            files.append({"name":name,"status":"BOUNDED_INVENTORY_LIMIT"});continue
        try:
            b,r=get(u,min(100_000_000,300_000_000-total));total+=len(b)
            r["name"]=name
            if name.lower().endswith(".csv"):
                # All row values remain private to the runner. No biological estimate.
                df=pd.read_csv(io.BytesIO(b),dtype=str,low_memory=False)
                r.update(status="CSV_SCHEMA_READ",columns=list(df.columns),rows=len(df))
                # Do not infer schema, dates or dive event definitions from ambiguous values.
                r["role"]="simulation_or_reference_candidate" if re.search(r"sim|random|background",name,re.I) else "observed_role_to_verify"
                files.append(r)
            else:
                r["status"]="DOCUMENT_READ"
                # Summarize documented field names only; no data content reproduced.
                r["documentation_preview"]=b.decode("utf-8",errors="replace")[:2500]
                files.append(r)
        except Exception as ex:
            files.append({"name":name,"status":"HOLD","error":str(ex)[:250]})
result={"status":"PUBLIC_SOURCE_INVENTORY" if listing is not None else "SOURCE_ACCESS_HOLD",
        "source_article":"10.1038/s43247-025-02101-x","listing_receipts":receipts,"files":files,
        "downloaded_bytes":total,"paired_support_verified":False,"effect_estimates_computed":False}
(out/"inventory.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
log("PENGUIN_ARCHIVE_RESULT",result)
