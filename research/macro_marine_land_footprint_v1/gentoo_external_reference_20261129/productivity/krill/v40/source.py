"""Retrieve only the provider's explicitly public quantitative SO-CPR archive."""
import requests,sys,json,hashlib,zipfile,io
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
urls=[('https://data.aad.gov.au/metadata/records/fulldisplay/AADC-00099','metadata_full.html',4000000),('https://data.aad.gov.au/eds/6226/download','download_landing.html',4000000),('https://data.aad.gov.au/eds/6226/download','socpr_original.zip',80000000)]
receipts=[]
for url,name,limit in urls:
    r={'url':url,'name':name}
    try:
        with requests.get(url,timeout=(20,90),stream=True,headers={'User-Agent':'Antarctic macroecology research/1.0'}) as a:
            r.update(status=a.status_code,final_url=a.url,content_type=a.headers.get('Content-Type'),content_disposition=a.headers.get('Content-Disposition'))
            a.raise_for_status()
            b=bytearray()
            for ch in a.iter_content(262144):
                b.extend(ch)
                if len(b)>limit:raise ValueError('size limit exceeded')
        if name.endswith('.zip') and not zipfile.is_zipfile(io.BytesIO(b)):
            (out/'nonzip_response.html').write_bytes(b)
            raise ValueError('provider returned non-ZIP; preserve response for diagnosis')
        if name.endswith('.zip'):
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                assert z.testzip() is None
                r['members']=[{'name':x.filename,'size':x.file_size,'crc':x.CRC} for x in z.infolist()]
        (out/name).write_bytes(b)
        r.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    except Exception as e:r['error']=repr(e)
    receipts.append(r);print('RECEIPT',json.dumps(r),flush=True)
(out/'receipts.json').write_text(json.dumps(receipts,indent=2))
