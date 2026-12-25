"""Read publisher's public supplementary documentation; no protected archive requests."""
import urllib.request,hashlib,json
from pathlib import Path
O=Path("auv_doc");O.mkdir(exist_ok=True)
u="https://www.usap-dc.org/readme/602056"
try:
    with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"marine ecology source audit"}),timeout=20) as r:
        b=r.read(1000001);assert len(b)<=1000000
        m=dict(url=r.geturl(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),type=r.headers.get("Content-Type"))
    (O/"readme.txt").write_bytes(b);print(b.decode(errors="replace")[:15000],flush=True)
except Exception as e:m=dict(url=u,error=repr(e))
(O/"receipt.json").write_text(json.dumps(m,indent=2));print(json.dumps(m),flush=True)
