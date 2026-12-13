"""Recovery gate for the exact Figure 3 tracking inputs. No raw locations in outputs."""
import sys,json,hashlib,zipfile,importlib.util,subprocess
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[2]/'ecological_connection'/'gps_sic_truncation.py'
spec=importlib.util.spec_from_file_location('original_gps_reader',OLD)
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
BAS={'ADPE':'55b4d36f-c5e1-4d64-bb14-0b832dcd4b88','CHPE':'8f8ccba5-01af-4b00-8a3b-c3c85b24bf92','GEPE':'9cb04ca6-f88f-4368-b715-45ff73ff81eb'}
RAATD_URL='https://zenodo.org/records/3722948/files/SCAR_EGBAMM_RAATD-filtered-noTMB.zip?download=1'
RAATD_MD5='168e5b9b5c4ed20bb84dd00145acb0a5'
def digest(p,alg='sha256'):
    h=hashlib.new(alg)
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4<<20),b''):h.update(b)
    return h.hexdigest()
def fetch(url,p,limit):
    subprocess.run(['curl','-fLSs','--retry','1','--connect-timeout','30','--max-time',str(limit),url,'-o',str(p)],check=True)
def roster(records):
    groups=Counter((s,sp,site,stage) for s,sp,site,stage,yr,dep,anchor,kind,d in records)
    return [{'source':s,'species':sp,'site':site,'stage':stage,'histories':n} for (s,sp,site,stage),n in sorted(groups.items())]
def main():
    group=sys.argv[1]; assert group in ('bas','raatd')
    work=Path(sys.argv[2]); out=Path(sys.argv[3]);work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    report={'group':group,'status':'SOURCE_HOLD','original_reader_sha256':digest(OLD),'files':[],'climate_outcomes_calculated':False}
    try:
        if group=='bas':
            for sp,entry in BAS.items():
                p=work/(sp+'.zip');u='https://ramadda.data.bas.ac.uk/repository/entry/show?entryid='+entry+'&output=zip.tree'
                rec={'source':u,'species':sp,'expected_sha256':g.EXPECTED[sp][1]};report['files'].append(rec)
                try:
                    if not p.exists():fetch(u,p,180)
                    rec.update(bytes=p.stat().st_size,sha256=digest(p))
                    rec['exact_archive']=rec['sha256']==rec['expected_sha256']
                    with zipfile.ZipFile(p) as z:
                        assert z.testzip() is None
                        rec['csv_members']=sum(n.lower().endswith('.csv') for n in z.namelist())
                    rec['status']='EXACT' if rec['exact_archive'] else 'HASH_MISMATCH'
                except Exception as e:rec.update(status='ERROR',error=repr(e))
            assert all(r.get('exact_archive') for r in report['files']),'BAS archive pin mismatch or retrieval failure; no cohort computed'
            records,audit=g.read_bas(work)
        else:
            p=work/'raatd.zip'
            if not p.exists():fetch(RAATD_URL,p,600)
            report['archive']={'url':RAATD_URL,'bytes':p.stat().st_size,'md5':digest(p,'md5'),'sha256':digest(p)}
            assert report['archive']['md5']==RAATD_MD5,'RAATD whole archive pin mismatch'
            with zipfile.ZipFile(p) as z:
                for name,pin in g.RAATD.items():
                    n=[n for n in z.namelist() if Path(n).name==name];assert len(n)==1,(name,len(n))
                    b=z.read(n[0]); h=hashlib.sha256(b).hexdigest()
                    report['files'].append({'member':name,'bytes':len(b),'sha256':h,'expected_sha256':pin,'exact':h==pin})
                    assert h==pin,('RAATD member pin mismatch',name)
                    (work/name).write_bytes(b)
            records,audit=g.read_raatd(work)
        report.update(status='EXACT_SOURCE_READER_PASS',reader_audit=audit,eligible_histories=len(records),hourly_away_fixes=sum(len(r[-1]) for r in records),roster=roster(records))
    except Exception as e:
        report['error']=repr(e)
    (out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    if report['status']!='EXACT_SOURCE_READER_PASS':sys.exit(1)
if __name__=='__main__':main()
