"""Retrieve the published KRILLBASE-length-frequency catalogue and explicitly linked data files only."""
import requests,sys,json,hashlib,zipfile,io,re
from html.parser import HTMLParser
from urllib.parse import urljoin,urlparse
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
u='https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=dfbcbbf9-8673-4fef-913f-64ea7942d97a'
class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[]
 def handle_starttag(self,t,a):
  if t=='a':self.links.append(dict(a).get('href',''))
receipts=[]
def get(url,name,lim):
 r={'url':url,'name':name}
 try:
  with requests.get(url,timeout=(15,55),stream=True,headers={'User-Agent':'Antarctic macroecology research/1.0'}) as a:
   r.update(status=a.status_code,final_url=a.url,content_type=a.headers.get('Content-Type',''))
   a.raise_for_status();b=bytearray()
   for x in a.iter_content(262144):
    b.extend(x)
    if len(b)>lim:raise ValueError('size limit exceeded')
  (out/name).write_bytes(b);r.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
  if zipfile.is_zipfile(io.BytesIO(b)):
   with zipfile.ZipFile(io.BytesIO(b)) as z:
    assert z.testzip() is None
    r['members']=[dict(name=v.filename,bytes=v.file_size,crc=v.CRC) for v in z.infolist()]
 except Exception as e:r['error']=str(e)[:500]
 receipts.append(r);print('RECEIPT',json.dumps(r),flush=True);return r
r=get(u,'catalogue.html',4000000)
if 'sha256' in r:
 p=Links();p.feed((out/'catalogue.html').read_text(errors='replace'))
 urls=sorted({urljoin(r['final_url'],h) for h in p.links if h})
 urls=[x for x in urls if urlparse(x).hostname in ['ramadda.data.bas.ac.uk','data.bas.ac.uk']]
 (out/'links.json').write_text(json.dumps(urls,indent=2))
 files=[x for x in urls if re.search(r'\.(zip|csv|xlsx)(?:\?|$)|/entry/get',x,re.I)]
 for i,x in enumerate(files[:12]):get(x,f'data_{i:02d}',60000000)
(out/'receipts.json').write_text(json.dumps(receipts,indent=2))
