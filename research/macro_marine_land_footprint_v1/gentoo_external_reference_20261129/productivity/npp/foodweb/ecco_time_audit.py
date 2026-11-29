"""Inspect public author-code archive via validated HTTP ranges, never infer dates from seasons."""
import requests,zipfile,io,re,sys,json,hashlib
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
url='https://zenodo.org/api/records/20563987'
r=requests.get(url,timeout=30);r.raise_for_status()
f=next(f for f in r.json()['files'] if f['key']=='Code_Savellietal.zip')
assert f['size']==1848559452 and f['checksum']=='md5:f3222c6f2a53c9c956e0fa92b79e49ac'
u=f['links'].get('self') or f['links']['content'];N=f['size'];reads=[]
class Remote(io.RawIOBase):
    def __init__(self):self.pos=0;self.total=0
    def seekable(self):return True
    def readable(self):return True
    def tell(self):return self.pos
    def seek(self,n,whence=0):
        self.pos={0:n,1:self.pos+n,2:N+n}[whence];return self.pos
    def read(self,n=-1):
        if n<0:n=N-self.pos
        n=min(n,N-self.pos)
        if n<=0:return b''
        if n>20_000_000 or self.total+n>40_000_000:raise ValueError('range budget exceeded')
        a=self.pos;b=a+n-1
        with requests.get(u,headers={'Range':f'bytes={a}-{b}','Accept-Encoding':'identity'},stream=True,timeout=(20,60)) as resp:
            assert resp.status_code==206,(resp.status_code,'range unsupported; no full download')
            assert resp.headers.get('Content-Range')==f'bytes {a}-{b}/{N}',resp.headers.get('Content-Range')
            data=resp.content
        assert len(data)==n
        self.pos+=n;self.total+=n;reads.append({'start':a,'end':b,'sha256':hashlib.sha256(data).hexdigest()});return data
try:
    with zipfile.ZipFile(Remote()) as z:
        entries=[dict(name=v.filename,size=v.file_size,compressed=v.compress_size,crc=v.CRC) for v in z.infolist()]
        (out/'inventory.json').write_text(json.dumps(entries,indent=2))
        cand=[v for v in z.infolist() if v.file_size<=2_000_000 and re.search(r'\.(m|py|ipynb|txt|md|jl|r)$',v.filename,re.I) and '__MACOSX' not in v.filename]
        # Fixed text code inspection only; no full archive checksum claimed.
        ordered=sorted(cand,key=lambda v:(not bool(re.search(r'pp|amazon|main|time|date|plot|darwin',v.filename,re.I)),v.file_size,v.filename))
        findings=[];used=0
        for v in ordered[:100]:
            if used+v.file_size>12_000_000:break
            raw=z.read(v);used+=len(raw);s=raw.decode('utf-8',errors='replace')
            lines=s.splitlines();hits=[(i+1,line[:600]) for i,line in enumerate(lines) if re.search(r'PP_Amazon|psfresh|1992|2022|2023|383|372|datetime|datenum|time\s*=|date\s*=',line,re.I)]
            if hits:
                name=f'{len(findings):03d}_'+Path(v.filename).name
                (out/name).write_bytes(raw);findings.append(dict(path=v.filename,local=name,sha256=hashlib.sha256(raw).hexdigest(),crc=v.CRC,hits=hits[:100]))
        (out/'findings.json').write_text(json.dumps(findings,indent=2))
        print('FILES',len(entries),'TEXT',len(cand),'INSPECTED',len(findings),'BYTES',used,flush=True)
        for x in findings:print('MATCH',x['path'],str(x['hits'][:10])[:1800],flush=True)
except Exception as e:
    (out/'error.txt').write_text(repr(e));print('HOLD',repr(e),flush=True)
finally:(out/'range_receipts.json').write_text(json.dumps({'url':u,'publisher_size':N,'publisher_md5':f['checksum'],'partial_only':True,'ranges':reads},indent=2))
