"""Acquire official BAS catalogue and Palmer LTER original data, with source receipts."""
from pathlib import Path
from urllib.parse import urljoin,urlparse
import requests,hashlib,json,re,sys
from html.parser import HTMLParser
from concurrent.futures import ThreadPoolExecutor
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
receipts=[]
def get(url,name,limit=60_000_000):
    rec={'url':url,'name':name}
    try:
        with requests.get(url,timeout=(15,45),stream=True,headers={'User-Agent':'Antarctic macroecology research/1.0'}) as r:
            rec.update(status=r.status_code,final_url=r.url,content_type=r.headers.get('Content-Type'))
            if r.status_code!=200:raise ValueError('HTTP '+str(r.status_code))
            bs=bytearray()
            for ch in r.iter_content(262144):
                bs.extend(ch)
                if len(bs)>limit:raise ValueError('download limit')
        p=out/name;p.write_bytes(bs);rec.update(bytes=len(bs),sha256=hashlib.sha256(bs).hexdigest())
        print('RECEIPT',json.dumps(rec),flush=True)
        return rec
    except Exception as e:
        rec['error']=str(e)[:400];print('HOLD',json.dumps(rec),flush=True)
        return rec
class Links(HTMLParser):
    def __init__(self):super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='a' and 'href' in a:self.links.append(a['href'])
bas='https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=8b00a915-94e3-4a04-a903-dd4956346439'
rec=get(bas,'bas_catalogue.html',4_000_000);receipts.append(rec)
if 'sha256' in rec:
    p=Links();p.feed((out/'bas_catalogue.html').read_text(errors='replace'))
    urls=sorted({urljoin(rec['final_url'],h) for h in p.links if urlparse(urljoin(rec['final_url'],h)).hostname in ['ramadda.data.bas.ac.uk','data.bas.ac.uk','www.bas.ac.uk']})
    (out/'bas_links.json').write_text(json.dumps(urls,indent=2))
    # Follow direct original data/file or child entry links only. No authenticated endpoints.
    candidates=[u for u in urls if re.search(r'\.csv(?:\?|$)|\.zip(?:\?|$)|entry/get',u,re.I)]
    for i,u in enumerate(candidates[:8]):receipts.append(get(u,f'bas_file_{i:02d}',30_000_000))
receipts.append(get('https://ramadda.data.bas.ac.uk/repository/entry/get/krillbase.zip?entryid=synth%3A8b00a915-94e3-4a04-a903-dd4956346439%3AL2tyaWxsYmFzZS56aXA%3D','krillbase_original.zip',30_000_000))
er='https://pallter-data.marine.rutgers.edu/erddap'
jobs=[]
for nm in ['ZooplanktonDensityHistorical','ZooplanktonDensityCurrent']:
    jobs += [(er+'/info/'+nm+'/index.csv',nm+'_metadata.csv'),(er+'/tabledap/'+nm+'.csv',nm+'.csv')]
# EDI DOI resolver pages provide package identifier and entity URLs, retained as provenance.
for doi,n in [('03e6d72a78bc2512ef5bb327e686f8fa','historical'),('25b4c17c2c53892d09721299d1a070cb','current')]:
    jobs.append(('https://doi.org/10.6073/pasta/'+doi,'EDI_'+n+'.html'))
with ThreadPoolExecutor(max_workers=4) as ex:receipts.extend(ex.map(lambda v:get(*v),jobs))
(out/'receipts.json').write_text(json.dumps(receipts,indent=2))
