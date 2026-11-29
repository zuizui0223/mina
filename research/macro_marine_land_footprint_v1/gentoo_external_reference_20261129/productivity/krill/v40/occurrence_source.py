"""Public occurrence export for geometric support only; never infer absence or counts."""
import requests,sys,json,hashlib,zipfile,io
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin,urlparse
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
u='https://data.aad.gov.au/ipt/resource?r=socpr'
r=requests.get(u,timeout=45);r.raise_for_status();(out/'ipt.html').write_bytes(r.content)
class L(HTMLParser):
 def __init__(self):super().__init__();self.links=[]
 def handle_starttag(self,t,a):
  if t=='a':self.links.append(dict(a).get('href',''))
p=L();p.feed(r.text)
urls=sorted({urljoin(r.url,h) for h in p.links if 'archive.do' in h or 'archive?r=' in h})
urls=[x for x in urls if urlparse(x).hostname=='data.aad.gov.au']
print('LINKS',urls,flush=True);assert len(urls)==1,urls
a=requests.get(urls[0],timeout=(20,120));a.raise_for_status()
assert len(a.content)<30000000
with zipfile.ZipFile(io.BytesIO(a.content)) as z:
 assert z.testzip() is None
 members=[dict(name=m.filename,size=m.file_size,crc=m.CRC) for m in z.infolist()]
(out/'socpr_occurrences.zip').write_bytes(a.content)
(out/'receipt.json').write_text(json.dumps(dict(catalogue=r.url,download_url=a.url,sha256=hashlib.sha256(a.content).hexdigest(),bytes=len(a.content),members=members,note='Presence-only export. Geometric support audit only; no zeros or abundance imputation.'),indent=2))
