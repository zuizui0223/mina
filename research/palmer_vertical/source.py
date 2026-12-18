"""Retrieve BCO-DMO 949922 v1, with a hash-pinned prior ingest as fallback."""
from pathlib import Path
import os, hashlib, subprocess, json, io, zipfile

def read(url, auth=False):
    args = ['curl','-fsSL','--max-time','60','--retry','1']
    if auth:
        args += ['-H','Authorization: Bearer '+os.environ['GH_TOKEN']]
    return subprocess.run(args+[url],capture_output=True).stdout

def check(data):
    if hashlib.sha256(data).hexdigest() == '18a1baaa95776638850605c5ec718acc18fd2948e7c55839b5cead2953598c36':
        Path('krill.csv').write_bytes(data)
        print('Verified BCO-DMO 949922 v1')
        raise SystemExit(0)

if Path('krill.csv').exists():
    check(Path('krill.csv').read_bytes())
for url in ['https://datadocs.bco-dmo.org/file/949922/1/949922_v1_ek80krill.csv',
            'https://datadocs.bco-dmo.org/file/949922/1/949922_v1_ek80krill.csv?download=1',
            'https://erddap.bco-dmo.org/erddap/files/bcodmo_dataset_949922_v1/949922_v1_ek80krill.csv']:
    check(read(url))
api = 'https://api.github.com/repos/zuizui0223/mina/actions/artifacts'
if os.getenv('GH_TOKEN'):
    for page in range(1,16):
        entries=json.loads(read(api+f'?per_page=100&page={page}',True) or b'{}').get('artifacts',[])
        for a in entries:
            if not any(k in a['name'].lower() for k in ['swarm','krill','acoustic']):
                continue
            print(a['name'],a['id'])
            if not a['expired'] and a['size_in_bytes']<30000000:
                data=read(api+'/'+str(a['id'])+'/zip',True)
                if zipfile.is_zipfile(io.BytesIO(data)):
                    with zipfile.ZipFile(io.BytesIO(data)) as z:
                        for name in z.namelist():
                            if name.endswith(('krill.csv','ek80krill.csv')):
                                check(z.read(name))
        if len(entries)<100: break
raise RuntimeError('Supply the original 949922_v1_ek80krill.csv as krill.csv')
