#!/usr/bin/env python3
"""Recover openly advertised UK PDC files; source metadata only."""
import csv,hashlib,io,json,re,sys,zipfile
from pathlib import Path,PurePosixPath
from urllib.parse import urljoin,urlsplit,unquote,parse_qs
from html.parser import HTMLParser
import requests
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
BASE="https://ramadda.data.bas.ac.uk/repository/entry/show?entryid="
SOURCES={"wcb":"e85a9312-8531-4261-a2f6-1c58f40cfc71","macaroni_mass":"694d1d07-da51-42b7-94b0-4404e50bdf99","gentoo_mass":"41c6b474-241a-494d-83a0-e4e6c4a846da"}
allowed={"ramadda.data.bas.ac.uk","data.bas.ac.uk","www.data.bas.ac.uk"}
def log(tag,obj): print(tag+" "+json.dumps(obj,ensure_ascii=False,separators=(",",":")),flush=True)
def get(url,cap):
    u=urlsplit(url)
    if u.scheme not in ("http","https") or u.hostname not in allowed:raise ValueError("Outside official source")
    rec={"url":url}
    with requests.get(url,timeout=(20,70),stream=True,headers={"User-Agent":"Academic ecological source audit/1.0"}) as r:
        rec.update(http_status=r.status_code,content_type=r.headers.get("Content-Type"),final_url=r.url)
        if r.status_code!=200:return None,rec
        data=bytearray()
        for ch in r.iter_content(262144):
            data.extend(ch)
            if len(data)>cap:raise ValueError("Source exceeds fixed byte cap")
    raw=bytes(data)
    rec.update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    return raw,rec
