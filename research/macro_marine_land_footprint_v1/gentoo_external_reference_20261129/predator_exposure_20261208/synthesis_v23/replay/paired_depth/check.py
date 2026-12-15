"""Independent verification using only Python standard library. Verify every breakpoint and the original pooled time sample results."""
import csv, json, hashlib
from pathlib import Path
from collections import defaultdict
from statistics import mean
R=Path(__file__).resolve().parent
I=R.parent/'signy'/'inputs'
O=R/'tables'
def records(f):
    with f.open(encoding='utf8') as h:return list(csv.DictReader(h))
def check(a,b):
    assert abs(float(a)-float(b))<1e-9,(a,b)
def write(rows,name):
    with (O/name).open('w',newline='') as f:
        v=csv.DictWriter(f,fieldnames=list(rows[0]))
        v.writeheader()
        v.writerows(rows)
def directions(seq):
    return [sum(x>1e-9 for x in seq),sum(abs(x)<=1e-9 for x in seq),sum(x< -1e-9 for x in seq)]
def setup(row):return row['site'],row['method'],float(row['scale'])
native=defaultdict(lambda:defaultdict(list))
tags=records(I/'Signy_q95.csv')
max_ref=max(float(a['ref_depth']) for a in records(I/'physical.csv'))
for a in records(I/'cap_curve.csv'):
    native[setup(a)][a['model'],a['scenario']].append((float(a['cap_m']),float(a['loss'])*100))
def losses(key,m,z):
    return [min(x for d,x in native[key][m,scenario] if d<=z) for scenario in ('ssp245','ssp585')]
def getm(key):return sorted(set(k[0] for k in native[key]))
def caps(code):
    v='cap_time' if code.startswith('time') else 'cap_dive'
    return [min(100,float(a[v])) for a in tags if 'excl' not in code or float(a['cap_time'])<=200]
rows=records(O/'curves.csv')
ver=0;groups=defaultdict(list)
for row in rows:
    key=setup(row);d=float(row['cap_m'])
    scores=[losses(key,m,d) for m in getm(key)]
    md=[x[0] for x in scores];hi=[x[1] for x in scores]
    dif=[h-b for b,h in scores]
    for v,vv in [('moderate_pct',mean(md)),('high_pct',mean(hi)),('delta_pp',mean(dif)),('omit_one_min_pp',(sum(dif)-max(dif))/12),('omit_one_max_pp',(sum(dif)-min(dif))/12)]:check(vv,row[v])
    for z,t in zip(directions(dif),('pos','tie','neg')):check(z,row[t])
    groups[key,row['definition']].append((d,mean(dif)))
    ver+=1
assert ver==1360
support=[]
for row in records(O/'bounds.csv'):
    key=setup(row);code=row['definition']
    zz=caps(code)
    bp=sorted({min(zz),100.}|{x for a in native[key].values() for x,_ in a if x>=min(zz)})
    points=groups[key,code]
    assert len(points)==len(bp)
    for d,(z,y) in zip(bp,points):
        assert d==z
    check(min(p for z,p in points),row['matched_min_pp'])
    check(max(p for z,p in points),row['matched_max_pp'])
    actual=[next(v for h,v in reversed(points) if h<=c) for c in zz]
    above=[p for c,p in zip(zz,actual) if c>=max_ref]
    check(min(actual),row['observed_min_pp']);check(max(actual),row['observed_max_pp'])
    support.append(dict(site=key[0],method=key[1],scale=key[2],definition=code,max_reference_m=max_ref,
          retained=len(above),removed=len(actual)-len(above),retained_observed_min_pp=min(above),retained_observed_max_pp=max(above)))
write(support,'reference_support.csv')
# Third source of the pooled and two 2013 stage scores, independently of the q95 implementation.
historical=defaultdict(dict)
for x in records(I/'species.csv'):
    label={'all':'pooled','2013_guard':'2013_Guard','2013_incubation':'2013_Incubation'}[x['cohort']]
    historical[setup(x),label,x['species'],x['model']][x['scenario']]=float(x['loss'])*100
n=0
for r in records(O/'paired_models.csv'):
    if r['definition']!='time_q95' or r['comparison']=='2011_Guard':continue
    prev=historical[setup(r),r['comparison'],r['species'],r['model']]
    check(prev['ssp245'],r['moderate_pct']);check(prev['ssp585'],r['high_pct'])
    check(prev['ssp585']-prev['ssp245'],r['delta_pp'])
    check(float(r['delta_full_pp'])+float(r['delta_extra_pp']),r['delta_pp']);n+=2
assert n==1872
# Share of the aggregate positive contrast accounted for by the largest signed component, and a check of reference depth coverage.
terms=[]
for site in ('GOPT','BISC'):
    key=(site,'annual_sd',1.)
    one=[(m,losses(key,m,100)) for m in getm(key)]
    ch={m:hi-lo for m,(lo,hi) in one}
    top=max(ch,key=ch.get)
    terms.append(dict(site=site,model=top,at100_pp=mean(ch.values()),model_pp=ch[top],share_of_signed_sum=ch[top]/sum(ch.values()),without_model_pp=mean([v for k,v in ch.items() if k!=top])))
write(terms,'full_depth_influence.csv')
# Pair the transfer and Signy by model to avoid interpreting gross geographic differences as replication.
p=defaultdict(dict)
for a in records(O/'paired_models.csv'):
    if a['comparison']=='pooled':
        p[a['method'],a['scale'],a['definition'],a['species'],a['model']][a['site']]=float(a['delta_extra_pp'])
j=defaultdict(list)
for k,x in p.items():
    j[k[:-1]].append(x['GOPT']-x['BISC'])
diffs=[]
for (method,scale,defn,sp),seq in sorted(j.items()):
    assert len(seq)==13
    pos,tie,neg=directions(seq)
    diffs.append(dict(method=method,scale=scale,definition=defn,species=sp,extra_Signy_minus_Biscoe_pp=mean(seq),positive=pos,tied=tie,negative=neg))
write(diffs,'paired_anchor_difference.csv')
print('Verified',ver,'breakpoints and',n,'previous species model scores.')
print(terms)
