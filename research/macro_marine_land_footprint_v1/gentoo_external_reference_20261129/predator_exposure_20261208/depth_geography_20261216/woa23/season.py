import subprocess, pathlib, gzip,concurrent.futures,itertools,sys,hashlib,time
D=pathlib.Path('dat');D.mkdir(exist_ok=True)
def get(task):
 v,p,m,field=task
 name=f'woa23_{p}_{v[0]}{m}{field}04.csv.gz'
 url=f'https://www.ncei.noaa.gov/data/oceans/woa/WOA23/DATA/{v}/csv/{p}/0.25/{name}'
 f=D/name
 if f.exists():return
 tmp=f.with_suffix('.part')
 for i in range(2):
  r=subprocess.run(['curl','-sfL','--max-time','420','--retry','1','-o',str(tmp),url])
  if r.returncode==0:
   try:
    with gzip.open(tmp) as s:
     head=s.readline();assert head.startswith(b'#')
     while s.read(1048576):pass
    tmp.rename(f);print(name,f.stat().st_size,flush=True);return
   except Exception as e:print(name,str(e),flush=True)
 print('FAILED',name,r.returncode,flush=True)
tasks=list(itertools.product(['temperature','salinity'],['95A4','A5B4','B5C2'],['13'],sys.argv[1:] or ['an','dd','mn']))
with concurrent.futures.ThreadPoolExecutor(6) as pool:list(pool.map(get,tasks))
