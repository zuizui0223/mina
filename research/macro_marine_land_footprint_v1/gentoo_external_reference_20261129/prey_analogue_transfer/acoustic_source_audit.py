#!/usr/bin/env python3
"""Bounded public catalogue/source inventory; no density values used for fitting."""
import hashlib, io, json, re, sys, zipfile
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor
import requests
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
jobs=[
("broke_ckan_1","https://data.gov.au/data/api/3/action/package_show?id=51b5462e-0a1d-4731-9092-9969d3618173"),
("broke_ckan_2","https://data.gov.au/api/3/action/package_show?id=51b5462e-0a1d-4731-9092-9969d3618173"),
("broke_gov","https://data.gov.au/dataset/51b5462e-0a1d-4731-9092-9969d3618173/details"),
("broke_datacite","https://api.datacite.org/dois?query=titles.title%3A%22Hydroacoustic%20data%20collected%20onboard%20the%20Aurora%20Australis%22&page%5Bsize%5D=20"),
("broke_aadc_search","https://data.aad.gov.au/aadc/search/index.cfm?search_text=BROKE-West"),
("kactas_record","https://data.aad.gov.au/metadata/records/AAS_4636_KACTAS_KAOS_KRILL"),
("kactas_doi","https://api.datacite.org/dois/10.26179/39x3-9267"),
("noaa","https://www.fisheries.noaa.gov/inport/item/11425"),
("wcb","https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=e85a9312-8531-4261-a2f6-1c58f40cfc71")]
allowed_hosts={"data.gov.au","www.data.gov.au","data.aad.gov.au","api.datacite.org","researchdata.edu.au","catalogue.aodn.org.au","www.fisheries.noaa.gov","ramadda.data.bas.ac.uk","data.bas.ac.uk","transfer.data.aad.gov.au"}
def fetch(name,url,limit=5_000_000):
    rec={"name":name,"url":url}
    try:
        with requests.get(url,timeout=(15,35),stream=True,headers={"User-Agent":"Academic Antarctic data source audit/1.0"}) as r:
            rec.update(http_status=r.status_code,final_url=r.url,content_type=r.headers.get("Content-Type"))
            if r.status_code!=200: raise ValueError("HTTP "+str(r.status_code))
            b=bytearray()
            for chunk in r.iter_content(65536):
                b.extend(chunk)
                if len(b)>limit: raise ValueError("Public file exceeds fixed byte limit")
        p=out/(name+".body");p.write_bytes(b)
        rec.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
        if zipfile.is_zipfile(io.BytesIO(b)):
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                rec["zip_crc_ok"]=z.testzip() is None
                rec["zip_members"]=[{"name":x.filename,"bytes":x.file_size} for x in z.infolist() if not x.is_dir()]
    except Exception as ex: rec["hold"]=str(ex)[:500]
    print("ACOUSTIC_RECEIPT "+json.dumps(rec,separators=(",",":")),flush=True)
    return rec
class Anchor(HTMLParser):
    def __init__(self):super().__init__();self.current=None;self.result=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="a" and a.get("href"):self.current=[a["href"],""]
    def handle_data(self,data):
        if self.current:self.current[1]+=data
    def handle_endtag(self,tag):
        if tag=="a" and self.current:self.result.append(self.current);self.current=None
def catalog_links(rec):
    p=out/(rec["name"]+".body")
    if not p.exists() or "zip_members" in rec:return []
    s=p.read_text(errors="replace")
    ans=[]
    try:
        j=json.loads(s)
        if isinstance(j,dict) and j.get("success") and isinstance(j.get("result"),dict):
            r=j["result"]
            for a in r.get("resources",[]):
                ans.append((a.get("url",""),str(a.get("name",""))+" "+str(a.get("description",""))))
        if isinstance(j,dict) and "data" in j:
            a=j["data"] if isinstance(j["data"],list) else [j["data"]]
            for d in a:
                at=d.get("attributes",{})
                title=" ".join(x.get("title","") for x in at.get("titles",[]))
                if rec["name"]=="broke_datacite" and "BROKE" not in title.upper():continue
                ans.append((at.get("url",""),title+" "+str(at.get("doi",""))))
    except (ValueError,AttributeError,TypeError):pass
    h=Anchor();h.feed(s);ans.extend(h.result)
    links=[]
    for u,t in ans:
        u=urljoin(rec.get("final_url",rec["url"]),u.strip());host=urlparse(u).hostname
        if host in allowed_hosts and re.search(r"broke|kactas|kaos|acoustic|density|download|/eds/|data_fields|\.zip|\.csv",u+" "+t,re.I):
            links.append({"url":u,"text":" ".join(t.split())[:220]})
    # Stable exact deduplication, no guessed file URL.
    return list({d["url"]:d for d in links}.values())
def interesting(rec,link):
    u,t=link["url"],link["text"]
    # Only follow explicitly relevant catalogue records. Avoid raw multi-GB,
    # login, request/email forms and other datasets from broad search.
    if rec["name"]=="broke_aadc_search":
        return ("metadata" in u.lower() and ("broke" in (u+t).lower() or "hydroacoustic" in t.lower()))
    return ("metadata" in u.lower() or "dataset/" in u.lower() or re.search(r"/eds/\d+/download|\.zip(?:\?|$)|\.csv(?:\?|$)",u,re.I)) and not re.search(r"raw|login|request|contact|search",u+" "+t,re.I)
with ThreadPoolExecutor(max_workers=6) as ex:
    receipts=list(ex.map(lambda j:fetch(*j),jobs))
links={r["name"]:catalog_links(r) for r in receipts}
(out/"initial_links.json").write_text(json.dumps(links,indent=2))
seen={u for _,u in jobs};extra=[]
for r in receipts:
    if r["name"] in ("noaa","wcb"):continue
    for x in links[r["name"]]:
        if x["url"] not in seen and interesting(r,x):
            seen.add(x["url"]);extra.append((r["name"]+"_link_"+str(len(extra)),x["url"]))
extra=extra[:14]
with ThreadPoolExecutor(max_workers=5) as ex:
    second=list(ex.map(lambda j:fetch(*j,limit=40_000_000),extra))
receipts+=second
links.update({r["name"]:catalog_links(r) for r in second})
# A second link hop is limited to explicit direct downloads in the catalogue.
third=[]
for r in second:
    for x in links[r["name"]]:
        u=x["url"]
        if u in seen or not re.search(r"/eds/\d+/download|\.zip(?:\?|$)|\.csv(?:\?|$)",u,re.I):continue
        if re.search(r"raw|login|request|contact|instruction",u+" "+x["text"],re.I):continue
        seen.add(u);third.append((r["name"]+"_data_"+str(len(third)),u))
third=third[:8]
with ThreadPoolExecutor(max_workers=4) as ex:
    receipts+=list(ex.map(lambda j:fetch(*j,limit=80_000_000),third))
(out/"catalogue_links.json").write_text(json.dumps(links,indent=2))
(out/"receipts.json").write_text(json.dumps(receipts,indent=2))
print("ACOUSTIC_INVENTORY "+json.dumps({"attempts":len(receipts),"successful_http":sum("sha256" in r for r in receipts),"zips":[{"name":r["name"],"url":r["url"],"members":len(r["zip_members"])} for r in receipts if "zip_members" in r],"source_access_only":True,"effect_estimates_computed":False}),flush=True)
