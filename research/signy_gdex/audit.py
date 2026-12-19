"""Conditional coverage only. No pressure outcomes are passed into the ocean join."""
from datetime import date,timedelta
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib, re, time, csv
import urllib.request as u
import numpy as np
from model import match
from coverage_check import pairs,summary

root='https://tds.gdex.ucar.edu/thredds/'
epoch=date(1970,1,1)
def get(url):
    for n in range(4):
        try:
            with u.urlopen(url,timeout=55) as response:
                return response.read(800000).decode()
        except OSError:
            if n==3: raise
            time.sleep(3*(n+1))
def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()

def fetch(item):
    day,name=item
    dt=epoch+timedelta(days=day)
    base=root+'dodsC/files/d010049/'+str(dt.year)+'/'+name
    attrs=get(base+'.das')
    assert 'MERCATOR GLORYS12V1' in attrs and 'field_date "'+str(dt) in attrs
    assert 'hours since 1950-01-01' in attrs
    var=attrs.split('mlotst {')[1].split('}')[0]
    assert 'ocean_mixed_layer_thickness_defined_by_sigma_theta' in var and 'units "m"' in var
    def attr(k):
        return float(re.search(r'\s'+k+r'\s+([^;]+);',var)[1])
    s=get(base+'.ascii?mlotst[0][223:240][1596:1632]')
    def axis(k):
        return np.fromstring(s.split('mlotst.'+k+'[')[1].splitlines()[1],sep=',')
    assert axis('time').item()==(dt-date(1950,1,1)).days*24+12
    ys,xs=axis('latitude'),axis('longitude')
    assert np.allclose(ys,np.arange(223,241)/12-80,rtol=0,atol=1e-5)
    assert np.allclose(xs,np.arange(1596,1633)/12-180,rtol=0,atol=1e-5)
    v=np.array([np.fromstring(line.split(',',1)[1],sep=',') for line in s.splitlines() if line.startswith('[0][')])
    assert v.shape==(18,37)
    v[(v==attr('_FillValue'))|(v<attr('valid_min'))|(v>attr('valid_max'))]=np.nan
    v=v*attr('scale_factor')+attr('add_offset')
    assert np.isfinite(v).any()
    return day,ys,xs,v.flatten(),[name,sha(attrs),sha(s),attr('scale_factor'),attr('add_offset')]

def main(raw):
    # No empirical slopes. Screen against only the public grid under the supplied-day convention.
    xy=[(s,t,loc) for s,t,loc,_ in raw]
    probe=fetch((int((date(2018,12,16)-epoch).days),'mercatorglorys12v1_gl12_mean_20181216_R20181219.nc'))
    ys,xs=probe[1:3]
    groups=[]
    for h,(s,t,loc) in enumerate(xy):
        i,j,ok=match(*loc.T,ys,xs)
        groups.append((h,s,pairs(t[ok],(i*len(xs)+j)[ok])))
    days=sorted({day for _,_,ps in groups for t,c in ps for day in [t-1,t]})
    names={}
    for year in sorted({(epoch+timedelta(days=t)).year for t in days}):
        cat=get(root+f'catalog/files/d010049/{year}/catalog.xml')
        for file in set(re.findall(r'mercatorglorys12v1_gl12_mean_\d{8}_R\d{8}\.nc',cat)):
            key=file.split('_')[3]
            assert key not in names
            names[key]=file
    requests=[(t,names[(epoch+timedelta(days=t)).strftime('%Y%m%d')]) for t in days]
    print('Public daily slices requested',len(days),flush=True)
    ocean={}
    with open('gdex_manifest.csv','w') as f, ThreadPoolExecutor(3) as pool:
        w=csv.writer(f)
        w.writerow(['file','das_sha256','ascii_sha256','scale','offset'])
        for t,y,x,v,m in pool.map(fetch,requests):
            assert np.array_equal(y,ys) and np.array_equal(x,xs)
            ocean[t]=v
            w.writerow(m)
    wet=[]
    transitions=set()
    for h,s,ps in groups:
        good=set()
        for t,c in ps:
            a,b=ocean[t-1][c],ocean[t][c]
            if np.isfinite([a,b]).all() and a>0 and b>0:
                good.add((t,c))
                if abs(b-a)>=2: transitions.add((t,c))
        wet.append((h,s,good))
    out=['Conditional GDEX coverage only, not a B estimate',
         str(len(ocean))+' verified daily subsets',str(summary(groups)),str(summary(wet)),
         'Distinct cell-day changes >=2 m: '+str(len(transitions))]
    for y in sorted({s for h,s,ps in wet}):
        out.append(str(y)+' '+str(summary([r for r in wet if r[1]==y])))
    print(*out,sep='\n')
    Path('gdex_counts.txt').write_text('\n'.join(out)+'\n')
    return ys,xs,ocean,wet
