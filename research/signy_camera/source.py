"""Use publisher-pinned release 182572, or a byte-identical authorised copy."""
import hashlib,os,subprocess,tempfile
from pathlib import Path
files=[
 ('ChinstrapForagingDiveOutcomesVariables.csv',1555935,'1b3e9a5fde9c08fd691bef4ffdff94346bf2e0aee047dd3368fb5e4cafb5ccfe'),
 ('README_file.txt',1555936,'3c2b378ff3759e8e6ccb30030739a74bb5456a88e369b6b7cad2ab3cb1d307dc')]
def fetch():
    blocked=[]
    for name,num,sha in files:
        dest=Path(name)
        if not dest.exists():
            token=os.getenv('DRYAD_TOKEN')
            args=['curl','-fsSL','--max-time','90','--retry','2','--proto','=https','-w','%{http_code}']
            if token: args+=['-H','Authorization: Bearer '+token]
            with tempfile.TemporaryDirectory() as td:
                f=Path(td)/'input'
                r=subprocess.run(args+['-o',str(f),f'https://datadryad.org/api/v2/files/{num}/download'],capture_output=True,text=True)
                if r.stdout in ('401','403'):
                    print(name,r.stdout)
                    blocked.append(name)
                    continue
                r.check_returncode()
                data=f.read_bytes()
        else:data=dest.read_bytes()
        if hashlib.sha256(data).hexdigest()!=sha:raise ValueError('SHA-256 mismatch '+name)
        if not dest.exists():dest.write_bytes(data)
        print('Verified',name,sha)
    if blocked:
        msg='Dryad login required. No empirical result. Set DRYAD_TOKEN or supply verified release files.'
        if os.getenv('GITHUB_STEP_SUMMARY'):
            with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out:print(msg,file=out)
        raise SystemExit(msg)
if __name__=='__main__':fetch()
