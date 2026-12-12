"""One publisher-link and exact cited software release audit, no authentication."""
import urllib.request, urllib.parse, json, hashlib, re
from pathlib import Path
O=Path("swarm_followup");O.mkdir(exist_ok=True)
def get(name,url,limit=30000000):
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"marine ecology source audit"}),timeout=20) as r:
   b=r.read(limit+1);assert len(b)<=limit
   rec=dict(name=name,url=r.geturl().split("?")[0],bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),type=r.headers.get("Content-Type"))
  (O/name).write_bytes(b);print(json.dumps(rec),flush=True);return rec
 except Exception as e:
  rec=dict(name=name,url=url,error=repr(e));print(json.dumps(rec),flush=True);return rec
u="http://modata.ceoe.udel.edu/public/Antarctica_2020/SWARM_Penguin_CSVs/"
a=get("penguin_index.html",u,2000000);res=[a]
if "error" not in a:
 text=(O/"penguin_index.html").read_text(errors="replace")
 for link in re.findall(r'href=["\']([^"\']+)["\']',text,re.I):
  url=urllib.parse.urljoin(u,link);p=urllib.parse.urlsplit(url)
  if p.hostname=="modata.ceoe.udel.edu" and p.path.startswith("/public/Antarctica_2020/SWARM_Penguin_CSVs/") and re.search(r"\.(csv|zip)$",p.path,re.I):
   res.append(get(Path(urllib.parse.unquote(p.path)).name,url))
z=get("zenodo_record.json","https://zenodo.org/api/records/7768458",2000000);res.append(z)
if "error" not in z:
 q=json.loads((O/"zenodo_record.json").read_text());print(json.dumps({"version":q.get("metadata",{}).get("version"),"files":[{"key":f.get("key"),"size":f.get("size"),"checksum":f.get("checksum")} for f in q.get("files",[])]}),flush=True)
(O/"receipt.json").write_text(json.dumps(res,indent=2))
