"""Verify official experiment-level DOI records against the frozen 27-model roster.

No DOI is guessed or substituted. DataCite metadata are used for full creator lists
only if the registered title is the exact experiment title in the WCRP table.
No climate or animal data downloaded. No DOI deposition.
"""
import csv,hashlib,json,re,sys,urllib.request,urllib.error,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from collections import Counter
P=Path(__file__).resolve().parent
O=Path(sys.argv[1]) if len(sys.argv)>1 else P/'citation_output';O.mkdir(parents=True,exist_ok=True)
URL='https://raw.githubusercontent.com/WCRP-CMIP/CMIP6_CVs/main/docs/CMIP6_source_id_experiment_citation.html'
BLOB='0837a7ff759131386eab55501c2befdb84416331'
CV='6.2.60.0'
def get(u):
    for i in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'CMIP6-citation-audit/1.0','Accept':'application/json, text/html, */*'}),timeout=12) as f:
                return f.read(5000001)
        except Exception:
            if i:raise
            time.sleep(1)
def readcsv(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def writecsv(p,rows):
    assert rows
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
class CitationTable(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.rows=[];self.row=None;self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=='tr':self.row=[]
        if tag=='td' and self.row is not None:self.cell=[]
    def handle_data(self,data):
        if self.cell is not None:self.cell.append(data)
    def handle_endtag(self,tag):
        if tag=='td' and self.cell is not None:
            self.row.append(''.join(self.cell).strip());self.cell=None
        elif tag=='tr' and self.row is not None:
            if len(self.row)==7:self.rows.append(self.row)
            self.row=None
rows=readcsv(P/'TableS7_CMIP6_experiment_citations.csv')
assert len(rows)==81 and len({r['experiment_doi'] for r in rows})==81
assert len({r['source_id'] for r in rows})==27 and all(r['official_license']=='CC BY 4.0' for r in rows)
assert sum(int(r['surface_stores']) for r in rows)==243 and sum(int(r['depth_stores']) for r in rows)==78
assert all(r['cv_version']==CV and r['cv_git_blob_sha']==BLOB for r in rows)
table_qa={'expected_git_blob':BLOB,'url':URL,'status':'NOT_FETCHED'}
try:
    html=get(URL);assert len(html)<5000001
    h=hashlib.sha1(b'blob '+str(len(html)).encode()+b'\0'+html).hexdigest()
    table_qa.update(actual_git_blob=h,sha256=hashlib.sha256(html).hexdigest())
    assert h==BLOB,'upstream table changed: use archived exact snapshot, not latest silently'
    t=CitationTable();t.feed(html.decode('utf-8'))
    for r in rows:
        a=[x for x in t.rows if tuple(x[:4])==tuple(r[k] for k in ('source_id','institution_id','activity_id','experiment_id'))]
        assert len(a)==1
        assert a[0][4:]==[r['official_citation'],r['official_license'],r['experiment_doi']]
    table_qa.update(status='EXACT_TABLE_REPLAY',table_rows=len(t.rows),matched_rows=len(rows))
except Exception as e:table_qa.update(status='UPSTREAM_REPLAY_HOLD',error=repr(e))
# Exact registered title variants observed in the first audit (run 49069162489).
# DOI identity and the four exact WCRP keys remain mandatory; no fuzzy matching.
TITLE_VARIANTS={
    "2948": "BCC BCC-CSM2MR model output prepared for CMIP6 CMIP historical",
    "3030": "BCC BCC-CSM2MR model output prepared for CMIP6 ScenarioMIP ssp245",
    "3050": "BCC BCC-CSM2MR model output prepared for CMIP6 ScenarioMIP ssp585",
    "4066": "CMIP6 simulations of the CNRM-CERFACS based on CNRM-CM6-1 model for CMIP experiment historical",
    "6113": "MOHC UKESM1.0-LL model output prepared for CMIP6 CMIP historical",
    "6339": "MOHC UKESM1.0-LL model output prepared for CMIP6 ScenarioMIP ssp245",
    "6405": "MOHC UKESM1.0-LL model output prepared for CMIP6 ScenarioMIP ssp585",
    "6595": "MPI-M MPI-ESM1.2-LR model output prepared for CMIP6 CMIP historical",
    "6693": "MPI-M MPI-ESM1.2-LR model output prepared for CMIP6 ScenarioMIP ssp245",
    "6705": "MPI-M MPI-ESM1.2-LR model output prepared for CMIP6 ScenarioMIP ssp585",
    "6842": "MRI MRI-ESM2.0 model output prepared for CMIP6 CMIP historical",
    "6910": "MRI MRI-ESM2.0 model output prepared for CMIP6 ScenarioMIP ssp245",
    "6929": "MRI MRI-ESM2.0 model output prepared for CMIP6 ScenarioMIP ssp585",
    "8594": "NOAA-GFDL GFDL-CM4 model output historical"
}
def norm(s):return re.sub(r'\s+',' ',s).strip().casefold()
def resolve(r):
    doi=r['experiment_doi'].split('doi.org/',1)[1]
    expected=f"{r['institution_id']} {r['source_id']} model output prepared for CMIP6 {r['activity_id']} {r['experiment_id']}"
    q=dict(source_id=r['source_id'],institution_id=r['institution_id'],activity_id=r['activity_id'],experiment_id=r['experiment_id'],doi=doi,expected_title=expected,status='HOLD',registered_title='',creators='',year='',publisher='',resource_type='',registered_url='',error='')
    try:
        b=get('https://api.datacite.org/dois/'+doi)
        a=json.loads(b)['data']['attributes'];assert a['doi'].casefold()==doi.casefold()
        titles=[x['title'] for x in a['titles']]
        q['registered_title']=titles[0]
        exact=any(norm(t)==norm(expected) for t in titles)
        variant=TITLE_VARIANTS.get(doi.split('.')[-1])
        assert exact or (variant is not None and any(norm(t)==norm(variant) for t in titles)),('unreviewed title mismatch',titles)
        if not exact:assert table_qa['status']=='EXACT_TABLE_REPLAY','Title variant requires exact official table replay'
        assert a['types']['resourceTypeGeneral']=='Dataset'
        names=[x['name'] for x in a['creators']];assert names and all(names)
        q.update(status='VERIFIED' if exact else 'VERIFIED_EXPLICIT_TITLE_VARIANT',creators='; '.join(names),year=a['publicationYear'],publisher=a['publisher'],resource_type=a['types']['resourceTypeGeneral'],registered_url=a.get('url',''))
        # Keep original registry attributes needed for verification, not unrelated API fields.
        raw={k:a.get(k) for k in ['doi','titles','creators','publicationYear','publisher','types','url','rightsList','version','updated']}
        (O/'registry').mkdir(exist_ok=True)
        (O/'registry'/(doi.split('.')[-1]+'.json')).write_text(json.dumps(raw,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    except Exception as e:q['error']=repr(e)
    return q
with ThreadPoolExecutor(max_workers=5) as ex:out=list(ex.map(resolve,rows))
writecsv(O/'CMIP6_registry_metadata.csv',out)
writecsv(O/'TableS7_CMIP6_experiment_citations.csv',rows)
refs=['# CMIP6 data references','',f'Official WCRP-CMIP controlled vocabulary v{CV}; 81 exact model/experiment identifiers. Exact input versions are in Table S6. Experiment DOIs are not file-level identifiers.','']
for r,q in zip(rows,out):
    if q['status'].startswith('VERIFIED'):refs.append(f"- {q['creators']} ({q['year']}). {q['registered_title']}. {q['publisher']}. https://doi.org/{q['doi']} [Data set; see Table S6 for the versions used].")
    else:refs.append('- '+r['official_citation']+' [Official CV citation; full registry metadata not verified in this run; see Table S6 for versions.]')
(O/'CMIP6_DATA_REFERENCES.md').write_text('\n'.join(refs)+'\n',encoding='utf-8')
qa={'official_citation_rows':len(rows),'models':27,'surface_stores':243,'depth_stores':78,'official_table_replay':table_qa,'registry_counts':dict(Counter(x['status'] for x in out)),'holds':[x for x in out if not x['status'].startswith('VERIFIED')]}
(O/'citation_qa.json').write_text(json.dumps(qa,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(qa,indent=2,ensure_ascii=False))
