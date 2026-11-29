"""MAPPPD v5 Gentoo breeding-count validation cohorts, built without any climate values.

Run python bioval/counts/assemble.py; supply the original V25b and V31c artifacts
in inputs/ or the --frame and --future arguments. Requires numpy, pyproj.
"""
import argparse
import csv
from collections import Counter, defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import median
import urllib.request
import zipfile

from pyproj import Transformer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
M = 'https://www.penguinmap.com/api/v1/'
SOURCES = {
    'release.json': ('release/?format=json', '8f676f6498b1bc79708a67fb05d4ac8ee73249444e85402af87f6a3c64280a65'),
    'sites.csv': ('sites/?format=csv', '36059537701069c934227148d32296368943b978b988fb415e07873e48c5ae34'),
    'p1.csv': ('observations/?format=csv&page_size=5000&page=1', 'cd751e43ab61d57a6e7d3c7e918d673cf699392ac4bfccd546d29b99ea62f075'),
    'p2.csv': ('observations/?format=csv&page_size=5000&page=2', 'c2b054fb687d13eb93e67d48a2b492cd47c94ccdef75b562680b770ad6be18f3'),
}
# Strict latest period can be tested against old 2017-23 labels chronologically;
# earlier windows only validate a pre-2015 refit. Reference and target may share sites.
PERIODS = {'pre_1995_2014': (1995, 2014), 'post_2015_2025': (2015, 2025),
           'post_2015_2023': (2015, 2023), 'strict_post_2024_2025': (2024, 2025),
           'early_2005_2014': (2005, 2014), 'late_2015_2024': (2015, 2024),
           'early_2015_2019': (2015, 2019), 'late_2020_2025': (2020, 2025)}
PAIRS = [('1995-2014__2015-2025', 'pre_1995_2014', 'post_2015_2025'),
         ('2005-2014__2015-2024', 'early_2005_2014', 'late_2015_2024'),
         ('2015-2019__2020-2025', 'early_2015_2019', 'late_2020_2025'),
         ('1995-2014__2024-2025', 'pre_1995_2014', 'strict_post_2024_2025')]


def raw(name):
    url, pin = SOURCES[name]
    path = HERE / 'raw' / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with urllib.request.urlopen(M + url, timeout=60) as r:
            path.write_bytes(r.read())
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == pin
    return data


def csvbytes(b):
    return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))


def read_zip(path, name):
    with zipfile.ZipFile(path) as archive:
        return csvbytes(archive.read(name))


def write(name, rows):
    assert rows
    with (HERE / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0]); writer.writeheader(); writer.writerows(rows)


