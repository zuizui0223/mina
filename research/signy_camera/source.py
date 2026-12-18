import json,hashlib,os,subprocess
from pathlib import Path
from urllib.request import urlopen
base='https://datadryad.org/api/v2'
def meta(path):
    with urlopen(base+path,timeout=40) as resp:
        return json.load(resp)
d=meta('/datasets/doi%3A10.5061%2Fdryad.x69p8czmk')
print(d['title'],d['_links']['stash:version'])
v=d['_links']['stash:version']['href'].split('/')[-1]
files=meta('/versions/'+v+'/files')['_embedded']['stash:files']
assert {f['path'] for f in files}=={'ChinstrapForagingDiveOutcomesVariables.csv','README_file.txt'}
for f in files:
    print({k:f.get(k) for k in ['path','size','digest','digestType','description','id']},flush=True)
    print(f['_links']['self'])
    dest=Path(f['path'])
    if not dest.exists():
        token=os.getenv('DRYAD_TOKEN')
        args=['curl','-sSL','--max-time','60','--proto','=https','-w','%{http_code}','-o',str(dest)]
        if token:args+=['-H','Authorization: Bearer '+token]
        status=subprocess.check_output(args+[base+'/files/'+f['_links']['self']['href'].split('/')[-1]+'/download'],text=True)
        print(dest,status,flush=True)
        if status!='200':
            dest.unlink(missing_ok=True)
            continue
    print(dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest())
    if dest.suffix=='.csv':print(dest.read_bytes().splitlines()[0][:500])
    assert dest.stat().st_size==f['size'] and hashlib.sha256(dest.read_bytes()).hexdigest()==f['digest']
