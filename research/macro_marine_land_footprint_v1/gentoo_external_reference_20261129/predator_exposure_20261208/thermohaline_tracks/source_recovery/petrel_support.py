"""Independent reconstruction of frozen NPDC alive-complete support (no raw output)."""
import hashlib,zipfile,io,json,sys,base64,zlib,datetime as dt
from pathlib import Path
from collections import Counter
import numpy as np,pandas as pd
from docx import Document
from pyproj import Geod
from scipy.spatial import cKDTree
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/data'); O=Path(__file__).parent
G=Geod(ellps='WGS84'); R=6371.0088
ANCHOR=(-71-53/60,5+10/60)
MASK='eJztVkEOgjAQXOKBZ/QpPA0SHwY3jz4BjQePkngoxlosHGR32yAVbEzsHEhnutNZApR2XUREREQolG75ErSJv4P2tzxWzvNab88FlfMEMY7lcN1yT8WFA1tEAytoNtMFKmEJdMGC0DZFRhMuSC1hmjXmxm5O0RogjyrF5BqqhQhfyHF4RDL+KvALpBaFlYvcEfhpmW0nI3MAlLcA5CMcFMipVBmJZRgFBJUasMu6AiDhmrYy+1hhSRG/DNepqg7dxByUH/qsG6zfOe6+0dwgGWf+G5vOKc0IY5uwnJik7IwJOT0Qgn/X+ASl3DUadSdcxvEHcnqNcN4XoZ9Rh2ep'
sha=lambda b:hashlib.sha256(b).hexdigest()
common=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(MASK)),np.uint8))[:34135].astype(bool)
assert common.sum()==33711 and sha(common.tobytes())=='9f6c0b291ad4bfa823e172a940c9b3cf8b431ecc8a3b8c322935cd31d7087d13'
def xyz(lat,lon):
 a,b=np.deg2rad(np.asarray(lat,float)),np.deg2rad(np.asarray(lon,float));return np.stack([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)],axis=-1)
def dist(anchor,lat,lon):
 return G.inv(np.full(len(lat),anchor[1]),np.full(len(lat),anchor[0]),np.asarray(lon,float),np.asarray(lat,float))[2]/1000
def load():
 p=ROOT/'track_npdc.zip';assert sha(p.read_bytes())=='d3952f4d721a081b94d56b4dacd5b579437fadda409884752c98ae14bd66ef6d'
 with zipfile.ZipFile(p) as z:
  for rec in json.loads(z.read('receipt.json')):assert sha(z.read(rec['file']))==rec['sha256']
  doc=Document(io.BytesIO(z.read('FEtarrouxST2.docx')));m=pd.DataFrame([[c.text for c in r.cells] for r in doc.tables[0].rows[1:]],columns=[c.text for c in doc.tables[0].rows[0].cells]);d=pd.read_csv(z.open('Dataset_Tarroux_et_al_2020_FuncEcol.csv'),sep=';',dtype={'birdID':str,'track':str})
 d['t']=pd.to_datetime(d.timestamp,utc=True);d['season']=d.t.dt.year-(d.t.dt.month<7).astype(int)
 def date(x,y):
  u=dt.datetime.strptime(x,'%d%b');yr=y if u.month>=7 else y+1;return pd.Timestamp(dt.datetime(yr,u.month,u.day),tz='UTC')
 m['season']=m.Season.astype(str).str[:2].astype(int)+2000
 m['start']=[date(s.split('-')[0].strip(),y) for s,y in zip(m['Start - End'],m.season)];m['end']=[date(s.split('-')[1].strip(),y) for s,y in zip(m['Start - End'],m.season)]
 used=set();keep=[];audit=Counter()
 for (bird,track),x in d.groupby(['birdID','track']):
  assert x.season.nunique()==1
  k=m[(m['Bird ID']==bird)&(m.season==x.season.iloc[0])&((m.start-x.t.min().normalize()).abs()<=pd.Timedelta(days=2))&((m.end-x.t.max().normalize()).abs()<=pd.Timedelta(days=2))]
  assert len(k)==1,(bird,track,len(k));i=k.index[0];assert i not in used;used.add(i)
  r=k.iloc[0];audit['matched_tracks']+=1
  if r['Nest fate at departure']=='alive' and r.Complete=='Yes':
   audit['alive_complete_tracks']+=1;keep.append(x)
 assert len(used)==133 and audit['alive_complete_tracks']==87
 d=pd.concat(keep,ignore_index=True)
 d=d[d.hmmState.isin([2,3])&d.t.dt.month.isin([12,1,2])].copy();audit['DJF_foraging_like']=len(d);return d,audit

def support():
 d,audit=load()
 p=ROOT/'original_surface_geometry.zip';assert sha(p.read_bytes())=='8d92c9a1a63f979853906767124fc18663396afbc9de963fc0805f7cae7d20fc'
 with zipfile.ZipFile(p) as z:
  with np.load(io.BytesIO(z.read('offshore_fields.npz')),allow_pickle=False) as f:old={k:f[k] for k in ('sample_id','lat','lon')}
 r=dist(ANCHOR,old['lat'],old['lon']);ring=np.floor(r/100).astype(int);ring=np.minimum(ring,9)
 c=np.flatnonzero(common&(r>2)&(r<=1000));coords=xyz(old['lat'],old['lon']);tree=cKDTree(coords[common]);ids=np.flatnonzero(common)
 d['r']=dist(ANCHOR,d.lat,d.lon);d=d[(d.r>2)&(d.r<=1000)].copy();audit['in_domain']=len(d)
 d['ring']=np.minimum(np.floor(d.r/100).astype(int),9);d['month']=d.t.dt.month
 dd,j=tree.query(xyz(d.lat,d.lon),k=4);js=ids[j];delta=G.inv(np.repeat(d.lon.to_numpy(),4),np.repeat(d.lat.to_numpy(),4),old['lon'][js].ravel(),old['lat'][js].ravel())[2].reshape(-1,4)/1000
 ix=np.argmin(delta,axis=1);d['cell']=js[np.arange(len(d)),ix];d['match_distance']=delta[np.arange(len(d)),ix]
 nring=np.bincount(ring[c],minlength=10);d['matched']=(d.match_distance<=25)&(r[d.cell]>2)&(r[d.cell]<=1000)&(ring[d.cell]==d.ring)&(nring[d.ring]>=3)
 out=[]
 for (bird,season),x in d.groupby(['birdID','season']):
  if x.matched.sum()>=5 and x.matched.mean()>=.8:out.append(x[x.matched].copy())
 q=pd.concat(out,ignore_index=True);audit.update(retained_points=len(q),birds=q.birdID.nunique(),bird_seasons=q.groupby(['birdID','season']).ngroups,candidate_centres=len(c))
 print(dict(audit),flush=True)
 return q,c,ring,old,dict(audit)
if __name__=='__main__':support()
