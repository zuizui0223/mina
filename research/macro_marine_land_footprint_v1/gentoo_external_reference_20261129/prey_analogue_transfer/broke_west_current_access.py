#!/usr/bin/env python3
"""Follow the identified BROKE-West record's current public download links."""
import hashlib,json,io,sys,re,zipfile
from pathlib import Path
from urllib.parse import urljoin,urlparse
from html.parser import HTMLParser
import requests
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
record="https://data.aad.gov.au/metadata/records/BROKE-West_hydroacoustic_dataset"
urls=[record,record.replace("/records/","/records/fulldisplay/"),"https://api.datacite.org/dois/10.4225/15/57590ca3cfdd5"]
wanted="edsu-2000-250-006_120H_nasc-rho_krill_meth3.csv"
class Links(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.forms=[];self.text=[];self.a=None
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="a" and d.get("href"):self.a=[d["href"],""]
        if tag=="form":self.forms.append({"action":d.get("action"),"method":d.get("method")})
        if tag=="input":self.forms.append({"input_type":d.get("type"),"name":d.get("name")})
    def handle_data(self,data):
        self.text.append(data)
        if self.a:self.a[1]+=data
    def handle_endtag(self,tag):
        if tag=="a" and self.a:self.links.append(self.a);self.a=None
def fetch(url,label,limit):
    rec={"url":url,"label":label}
    try:
        with requests.get(url,timeout=(15,40),stream=True,headers={"User-Agent":"Academic Antarctic data source audit/1.0"}) as r:
            rec.update(http_status=r.status_code,final_url=r.url,content_type=r.headers.get("Content-Type"))
            r.raise_for_status();data=bytearray()
            for c in r.iter_content(65536):
                data.extend(c)
                if len(data)>limit:raise ValueError("Fixed byte cap exceeded; seek documented small processed CSV")
        b=bytes(data);p=out/(label+".body");p.write_bytes(b);rec.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
        if zipfile.is_zipfile(io.BytesIO(b)):
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                rec["zip_crc_ok"]=z.testzip() is None
                rec["members"]=[{"name":x.filename,"bytes":x.file_size} for x in z.infolist() if not x.is_dir()]
                rec["target_members"]=[x["name"] for x in rec["members"] if Path(x["name"]).name.lower()==wanted.lower()]
        elif "html" in str(rec.get("content_type","")).lower():
            h=Links();h.feed(b.decode("utf-8",errors="replace"))
            rec["download_links"]=[{"url":urljoin(r.url,u),"text":" ".join(t.split())} for u,t in h.links if re.search(r"/eds/\d+/download|\.zip(?:\?|$)|\.csv(?:\?|$)|download|data request",u+" "+t,re.I) and not re.search(r"raw data|instruction",t,re.I)]
            rec["email_fields"]=[x for x in h.forms if x.get("input_type")=="email" or "email" in str(x.get("name","")).lower()]
            txt=" ".join(" ".join(h.text).split())
            for key in ["Revision Date","These data are publicly","available on request","available for download"]:
                i=txt.lower().find(key.lower())
                if i>=0:rec.setdefault("access_excerpts",[]).append(txt[max(0,i-20):i+220])
        elif "json" in str(rec.get("content_type","")).lower():
            j=json.loads(b);a=j.get("data",{}).get("attributes",{})
            rec["datacite"]={k:a.get(k) for k in ("doi","url","titles","publicationYear","version","updated")}
    except Exception as ex:rec["hold"]=str(ex)[:400]
    print("BROKE_ACCESS "+json.dumps({k:v for k,v in rec.items() if k!="members"}),flush=True)
    return rec
receipts=[fetch(u,"catalogue_"+str(i),5_000_000) for i,u in enumerate(urls)]
seen=set(urls)
for r in list(receipts):
    for l in r.get("download_links",[]):
        u=l["url"]; t=l["text"]
        if u in seen or urlparse(u).hostname not in {"data.aad.gov.au","transfer.data.aad.gov.au"}:continue
        if not re.search(r"/eds/\d+/download|\.zip(?:\?|$)|\.csv(?:\?|$)",u,re.I):continue
        if re.search(r"raw|request|login|contact|instruction",t,re.I):continue
        seen.add(u)
        if len(receipts)>=9:break
        receipts.append(fetch(u,"download_"+str(len(receipts)),120_000_000))
# No submitting personal information, request forms, or guessing storage identifiers.
(out/"receipts.json").write_text(json.dumps(receipts,indent=2))
status={"target_archive_verified":any(r.get("zip_crc_ok") and r.get("target_members") for r in receipts),
        "exact_filename":wanted,"attempts":len(receipts),"download_attempts":len(receipts)-3,"effect_estimates_computed":False}
print("BROKE_ACCESS_STATUS "+json.dumps(status),flush=True)