class Links(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.href=None;self.label=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            self.href=dict(attrs).get("href");self.label=[]
    def handle_data(self,d):
        if self.href:self.label.append(d.strip())
    def handle_endtag(self,tag):
        if tag=="a" and self.href:
            self.links.append((self.href," ".join(x for x in self.label if x)))
            self.href=None
def inspect(data,name):
    if data[:4]==b"PK\x03\x04":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            members=[]
            if sum(x.file_size for x in z.infolist())>250_000_000:raise ValueError("Expanded archive exceeds limit")
            for i in z.infolist():
                if i.is_dir() or i.filename.startswith("__MACOSX/"):continue
                o={"member":i.filename,"bytes":i.file_size,"crc32":format(i.CRC,"08x")}
                if i.filename.lower().endswith((".csv",".tsv",".txt")):
                    with z.open(i) as h:
                        raw=h.read(8192)
                    o["header_or_first_line"]=raw.decode("utf-8-sig",errors="replace").splitlines()[0][:2500] if raw else ""
                members.append(o)
            return {"kind":"zip","members":members}
    if data.lstrip().lower().startswith((b"<!doctype html",b"<html")):return {"kind":"HTML"}
    if b"\x00" in data[:4096]:return {"kind":"binary","prefix_hex":data[:8].hex()}
    t=data[:8192].decode("utf-8-sig",errors="replace").splitlines()
    return {"kind":"text","header":t[0][:2500] if t else "", "line_count":data.count(b"\n")}
def main():
    result={}
    for label,ident in SOURCES.items():
        folder=out/label;folder.mkdir(exist_ok=True)
        receipt={"doi":"10.5285/"+ident,"files":[],"catalogue_receipts":[]}
        try:
            raw,rec=get(BASE+ident,4_000_000)
            receipt["catalogue_receipts"].append(rec)
            if raw is None:raise ValueError("Catalogue access HTTP "+str(rec["http_status"]))
            (folder/"catalogue.html").write_bytes(raw)
            p=Links();p.feed(raw.decode("utf-8",errors="replace"))
            relevant=[]
            for href,txt in p.links:
                u=urljoin(rec["final_url"],href)
                v=urlsplit(u)
                if v.hostname not in allowed:continue
                # Only literal provider-advertised data files or child file catalogue links.
                ext=bool(re.search(r"\.(csv|tsv|zip|xlsx|xls|txt|pdf)(?:$|[?&#])",unquote(u),re.I))
                direct=("/entry/get/" in v.path or v.path.endswith("/entry/get"))
                child=("entry/show" in v.path and ext)
                if ext or direct or child:
                    relevant.append({"url":u,"label":txt,"direct":direct,"child":child})
            relevant=list({r["url"]:r for r in relevant}.values())[:40]
            receipt["advertised_links"]=relevant
            log("SG_CATALOGUE",{"source":label,"links":relevant})
            candidates=[x for x in relevant if x["direct"] or (not x["child"] and re.search(r"\.(csv|tsv|zip|xlsx|xls|txt|pdf)(?:$|[?&#])",unquote(x["url"]),re.I))]
            # If the catalogue contains child file entries, inspect them once for explicit get links.
            for j,x in enumerate([v for v in relevant if v["child"] and not v["direct"]][:10]):
                try:
                    child,cr=get(x["url"],3_000_000);receipt["catalogue_receipts"].append(cr)
                    if child is None:continue
                    (folder/f"child_{j}.html").write_bytes(child)
                    q=Links();q.feed(child.decode("utf-8",errors="replace"))
                    for h,txt in q.links:
                        u=urljoin(cr["final_url"],h);v=urlsplit(u)
                        if v.hostname in allowed and ("/entry/get/" in v.path or v.path.endswith("/entry/get")):
                            candidates.append({"url":u,"label":txt,"direct":True,"child":False})
                except Exception as e:receipt["catalogue_receipts"].append({"url":x["url"],"hold":str(e)[:250]})
            candidates=list({r["url"]:r for r in candidates}.values())
            for j,c in enumerate(candidates[:12]):
                r={"url":c["url"],"label":c["label"]}
                try:
                    b,rr=get(c["url"],90_000_000);r.update(rr)
                    if b is None:raise ValueError("HTTP "+str(rr["http_status"]))
                    kind=inspect(b,c["url"]);r["inspection"]=kind
                    if kind["kind"]=="HTML":raise ValueError("HTML instead of data file")
                    nm=PurePosixPath(unquote(urlsplit(c["url"]).path)).name
                    nm=re.sub(r"[^a-zA-Z0-9._-]","_",nm)[:150]
                    if not nm or nm in (".","..","get"):nm="source"
                    if kind["kind"]=="zip" and not nm.lower().endswith(".zip"):nm+=".zip"
                    target=f"{j:02d}_{nm}"
                    (folder/target).write_bytes(b)
                    r.update(status="PUBLIC_FILE_ACQUIRED",artifact_member=label+"/"+target)
                except Exception as e:r.update(status="HOLD",error=str(e)[:300])
                receipt["files"].append(r)
                log("SG_FILE",{"source":label,**r})
            receipt["status"]="FILE_BYTES_ACQUIRED" if any(x["status"]=="PUBLIC_FILE_ACQUIRED" for x in receipt["files"]) else "SOURCE_HOLD"
        except Exception as e:receipt.update(status="SOURCE_HOLD",error=str(e)[:400])
        result[label]=receipt
    summary={"status":"SOURCE_INVENTORY_ONLY","all_sources_with_files":all(v["status"]=="FILE_BYTES_ACQUIRED" for v in result.values()),"sources":result,"response_effects_computed":False}
    (out/"receipt.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    log("SG_SOURCE_GATE",{"status":summary["status"],"all_sources_with_files":summary["all_sources_with_files"],"sources":{k:{"status":v["status"],"file_count":len(v["files"]),"acquired":sum(x["status"]=="PUBLIC_FILE_ACQUIRED" for x in v["files"]),"error":v.get("error")} for k,v in result.items()},"response_effects_computed":False})
if __name__=="__main__":main()
