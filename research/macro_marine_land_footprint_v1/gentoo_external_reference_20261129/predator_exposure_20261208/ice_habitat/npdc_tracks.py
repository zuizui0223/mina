"""Download released public attachments from NPDC's official frontend API."""
import urllib.request, json, hashlib, zipfile,io
from pathlib import Path
O=Path("npdc_tracks");O.mkdir(exist_ok=True)
base="https://next.api.npolar.no/dataset/8a2f44d4-1708-4ce9-8ad7-b820440aa2d2/attachment/"
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 research data audit"}),timeout=25) as r:
        b=r.read(60000001);assert len(b)<=60000000
        return b,r.geturl(),r.headers.get("Content-Type","")
b,u,ct=get(base+"?skip=0&take=100&count=true")
(O/"listing.json").write_bytes(b);x=json.loads(b);print(json.dumps(x)[:16000],flush=True)
items=x.get("items",[]) if isinstance(x,dict) else x
res=[]
for a in items:
    n=Path(a.get("filename","")).name;ident=a.get("id")
    if not n or not ident:continue
    # Never request nonreleased or authenticated assets. API public listing, no credentials.
    if a.get("released") is False or a.get("release") is False or a.get("embargo"):continue
    try:
        bb,uu,cc=get(base+ident+"/_blob?disposition=attachment")
        assert not (b"<html" in bb[:300].lower() or cc.startswith("text/html"))
        (O/n).write_bytes(bb);rec=dict(file=n,url=uu,type=cc,bytes=len(bb),sha256=hashlib.sha256(bb).hexdigest())
        if zipfile.is_zipfile(io.BytesIO(bb)):
            with zipfile.ZipFile(io.BytesIO(bb)) as z:rec["members"]=z.namelist()
        res.append(rec);print(json.dumps(rec),flush=True)
    except Exception as e:res.append(dict(file=n,error=repr(e)))
(O/"receipt.json").write_text(json.dumps(res,indent=2))
