"""V35 exact-date multispecies nest-count support audit using frozen MAPPPD v5 bytes."""
import csv, json, hashlib, zipfile, io, sys, math, datetime
from pathlib import Path
from collections import defaultdict, Counter
from itertools import combinations
from pyproj import Transformer
raw,frame,out=map(Path,sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
pins={'release.json':'8f676f6498b1bc79708a67fb05d4ac8ee73249444e85402af87f6a3c64280a65','sites.csv':'36059537701069c934227148d32296368943b978b988fb415e07873e48c5ae34','p1.csv':'cd751e43ab61d57a6e7d3c7e918d673cf699392ac4bfccd546d29b99ea62f075','p2.csv':'c2b054fb687d13eb93e67d48a2b492cd47c94ccdef75b562680b770ad6be18f3'}
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
for p,h in pins.items(): assert digest(raw/p)==h,p
assert digest(frame)=='13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060'
def rows(p): return list(csv.DictReader(io.StringIO(p.read_text(encoding='utf-8-sig'))))
def write(p, rr, fields=None):
    with (out/p).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rr[0]));w.writeheader();w.writerows(rr)
sites={r['site_id']:r for r in rows(raw/'sites.csv')}
allr=rows(raw/'p1.csv')+rows(raw/'p2.csv')
assert len(sites)==729 and len(allr)==len({r['id'] for r in allr})==5487
assert json.loads((raw/'release.json').read_text())['version']=='5.0'
with zipfile.ZipFile(frame) as z:
    assert z.testzip() is None
    def zr(p):return list(csv.DictReader(io.StringIO(z.read(p).decode('utf-8-sig'))))
    support={int(r['tile']):r['block'] for r in zr('opportunity_tiles.csv') if r['band_km']=='5'}
    known=zr('site_tiles.csv')
assert len(support)==1722
proj=Transformer.from_crs(4326,3031,always_xy=True)
def gettile(s):
    lat,lon=float(s['latitude']),float(s['longitude'])
    if lat>-60:return None
    x,y=proj.transform(lon,lat); col=math.floor((x+3500000)/10000);row=math.floor((3500000-y)/10000)
    return row*700+col if 0<=col<700 and 0<=row<700 else None
tile={sid:gettile(s) for sid,s in sites.items()}
assert all(tile[r['site_id']]==int(r['tile']) for r in known)
sp=['ADPE','CHPE','GEPE']
reasons=Counter(); groups=defaultdict(list); loose=defaultdict(list)
def valid(r):
    try:
        x=float(r['count'].replace(',',''))
        if not math.isfinite(x) or x<0 or not x.is_integer():return None
        return int(x) if (x==0 and r['presence']=='0') or (x>0 and r['presence']=='1') else None
    except (ValueError,TypeError):return None
def exactdate(r):
    try:
        d=datetime.date.fromisoformat(r['date'])
        if str(d.year)!=str(r['year']) or int(r['month'])!=d.month or int(r['day'])!=d.day:return None
        if d.month not in (11,12,1,2,3) or d.year-(d.month<=3)!=int(r['season']):return None
        return d.isoformat()
    except (TypeError,ValueError):return None
for r in allr:
    if r['species_id'] not in sp or r['type']!='nests':continue
    reasons['target_nest_rows']+=1
    if tile.get(r['site_id']) not in support:reasons['outside_frame']+=1;continue
    if not 1995<=int(r['season'])<=2025:reasons['outside_period']+=1;continue
    if r['vantage']!='ground':reasons['not_ground']+=1;continue
    if not r['citekey'].strip():reasons['missing_citation']+=1;continue
    k=(r['site_id'],int(r['season']),r['citekey'])
    loose[k].append(r)
    d=exactdate(r)
    if d is None:reasons['incomplete_or_inconsistent_date']+=1;continue
    groups[(r['site_id'],int(r['season']),d,r['citekey'])].append(r)
    reasons['dated_ground_rows']+=1
def events(grouped,strict):
    rr=[]
    for k,rs in sorted(grouped.items()):
        sid,y=k[:2];date,cite=(k[2],k[3]) if strict else ('',k[2])
        by=defaultdict(list)
        for r in rs:by[r['species_id']].append(r)
        rec=dict(site_id=sid,season=y,date=date,citekey=cite,tile=tile[sid],block=support[tile[sid]],region=sites[sid]['region'])
        for s in sp:
            a=by[s];n=valid(a[0]) if len(a)==1 else None
            rec[s]=n;rec[s+'_id']=a[0]['id'] if n is not None else '';rec[s+'_accuracy']=a[0]['accuracy'] if n is not None else ''
        if sum(rec[s] is not None for s in sp)>=2:rr.append(rec)
    return rr
strict=events(groups,True);lo=events(loose,False)
write('strict_events.csv',strict);write('season_citation_events.csv',lo)
periods={'all_1995_2025':set(range(1995,2026)),'shared_2004_2018':set(range(2004,2011))|set(range(2013,2019)),'recent_2015_2025':set(range(2015,2026))}
outrows=[]
for name,rr in [('exact_date',strict),('season_citation',lo)]:
 for label,years in periods.items():
    for ss in [*combinations(sp,2),tuple(sp)]:
        v=[r for r in rr if r['season'] in years and all(r[s] is not None for s in ss) and sum(r[s] for s in ss)>0]
        b=defaultdict(set); sy=defaultdict(set); sb={}
        for r in v:b[r['block']].add(r['tile']);sy[r['site_id']].add(r['season']);sb[r['site_id']]=r['block']
        repeated=[s for s,ys in sy.items() if len(ys)>=3 and max(ys)-min(ys)>=4]
        outrows.append(dict(design=name,period=label,species='+'.join(ss),events=len(v),site_seasons=len({(r['site_id'],r['season']) for r in v}),sites=len(sy),tiles=len({r['tile'] for r in v}),blocks=len(b),informative_blocks=sum(len(x)>=2 for x in b.values()),repeated_sites=len(repeated),repeated_blocks=len({sb[s] for s in repeated}),sources=len({r['citekey'] for r in v}),zero_events=sum(any(r[s]==0 for s in ss) for r in v)))
write('support.csv',outrows)
(out/'qa.json').write_text(json.dumps(dict(source_sha256=pins,frame_sha256=digest(frame),source_records=len(allr),frame_tiles=len(support),original_site_assignment_checks=len(known),filters=reasons,exact_date_multi_species_events=len(strict),season_citation_multi_species_events=len(lo),note='No marine values or ecological coefficients opened in this support step.'),indent=2))
print(json.dumps(outrows,indent=2))
