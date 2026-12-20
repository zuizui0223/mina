"""Compare 109 selected GDEX fields against the CMEMS native 202311 service."""
import csv,hashlib,re,time,io,requests,h5py
from pathlib import Path
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from datetime import date
native='https://s3.waw3-1.cloudferro.com/mdl-native-14/native/GLOBAL_MULTIYEAR_PHY_001_030/cmems_mod_glo_phy_my_0.083deg_P1D-m_202311/'
root='https://tds.gdex.ucar.edu/thredds/dodsC/files/d010049/'
sha=lambda b:hashlib.sha256(b).hexdigest()
class Remote(io.RawIOBase):
    def __init__(self,url):
        self.url=url
        self.pos=0
        self.cache={}
        self.step=131072
        self.session=requests.Session()
        self.chunk(0)
    def chunk(self,i):
        if i not in self.cache:
            a=i*self.step
            r=self.session.get(self.url,headers={'Range':f'bytes={a}-{a+self.step-1}'},timeout=55,stream=True)
            with r:
                r.raise_for_status()
                assert r.status_code==206 and r.headers['Content-Range'].startswith(f'bytes {a}-')
                self.size=int(r.headers['Content-Range'].split('/')[-1])
                self.cache[i]=r.content
                assert len(r.content)==min(self.step,self.size-a)
        return self.cache[i]
    def seek(self,off,whence=0):
        self.pos=[0,self.pos,self.size][whence]+off
        return self.pos
    def tell(self):return self.pos
    def readinto(self,b):
        n=min(len(b),self.size-self.pos)
        if n<=0:return 0
        a=self.pos
        self.pos+=n
        buf=b''.join(self.chunk(i) for i in range(a//self.step,(self.pos-1)//self.step+1))
        b[:n]=buf[a%self.step:a%self.step+n]
        return n
    def close(self):
        self.session.close()
        super().close()

def check(row):
    name=row['file']
    dt=name.split('_')[3]
    url=native+dt[:4]+'/'+dt[4:6]+'/'+name
    for attempt in range(3):
        try:
            with Remote(url) as f,h5py.File(f,'r') as h:
                m=h['mlotst']
                v=m[0,223:241,1596:1633]
                a={k:np.asarray(val).reshape(-1)[0] for k,val in m.attrs.items() if k in ['_FillValue','scale_factor','add_offset','valid_min','valid_max','units','standard_name']}
                ys=h['latitude'][223:241]
                xs=h['longitude'][1596:1633]
                t=h['time'][0]
                units=str(h['time'].attrs['units'])
                if dt=='20120106': print('NATIVE',name,a,units,t,m.chunks,flush=True)
            r=requests.get(root+dt[:4]+'/'+name+'.ascii?mlotst[0][223:240][1596:1632]',timeout=55)
            r.raise_for_status()
            assert sha(r.content)==row['ascii_sha256']
            s=r.content.decode()
            def axis(k):return np.fromstring(s.split('mlotst.'+k+'[')[1].splitlines()[1],sep=',')
            g=np.array([np.fromstring(line.split(',',1)[1],sep=',') for line in s.splitlines() if line.startswith('[0][')])
            assert v.shape==g.shape==(18,37)
            assert '1950-01-01 00:00:00' in units and t==axis('time').item()==(date.fromisoformat(dt)-date(1950,1,1)).days*24+12
            assert np.allclose(ys,axis('latitude'),rtol=0,atol=1e-5) and np.allclose(xs,axis('longitude'),rtol=0,atol=1e-5)
            assert 'ocean_mixed_layer_thickness_defined_by_sigma_theta' in str(a['standard_name'])
            assert a['units'] in (b'm','m')
            def mask(x):return (x==a['_FillValue'])|(x<a['valid_min'])|(x>a['valid_max'])
            good=~mask(v)
            assert np.array_equal(mask(g),mask(v)) and np.array_equal(g[good],v[good])
            diff=np.max(abs(g[good]*float(row['scale'])+float(row['offset'])-(v[good].astype(float)*float(a['scale_factor'])+float(a['add_offset']))))
            assert diff<0.001,diff
            return [name,'match',int(good.sum()),int((~good).sum()),float(diff),sha(v.astype('<i4').tobytes())]
        except Exception as e:
            if isinstance(e,AssertionError) or attempt==2:
                import traceback
                return [name,'error',type(e).__name__,traceback.extract_tb(e.__traceback__)[-1].lineno,str(e)[:140],'']
            time.sleep(3)
if __name__=='__main__':
    src=next(Path('.').rglob('gdex_manifest.csv'))
    assert sha(src.read_bytes())=='a4c73ed0ad45c164dec92d0c25b8e9a266b0dbea9dd0017ec9baf31e3ac924e3'
    rows=list(csv.DictReader(src.open()))
    assert len(rows)==109
    first=check(rows[0])
    print('FIRST',first,flush=True)
    assert first[1]=='match'
    with ProcessPoolExecutor(5) as pool:
        out=[first]+list(pool.map(check,rows[1:]))
    with open('comparison.csv','w') as f:
        w=csv.writer(f)
        w.writerow(['file','status','wet','masked','max_diff_m','native_packed_i32le_sha256'])
        w.writerows(out)
    bad=[x for x in out if x[1]!='match']
    print('MISMATCH',len(bad),bad[:4])
    assert not bad
    print('MATCH',len(out),sum(x[2] for x in out),sum(x[3] for x in out),max(x[4] for x in out),sha(Path('comparison.csv').read_bytes()))
