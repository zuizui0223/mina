import sys,csv,zipfile,hashlib,os,subprocess
from pathlib import Path
local=zipfile.ZipFile(sys.argv[1]) if len(sys.argv)>1 else None
for row in csv.DictReader(open('archives.csv')):
 name=row['filename']
 if local:
  data=local.read(name)
 else:
  url='https://api.github.com/repos/zuizui0223/mina/actions/artifacts/'+row['artifact_id']+'/zip'
  p=subprocess.run(['curl','-fsSL','--retry','3','--max-time','180','-H','Authorization: Bearer '+os.environ['GH_TOKEN'],url],stdout=subprocess.PIPE)
  if p.returncode:raise RuntimeError('Unavailable archive '+name)
  data=p.stdout
 assert len(data)==int(row['bytes']) and hashlib.sha256(data).hexdigest()==row['sha256'],name
 Path(name).write_bytes(data)
 print('Verified',name)
