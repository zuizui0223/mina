from pathlib import Path
import gzip,hashlib,sys
import pandas as pd,numpy as np
root=Path(__file__).resolve().parent
r=pd.read_csv(root/'roster.csv')
period=['95A4','A5B4','B5C2']
D=Path('dat')
def read(p,v,kind):
 name=f'woa23_{p}_{v}13{kind}04.csv.gz';f=D/name
 url='https://www.ncei.noaa.gov/data/oceans/woa/WOA23/DATA/'+('temperature' if v=='t' else 'salinity')+'/csv/'+p+'/0.25/'+name
 lines=[]
 with gzip.open(f,'rt') as z:
  title=next(z);dep=next(z)
  assert 'WINTER' in title and list(map(int,dep.split(':')[1].split(',')[:21]))==list(range(0,101,5))
  for line in z:
   if not line.startswith('-'):continue
   fields=line.split(',',23)
   y,x=map(float,fields[:2])
   if -76<y< -59 and (-72<x< -41 or 135<x<175):
    lines.append((y,x,*[float(k) if k.strip() else np.nan for k in fields[2:23]]))
 manifest.append([name,url,hashlib.sha256(f.read_bytes()).hexdigest(),title.strip(),len(lines)])
 out=pd.DataFrame(lines,columns=['lat','lon']+list(range(21))).set_index(['lat','lon'])
 assert out.index.is_unique and len(out)>0
 return out
manifest=[];frames={}
for p in period:
 for v in 'ts':
  for kind in ['an','dd','mn']:
   frames[p,v,kind]=read(p,v,kind)
idx=frames[period[0],'t','an'].index
for (p,v,k),df in frames.items():
 if k=='an':idx=idx.union(df.index)
def data(field):
 return np.array([[frames[p,v,field].reindex(idx).values for v in 'ts'] for p in period]).transpose(0,2,3,1)
A=data('an');N=np.nan_to_num(data('dd'))
assert np.nanmin(A[...,1])>0 and np.nanmax(A[...,1])<40 and np.nanmax(A[...,0])<15 and np.nanmin(A[...,0])>-4
assert (N>=0).all()
np.savez_compressed(root/'regional.npz',field=A,count=N,observed=data('mn'),xy=np.array(idx.tolist()))
pd.DataFrame(manifest,columns=['name','url','sha256','header','cells']).to_csv(root/'manifest.csv',index=False)
print(A.shape)