def valid_count(r):
    try:
        v = float(r['count'].replace(',', ''))
    except ValueError:
        return None
    if not math.isfinite(v) or v < 0 or not v.is_integer():
        return None
    # Require numeric zero backed by the absence flag or positive by presence.
    return int(v) if (v == 0 and r['presence'] == '0') or (v > 0 and r['presence'] == '1') else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frame', type=Path, default=ROOT / 'inputs/frame.zip')
    ap.add_argument('--future', type=Path, default=ROOT / 'inputs/future.zip')
    args = ap.parse_args()
    release = json.loads(raw('release.json'))
    assert release['version'] == '5.0'
    sites = {r['site_id']: r for r in csvbytes(raw('sites.csv'))}
    both = csvbytes(raw('p1.csv')) + csvbytes(raw('p2.csv'))
    assert len(sites) == 729 and len({r['id'] for r in both}) == len(both) == 5487
    known = read_zip(args.frame, 'site_tiles.csv')
    grid = {}
    # Read only the support key and block; no observed or future climates used.
    for row in read_zip(args.future, 'primary_tile_scenarios.csv'):
        t = int(row['tile'])
        if t in grid: assert grid[t] == row['block']
        grid[t] = row['block']
    assert len(grid) == 1401 and len(set(grid.values())) == 56
    proj = Transformer.from_crs(4326,3031,always_xy=True)
    tiles = {}
    for sid,s in sites.items():
        if float(s['latitude']) > -60:
            continue
        x,y = proj.transform(float(s['longitude']), float(s['latitude']))
        col = math.floor((x+3500000)/10000); row = math.floor((3500000-y)/10000)
        if 0 <= row < 700 and 0 <= col < 700:
            tiles[sid] = row*700+col
    assert all(tiles[r['site_id']] == int(r['tile']) for r in known)
    records = []
    for r in both:
        assert r['mapppd_version']=='5.0'
        if r['species_id']!='GEPE' or r['type']!='nests':
            continue
        sid = r['site_id']; t = tiles.get(sid)
        if t not in grid: continue
        value = valid_count(r)
        records.append(dict(site_id=sid,site_name=sites[sid]['site_name'],tile=t,
                            block=grid[t],region=sites[sid]['region'],season=int(r['season']),
                            observation_id=r['id'],count=r['count'],presence=r['presence'],
                            valid_nest_count='' if value is None else value,
                            vantage=r['vantage'],accuracy=r['accuracy'],citekey=r['citekey'],
                            observation_year=r['year'],date=r['date'],month=r['month'],day=r['day']))
    write('gepe_frame_nest_records.csv', records)
    allg=defaultdict(list); rawv=defaultdict(list); rawg=defaultdict(list)
    for r in records:
        key=(r['site_id'],r['season'])
        rawv[key].append(r)
        if r['vantage']=='ground':
            rawg[key].append(r)
            if r['valid_nest_count']!='': allg[key].append(r)
    # Any duplicate ground observation, even a blank count, is ambiguous. A
    # non-ground observation from the same site/season is not added to a count.
    annual=[v[0] for k,v in allg.items() if len(rawg[k])==1 and v[0]['citekey'].strip()]
    write('unique_ground_site_seasons.csv', annual)
    baseline = []
    for name,(start,stop) in PERIODS.items():
        for (sid,year),rs in rawv.items():
            if start<=year<=stop:
                good=[r for r in rs if r['valid_nest_count']!='' and r['valid_nest_count']>0]
                # Reproduce V25's positive unique rule per site/species/season.
                legacy=[r for r in rs if r['presence']=='1' and r['count'].strip() and
                        r['valid_nest_count']!='']
                if good:
                    r=good[0];baseline.append(dict(period=name,site_id=sid,season=year,
                        tile=r['tile'],block=r['block'],region=r['region'],
                        unique_positive_source=int(len(legacy)==1)))
    write('positive_reference_seasons.csv', baseline)
    write('training_reference_pre2015.csv',
          [{k:r[k] for k in ('site_id','tile','block','season')}
           for r in baseline if r['period']=='pre_1995_2014' and r['unique_positive_source']==1])
    audits={}
    for name,(start,stop) in PERIODS.items():
        orig=[r for r in records if start<=r['season']<=stop]
        obs=[r for r in annual if start<=r['season']<=stop]
        zeros=[r for r in orig if r['valid_nest_count']==0]
        pos=[r for r in orig if r['valid_nest_count']!='' and r['valid_nest_count']>0]
        audits[name]=dict(original_nest_rows=len(orig),all_positive_sites=len({r['site_id'] for r in pos}),
             all_positive_tiles=len({r['tile'] for r in pos}),all_positive_blocks=len({r['block'] for r in pos}),
             explicit_zero_rows=len(zeros),explicit_zero_tiles=len({r['tile'] for r in zeros}),
             explicit_zero_records=[(r['site_id'],r['season'],r['vantage'],r['citekey']) for r in zeros],
             missing_or_inconsistent_rows=sum(r['valid_nest_count']=='' for r in orig),
             vantage_counts=dict(Counter(r['vantage'] for r in orig)), eligible_ground_seasons=len(obs),
             eligible_ground_sites=len({r['site_id'] for r in obs}),eligible_ground_tiles=len({r['tile'] for r in obs}),
             eligible_ground_blocks=len({r['block'] for r in obs}),eligible_ground_zero_seasons=sum(r['valid_nest_count']==0 for r in obs))
    endpoints=[]; paired=[]; support={}
    for title,a,b in PAIRS:
        for cit in (False,True):
            d=defaultdict(lambda:[[],[]])
            for r in annual:
                key=(r['site_id'],r['citekey'] if cit else '')
                for j,which in enumerate([a,b]):
                    lo,hi=PERIODS[which]
                    if lo<=r['season']<=hi: d[key][j].append(r)
            for least in (1,2):
                bt=defaultdict(list)
                for (sid,c),p in sorted(d.items()):
                    if min(map(len,p))<least:continue
                    if cit:
                        # Pick best-supported shared citekey by season counts only:
                        # maximize smaller window, then total, then lexical key.
                        candidates=[(min(map(len,v)),sum(map(len,v)),k[1]) for k,v in d.items()
                                    if k[0]==sid and min(map(len,v))>=least]
                        chosen=sorted(candidates,key=lambda x:(-x[0],-x[1],x[2]))[0][2]
                        if c != chosen: continue
                    r=p[0][0]
                    rec=dict(comparison=title,matched_citation=int(cit),minimum_per_window=least,
                             site_id=sid,tile=r['tile'],block=r['block'],region=r['region'],matched_key=c,
                             n_early=len(p[0]),n_late=len(p[1]),
                             seasons_early='|'.join(str(x['season']) for x in sorted(p[0],key=lambda x:x['season'])),
                             seasons_late='|'.join(str(x['season']) for x in sorted(p[1],key=lambda x:x['season'])),
                             median_early=median(x['valid_nest_count'] for x in p[0]),
                             median_late=median(x['valid_nest_count'] for x in p[1]))
                    paired.append(rec);bt[r['tile']].append(rec)
                key=f'{title}_citation{int(cit)}_min{least}'
                support[key]=dict(sites=sum(map(len,bt.values())),tiles=len(bt),
                                  blocks=len({v[0]['block'] for v in bt.values()}),
                                  regions=len({v[0]['region'] for v in bt.values()}))
                for t,v in sorted(bt.items()):
                    n0=sum(x['median_early'] for x in v);n1=sum(x['median_late'] for x in v)
                    endpoints.append(dict(comparison=title,matched_citation=int(cit),
                        minimum_per_window=least,tile=t,block=v[0]['block'],
                        roster='|'.join(sorted(x['site_id'] for x in v)),n_sites=len(v),
                        count_index_early=n0,count_index_late=n1,
                        change_log1p=math.log1p(n1)-math.log1p(n0)))
    write('paired_sites.csv',paired);write('paired_tiles.csv',endpoints)
    out={'release':release,'pins':SOURCES,'fixed_tiles':len(grid),'fixed_blocks':len(set(grid.values())),
         'compared_original_tile_assignments':len(known),'all_gepe_nest_rows':sum(r['type']=='nests' and r['species_id']=='GEPE' for r in both),
         'gepe_frame_nest_rows':len(records),'periods':audits,'paired_support':support}
    (HERE/'support.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':
    main()
