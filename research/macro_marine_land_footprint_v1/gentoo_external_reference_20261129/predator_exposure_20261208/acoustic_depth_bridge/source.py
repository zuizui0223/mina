import urllib.request, hashlib,json,concurrent.futures
from pathlib import Path
O=Path("swarm_sources");O.mkdir(exist_ok=True)
urls={"krill.csv":"https://datadocs.bco-dmo.org/dataset/949922/file/6YNZ87mholJX8K/949922_v1_ek80krill.csv","acrobat.nc":"https://datadocs.bco-dmo.org/dataset/916046/file/OJR8PoXIDZAPq/swarm2020_acrobat.nc","metadata.json":"https://datadocs.bco-dmo.org/dataset/916046/file/WWRqQzKiz0NXKk/PLDP2020_acrobat_metadata.json","penguin_directory.html":"https://modata.ceoe.udel.edu/public/Antarctica_2020/SWARM_Penguin_CSVs/"}
def get(item):
 n,u=item
 try:
  with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"marine research reproducibility audit"}),timeout=35) as r:
   b=r.read(30000001);assert len(b)<=30000000;rec=dict(name=n,url=r.geturl(),bytes=len(b),md5=hashlib.md5(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest(),type=r.headers.get("Content-Type"))
  if n=="krill.csv":assert rec["md5"]=="cd207e24b097bfd1277bbc2cb0b5c6af"
  if n=="acrobat.nc":assert b[:3]==b"CDF" or b[:4]==b"\x89HDF"
  (O/n).write_bytes(b);print(json.dumps(rec),flush=True);return rec
 except Exception as e:
  rec=dict(name=n,url=u,error=repr(e));print(json.dumps(rec),flush=True);return rec
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:res=list(ex.map(get,urls.items()))
(O/"receipt.json").write_text(json.dumps(res,indent=2))
