"""Public NPDC file listing and download discovery; no auth or private data."""
import urllib.request, urllib.parse, concurrent.futures, re, json, hashlib, zipfile, io
from pathlib import Path
O=Path("npdc_file_gate");O.mkdir(exist_ok=True);uid="8a2f44d4-1708-4ce9-8ad7-b820440aa2d2";base="https://data.npolar.no";api="https://api.npolar.no"
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 research data audit","Accept":"*/*"}),timeout=15) as r:
        b=r.read(60000001);assert len(b)<=60000000
        return b,r.geturl(),r.headers.get("Content-Type","")
def fetch(name,u):
    try:
        b,url,ct=get(u); (O/name).write_bytes(b);x=dict(name=name,url=url,type=ct,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
        if zipfile.is_zipfile(io.BytesIO(b)):
            with zipfile.ZipFile(io.BytesIO(b)) as z:x["members"]=z.namelist()
        if "json" in ct:x["data"]=json.loads(b)
        print(json.dumps(x)[:12000],flush=True);return x
    except Exception as e:
        x=dict(name=name,url=u,error=repr(e));print(json.dumps(x),flush=True);return x
routes={"landing.html":base+"/dataset/"+uid,"file_page.html":base+"/dataset/"+uid+"/file","file_api.json":api+"/dataset/"+uid+"/file","files_api.json":api+"/dataset/"+uid+"/files","frontend_file.json":base+"/api/dataset/"+uid+"/file"}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as e:res=list(e.map(lambda x:fetch(*x),routes.items()))
if (O/"landing.html").exists():
    s=(O/"landing.html").read_text(errors="replace");links=re.findall(r'<script[^>]+src=["\']([^"\']+\.js)["\']',s)
    for i,link in enumerate(links[:10]):
        url=urllib.parse.urljoin(base,link)
        if urllib.parse.urlsplit(url).hostname=="data.npolar.no":
            x=fetch("script"+str(i)+".js",url);res.append(x)
            if (O/x["name"]).exists():
                js=(O/x["name"]).read_text(errors="replace");m=[q.group(0) for q in re.finditer(r'.{0,100}(?:/file[s]?\b|fileApi|fileService|api\.npolar\.no|/download\b|/storage\b|/dataset/).{0,150}',js)]
                (O/("candidates"+str(i)+".txt")).write_text("\n".join(m[:1000]))
(O/"receipt.json").write_text(json.dumps(res,indent=2))
