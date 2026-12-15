"""Independent arithmetic check for the principal Signy comparisons using permitted-level minima."""
from collections import defaultdict
from csv import DictReader
from pathlib import Path
from statistics import mean
import hashlib,json
r=Path(__file__).resolve().parent
def rows(f):
    with open(r/f,encoding='utf-8') as h:return list(DictReader(h))
qa=json.loads((r/'tables/verification.json').read_text())
for fn,sha in qa["input_sha256"].items():
    assert hashlib.sha256((r/'inputs'/fn).read_bytes()).hexdigest()==sha
curves=defaultdict(list)
for a in rows('inputs/cap_curve.csv'):
    if (a['site'],a['method'],float(a['scale']),a['scenario'])==('GOPT','annual_sd',1.,'ssp585'):
        curves[a['model']].append((float(a['cap_m']),100*float(a['loss'])))
assert len(curves)==13
def loss(c):
    return mean(min(v for z,v in curve if z<=min(100,c)) for curve in curves.values())
tags=rows('inputs/Signy_q95.csv')
sel=[('2011','Guard'),('2013','Guard'),('2013','Incubation')]
for kind in ['time_q95','dive_q95','time_excl_gt200','dive_excl_gt200']:
    d={a['comparison']:a for a in rows('tables/TableS13_Signy.csv') if a['definition']==kind}
    data=[(t['species'],t['season'],t['stage'],float(t['cap_time']),loss(float(t['cap_'+kind[:4]]))) for t in tags if 'excl' not in kind or float(t['cap_time'])<=200]
    def gap(g):return mean(t[-1] for t in g if t[0]=='CHPE')-mean(t[-1] for t in g if t[0]=='ADPE')
    def confirm(k,v,field='gap_pp'):
        assert abs(float(d[k][field])-v)<1e-8,(k,v)
    confirm('pooled',gap(data))
    confirm('season_2013',gap([t for t in data if t[1]=='2013']))
    vals=[]
    for key in sel:
        g=[t for t in data if t[1:3]==key and t[0]!='GEPE']
        lab='_'.join(key)
        confirm(lab,gap(g));vals.append(gap(g))
        omitted=[gap(g[:i]+g[i+1:]) for i in range(len(g))]
        confirm(lab,min(omitted),'omit_deployment_min')
        confirm(lab,max(omitted),'omit_deployment_max')
        if lab=='2013_Guard' and kind=='time_q95':
            assert [(t[0],round(t[3],2)) for t,z in zip(g,omitted) if z<0]==[('CHPE',35.07)]
    confirm('common_cells_equal',mean(vals))
    confirm('common_cells_year_equal',mean([vals[0],mean(vals[1:])]))
    confirm('2013_stage_equal',mean(vals[1:]))
print('Verified primary contrasts and omission ranges under all four depth definitions.')
