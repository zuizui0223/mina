"""Public archive acquisition and metadata inventory; no biological fitting."""
import urllib.request, urllib.parse, json, re, hashlib, io, zipfile, tarfile, concurrent.futures
from pathlib import Path
O=Path("resource_sources"); O.mkdir(exist_ok=True)
LIMIT=120000000
def get(u):
    req=urllib.request.Request(u,headers={"User-Agent":"Antarctic ecological research source audit"})
    with urllib.request.urlopen(req,timeout=35) as r:
        b=r.read(LIMIT+1); assert len(b)<=LIMIT,"size cap"
        return b,r.geturl(),r.headers.get("Content-Type","")
def fetch(name,u):
    try:
        b,url,ct=get(u)
        (O/name).write_bytes(b)
        rec=dict(file=name,url=url,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),content_type=ct)
        if zipfile.is_zipfile(io.BytesIO(b)):
            with zipfile.ZipFile(io.BytesIO(b)) as z:rec["members"]=z.namelist()[:200]
        elif b[:2]==b'\x1f\x8b':
            try:
                with tarfile.open(fileobj=io.BytesIO(b),mode="r:gz") as t:rec["members"]=t.getnames()[:200]
            except Exception as e:rec["archive_error"]=repr(e)
        elif "html" in ct.lower():
            rec["links"]=[urllib.parse.urljoin(url,x) for x in re.findall(r'href=["\']([^"\']+)["\']',b.decode(errors="replace"),flags=re.I)][:200]
        print(json.dumps(rec,ensure_ascii=False)[:14000],flush=True)
        return rec
    except Exception as e:
        rec=dict(file=name,requested=u,error=repr(e));print(json.dumps(rec),flush=True);return rec
base="https://www.ncei.noaa.gov/archive/accession/0176315/1.1/data/0-data/"
bas="https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=8b00a915-94e3-4a04-a903-dd4956346439"
urls={"noaa_doi.html":"https://doi.org/10.25921/he8t-r751","noaa_directory.html":base,"noaa_public_catalog.html":"https://www.ncei.noaa.gov/access/metadata/landing-page/bin/iso?id=gov.noaa.nodc:0176315","krillbase_landing.html":bas,"krillbase_release.zip":bas+"&output=zip"}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:res=list(ex.map(lambda p:fetch(*p),urls.items()))
# Only follow data-file links advertised on the public official landing pages/directories.
seen=set()
for a in list(res):
    for url in a.get("links",[]):
        u=urllib.parse.urlsplit(url); n=Path(urllib.parse.unquote(u.path)).name
        if u.hostname not in {"www.ncei.noaa.gov","accession.nodc.noaa.gov","data.ncei.noaa.gov","ramadda.data.bas.ac.uk"}:continue
        if url in seen:continue
        if re.search(r"\.(?:xlsx|csv|tar\.gz|zip)$",n,re.I) and ("amlr" in n.lower() or "0176315" in n or "krill" in n.lower()):
            seen.add(url);res.append(fetch(n,url))
(O/"receipt.json").write_text(json.dumps(res,indent=2,ensure_ascii=False))
