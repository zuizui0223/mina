"""Fetch open source archives and inspect formats; never read climate outcomes."""
import json, hashlib, zipfile, io, re, csv, time, urllib.request, urllib.parse
from pathlib import Path
from html.parser import HTMLParser
out=Path("source_gate");out.mkdir(exist_ok=True)
class Links(HTMLParser):
    def __init__(self): super().__init__();self.links=[];self.cur=None
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            self.cur=[dict(attrs).get("href",""),""]
    def handle_data(self,s):
        if self.cur is not None:self.cur[1]+=s
    def handle_endtag(self,tag):
        if tag=="a" and self.cur is not None:self.links.append(self.cur);self.cur=None
def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":"mina-source-audit/1.0 research open data"})
    with urllib.request.urlopen(req,timeout=45) as r:
        b=r.read(250_000_001)
        if len(b)>250_000_000:raise ValueError("oversize")
        return b,r.geturl(),r.headers.get("Content-Type",""),r.headers.get("Content-Disposition","")
def inventory(b):
    if zipfile.is_zipfile(io.BytesIO(b)):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            result=[]
            for n in z.namelist():
                a={"path":n,"bytes":z.getinfo(n).file_size}
                if n.lower().endswith((".csv",".tsv",".txt")) and 0<a["bytes"]<80_000_000:
                    try:
                        lines=z.read(n).decode("utf-8-sig").splitlines()
                        a["physical_lines"]=len(lines);a["first_lines"]=lines[:3]
                    except UnicodeError:pass
                if n.lower().endswith(".xlsx"):
                    try:
                        with zipfile.ZipFile(io.BytesIO(z.read(n))) as q:a["xlsx_members"]=q.namelist()
                    except Exception:pass
                result.append(a)
            return {"format":"zip","members":result}
    if b[:5]==b"%PDF-":return {"format":"pdf"}
    try:
        s=b.decode("utf-8-sig")
        if re.search(r"<(?:!doctype|html|head|body)\b",s[:3000],re.I):return {"format":"html","head":s[:400]}
        lines=s.splitlines();return {"format":"text","physical_lines":len(lines),"first_lines":lines[:3]}
    except UnicodeError:return {"format":"binary","magic":b[:12].hex()}
def capture(label,url,attempts=2):
    rec={"label":label,"requested":url}
    for i in range(attempts):
        try:
            b,u,ct,cd=get(url);inv=inventory(b)
            rec.update(final_url=u,content_type=ct,content_disposition=cd,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),inventory=inv)
            name=label+(".zip" if inv["format"]=="zip" else ".pdf" if inv["format"]=="pdf" else ".html" if inv["format"]=="html" else ".txt")
            (out/name).write_bytes(b);rec.update(file=name,status="HTML_NOT_DATA" if inv["format"]=="html" else "ACQUIRED")
            break
        except Exception as e:
            rec["status"]="FAILED";rec["error"]=repr(e)
    print("SOURCE_GATE",json.dumps({k:v for k,v in rec.items() if k!="inventory"},ensure_ascii=False),flush=True)
    return rec
records=[]
records.append(capture("east_antarctic_occupancy","https://data.aad.gov.au/eds/5959/download"))
records.append(capture("iasb_dwca","https://data.aad.gov.au/ipt/archive.do?r=iasb"))
for label,eid in [("snow_petrel","3155805f-6d8b-4a27-8dbf-91f2c10a4ba7"),("emperor_2023","fb0547e4-d2c1-4580-8c98-182f1da7d9ae")]:
    url="https://ramadda.data.bas.ac.uk/repository/entry/show?entryid="+eid
    rec=capture(label+"_catalog",url,1);records.append(rec)
    if rec["status"]!="HTML_NOT_DATA":continue
    parser=Links();parser.feed((out/rec["file"]).read_text(errors="replace"))
    links=[]
    for href,labeltext in parser.links:
        u=urllib.parse.urljoin(rec["final_url"],href);p=urllib.parse.urlsplit(u)
        if p.hostname not in ("ramadda.data.bas.ac.uk","data.bas.ac.uk"):continue
        if not (re.search(r"\.(csv|pdf|zip|kml|shp)(?:$|[?#])",u,re.I) or (re.search(r"\.(csv|pdf|zip|kml|shp)\b",labeltext,re.I) and "/entry/get" in u)):continue
        if u not in [a[0] for a in links]:links.append((u,labeltext))
    (out/(label+"_links.json")).write_text(json.dumps(links,indent=2))
    for i,(u,txt) in enumerate(links[:20]):records.append(capture(label+"_file_"+str(i),u,1))
(out/"receipt.json").write_text(json.dumps(records,indent=2,ensure_ascii=False))
print("GATE_COMPLETE",len(records),"acquired",sum(r["status"]=="ACQUIRED" for r in records),flush=True)
# A successful job means the audit executed, not that every source passed.
