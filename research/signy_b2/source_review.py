"""Source-only audit for Signy. Never fit dive outcomes."""
import csv,io,zipfile,re,json
from pathlib import Path
from collections import Counter
import copernicusmarine as cm
import urllib.request as u

def clocks():
    expected={r[0] for r in csv.reader(open("bio/sources.csv")) if r[0].startswith("SIC") and r[0].endswith(("_GPS.csv","_TDR.csv"))}
    counts=Counter()
    def check(f,kind):
        rows=csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig'))
        j=next(rows).index("DateTime")
        for row in rows:
            if not row: continue
            t=row[j].strip()
            typ='naive' if re.fullmatch(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(?:\.\d+)?",t) else 'zone' if re.search(r"(Z|UTC|GMT|[+-]\d\d:?\d\d)$",t,re.I) else 'other'
            counts[kind,typ]+=1
    with zipfile.ZipFile('raw/cgps.zip') as z:
        for k in z.namelist():
            if Path(k).name in expected and k.endswith('_GPS.csv'):
                with z.open(k) as f: check(f,'GPS')
                expected.remove(Path(k).name)
    for k in sorted(expected.copy()):
        if k.endswith('_TDR.csv'):
            with open(Path("raw/sic")/k,'rb') as f: check(f,'TDR')
            expected.remove(k)
    print("CLOCK_FORMAT",counts, "unmatched",len(expected),flush=True)
    assert not expected

def catalog():
    key='cmems_mod_glo_phy_my_0.083deg_P1D-m'
    meta=json.loads(cm.describe(dataset_id=key).model_dump_json())
    ds=next(x for p in meta['products'] for x in p['datasets'] if x['dataset_id']==key)
    for v in ds['versions']:
        print('CMEMS',key,v['label'],'mlotst' in json.dumps(v))
        for part in v['parts']:
            for srv in part['services']:
                print("SERVICE",srv.get('service_type'),str(srv.get('uri','')).split('?')[0][:200])
                for c in srv.get('coordinates',[]) or []:
                    if isinstance(c,dict) and c.get('coordinate_id')=='time':
                        print('TIME',str(c)[:230])
def gdex():
    dates=['20111231','20131231','20151231','20181231']
    root='https://tds.gdex.ucar.edu/thredds/'
    for dt in dates:
        y=dt[:4]
        cat=u.urlopen(root+'catalog/files/d010049/'+y+'/catalog.xml',timeout=60).read().decode()
        name=re.search('mercatorglorys12v1_gl12_mean_'+dt+r'_R\d{8}.nc',cat)[0]
        das=u.urlopen(root+'dodsC/files/d010049/'+y+'/'+name+'.das',timeout=60).read().decode()
        print('GDEX',name,das.split('time {')[1].split('}')[0].strip())
        for line in das.split('NC_GLOBAL {')[-1].splitlines():
            if re.search(r'source|history|version|conventions|202311|UTC|product|field_date|title',line,re.I): print(line[:300])
if __name__=='__main__':
    clocks()
    gdex()
    catalog()
