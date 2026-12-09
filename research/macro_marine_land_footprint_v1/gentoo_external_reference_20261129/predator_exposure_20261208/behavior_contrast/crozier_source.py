"""Acquire exact public Cape Crozier source tables from prior audited catalog."""
import urllib.request, urllib.parse, json, hashlib, time
from pathlib import Path
O=Path("crozier_source");O.mkdir(exist_ok=True)
CAT="https://xa1dj38zu1.execute-api.us-east-2.amazonaws.com/"
PINS={"croz_2223_lotek_positions_filtered.csv":"277251b82e85a434f892ec48617535ed9a5dbdc71320eff04cd043b450a7ab63","Lotek_divelocs_interp_60min_v2023-07-20.csv":"93de178735928fffc9f087ea3d4fc92bf61a0042a61fa29440f7dcdf131d96ab"}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"mina research reproducibility"}),timeout=60) as r:return r.read()
catalog=json.loads(get(CAT+"?"+urllib.parse.urlencode({"path":"AllData/NSF-ANT-2040048/data/","_":str(time.time())})))
records=[]
for name,pin in PINS.items():
    a=[a for a in catalog["files"] if a["key"].endswith("/"+name)];assert len(a)==1
    b=get(a[0]["url"]);h=hashlib.sha256(b).hexdigest()
    assert h==pin,(name,h,pin)
    (O/name).write_bytes(b);records.append(dict(name=name,sha256=h,bytes=len(b),source_key=a[0]["key"]))
(O/"receipt.json").write_text(json.dumps(records,indent=2))
print(json.dumps(records),flush=True)
