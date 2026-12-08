"""Resolve public repository file links; audit bytes only, no climate outcomes."""
import urllib.request,urllib.parse,re,json,hashlib,zipfile,io,concurrent.futures
from pathlib import Path
out=Path("source_retry");out.mkdir(exist_ok=True)
def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 research data audit"})
    with urllib.request.urlopen(req,timeout=25) as r:
        b=r.read(250_000_001)
        if len(b)>250_000_000:raise ValueError("oversize")
        return b,r.geturl(),r.headers.get("Content-Type","")
def save(n,b,u,ct):
    (out/n).write_bytes(b)
    return dict(file=n,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),url=u,content_type=ct)
def bas(eid,expected):
    base="https://ramadda.data.bas.ac.uk/repository"
    b,u,ct=get(base+"/entry/show?entryid="+eid)
    s=b.decode()
    result=[]
    for n in expected:
        # read exact public child id and file size from official catalogue JSON
        m=re.search(r'"id":"(synth:[^"]+)",\s*"name":"'+re.escape(n)+r'"',s)
        if not m:result.append(dict(file=n,error="catalog id missing"));continue
        cid=m.group(1)
        for path in ["/entry/get/"+urllib.parse.quote(n)+"?entryid="+urllib.parse.quote(cid,safe=""),"/entry/get?entryid="+urllib.parse.quote(cid,safe="")]:
            try:
                bb,uu,cc=get(base+path)
                valid=(n.endswith(".pdf") and bb.startswith(b"%PDF-")) or (n.endswith(".kmz") and zipfile.is_zipfile(io.BytesIO(bb))) or (n.endswith(".csv") and b"<html" not in bb[:2000].lower() and len(bb)>10000)
                if valid:result.append(save(n,bb,uu,cc));break
            except Exception as exc:pass
        else:result.append(dict(file=n,error="download did not validate",id=cid))
    return result
def aadc():
    root="https://data.aad.gov.au"
    b,u,ct=get(root+"/eds/5959/download")
    s=b.decode()
    scripts=re.findall(r'<script[^>]+src="([^"]+\.js)"',s)
    result=[]
    for p in scripts:
        try:
            bb,uu,cc=get(urllib.parse.urljoin(root,p)); t=bb.decode(errors="replace")
            (out/"aadc_js.txt").write_text(t)
            # audit public app's own endpoint strings; do not invent authentication
            matches=[]
            for m in re.finditer(r"download|/api/|baseURL|/eds/",t,re.I):
                q=t[max(0,m.start()-100):m.end()+160]
                if any(x in q.lower() for x in ("eds","dataset","api/","baseurl","downloadfile","downloadurl")):matches.append(q)
            (out/"aadc_endpoint_candidates.txt").write_text("\n".join(matches[:1000]))
            result.append(dict(file="aadc_js.txt",bytes=len(bb),url=uu,sha256=hashlib.sha256(bb).hexdigest()))
        except Exception as e:result.append(dict(error=repr(e)))
    return result
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    fs=[pool.submit(bas,"3155805f-6d8b-4a27-8dbf-91f2c10a4ba7",["SNPEdatabase.csv","SNPE_readme.pdf"]),pool.submit(bas,"fb0547e4-d2c1-4580-8c98-182f1da7d9ae",["emperor_colony_locations2023.kmz"]),pool.submit(aadc)]
    results=[]
    for f in fs:
        try:results.extend(f.result())
        except Exception as e:results.append(dict(error=repr(e)))
(out/"receipt.json").write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
