"""Fetch BAS collections, then check each matched record and all three metadata tables."""
from pathlib import Path
import concurrent.futures as cf
import csv, hashlib, subprocess, sys, zipfile

collections = {
    'gps':'55b4d36f-c5e1-4d64-bb14-0b832dcd4b88',
    'tdr':'bf62d713-93e5-487f-acba-1ec2da35c7e1',
    'cgps':'8f8ccba5-01af-4b00-8a3b-c3c85b24bf92',
    'ggps':'9cb04ca6-f88f-4368-b715-45ff73ff81eb',
    'gtdr':'ff0cbcb7-bdad-4d03-bdf2-a54c54d67d9f',
}

def get(k):
    url = 'https://ramadda.data.bas.ac.uk/repository/entry/show?entryid='+collections[k]+'&output=zip.tree'
    print('Fetching BAS collection', k, flush=True)
    target = Path('raw', k+'.zip')
    subprocess.run(['curl','-fsSL','--connect-timeout','15','--speed-limit','1024',
                    '--speed-time','45','--retry','2','--max-time','240',url,'-o',str(target)],check=True)
    print('Received', k, target.stat().st_size, 'bytes', flush=True)

if '--collections' in sys.argv:
    with cf.ThreadPoolExecutor(3) as pool:
        list(pool.map(get,collections))
    sys.exit(0)
if '--offline' not in sys.argv:
    raise SystemExit('Specify --collections or --offline')

expected = dict(list(csv.reader(open('bio/sources.csv')))[1:])
seen = set()
def check(name,data):
    assert name not in seen and hashlib.sha256(data).hexdigest()==expected[name],name
    seen.add(name)

for k in collections:
    with zipfile.ZipFile('raw/'+k+'.zip') as z:
        for member in z.namelist():
            name = Path(member).name
            if name in expected and not (k.endswith('tdr') and 'metadata' in name):
                check(name,z.read(member))
for file in Path('raw/sic').glob('SIC*.csv'):
    check(file.name,file.read_bytes())
assert len(expected)==325 and seen==set(expected), sorted(set(expected)-seen)[:5]
print(len(seen),'verified BAS records and metadata')
