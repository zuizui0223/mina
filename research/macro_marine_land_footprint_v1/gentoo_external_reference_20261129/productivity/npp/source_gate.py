"""Inspect public source metadata; download only exact designated depth-integrated and grid inputs if identifiable."""
import json,requests,hashlib,sys,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
session=requests.Session();session.headers.update({'User-Agent':'Antarctic coastal macroecology research/1.0'})
def inspect(rid):
    url=f'https://zenodo.org/api/records/{rid}'
    r=session.get(url,timeout=45);r.raise_for_status();j=r.json()
    (out/f'{rid}_record.json').write_text(json.dumps(j,indent=2))
    print('RECORD',rid,j.get('metadata',{}).get('title'),j.get('metadata',{}).get('license'),flush=True)
    for f in j.get('files',[]): print('FILE',rid,f.get('key'),f.get('size'),f.get('checksum'),flush=True)
    return j
def download(f,rid):
    key=f['key'];p=out/Path(key).name;h=hashlib.md5();s=hashlib.sha256()
    url=f['links'].get('self') or f['links'].get('content')
    if not url:raise ValueError('missing provider file URL')
    with requests.get(url,stream=True,timeout=(20,120),headers={'User-Agent':'Antarctic coastal macroecology research/1.0'}) as r:
        r.raise_for_status()
        with p.open('wb') as w:
            for chunk in r.iter_content(1024*1024):
                if chunk:w.write(chunk);h.update(chunk);s.update(chunk)
    assert p.stat().st_size==f['size'] and 'md5:'+h.hexdigest()==f['checksum'],key
    row={'record':rid,'name':key,'bytes':p.stat().st_size,'md5':h.hexdigest(),'sha256':s.hexdigest(),'url':url}
    (out/(p.name+'.receipt.json')).write_text(json.dumps(row,indent=2))
    print('VERIFIED',json.dumps(row),flush=True)
jobs=[]
for rid in [20563987,20797488]:
    try:
        j=inspect(rid)
        fs=j.get('files',[])
        if rid==20563987:
            candidates=[f for f in fs if re.search(r'(^|[_-])PP([_.-]|$)',f['key'],re.I) and 'psfresh' in f['key'].lower() and not re.search(r'3d|plume',f['key'],re.I)]
            grids=[f for f in fs if f['key']=='ECCO_V4r5.zip']
            print('BASELINE_CANDIDATES',[(f['key'],f['size']) for f in candidates],flush=True)
            if len(candidates)==1 and len(grids)==1 and sum(f['size'] for f in candidates+grids)<500_000_000:
                jobs.extend((f,rid) for f in candidates+grids)
        else:
            chosen=[f for f in fs if f['key'] in ['Monthly_NPP_DbPM_gap-filled.nc','Monthly_NPP_DbPM_Original.nc']]
            if len(chosen)==2 and sum(f['size'] for f in chosen)<350_000_000:
                jobs.extend((f,rid) for f in chosen)
    except Exception as e:
        print('SOURCE_METADATA_FAIL',rid,type(e).__name__,str(e)[:500],flush=True)
        (out/f'{rid}_error.txt').write_text(str(e))
def safe(job):
    try: download(*job)
    except Exception as e: print('DOWNLOAD_FAIL',job[0]['key'],str(e)[:500],flush=True);(out/(Path(job[0]['key']).name+'.error.txt')).write_text(str(e))
with ThreadPoolExecutor(max_workers=2) as ex:list(ex.map(safe,jobs))
