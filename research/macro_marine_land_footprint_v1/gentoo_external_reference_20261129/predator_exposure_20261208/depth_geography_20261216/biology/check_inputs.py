from tracks import *
import hashlib
def digest(b):return hashlib.sha256(b).hexdigest()
lines=[]
for pre in ['','c','g']:
 g=zipfile.ZipFile('raw/'+pre+'gps.zip')
 t=zipfile.ZipFile('raw/'+pre+'tdr.zip' if pre!='c' else 'raw/cvalid.zip')
 G,T=files(g),files(t)
 for key in sorted(G.keys()&T.keys()):
  for z,k in [(g,G[key]),(t,T[key])]:
   lines.append([Path(k).name,digest(z.read(k))])
 print(pre,len(G.keys()&T.keys()))
 for k in g.namelist():
  if 'metadata' in k.lower():lines.append([Path(k).name,digest(g.read(k))])
for pre in ['penguin_GLORYS','signy_pol']:
 f=next(Path('raw').glob(pre+'*.zip'));lines.append([f.name,digest(f.read_bytes())])
pd.DataFrame(lines,columns=['source','sha256']).to_csv('bio/sources.csv',index=False)
