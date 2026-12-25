"""Verify the core manuscript's article and data references against DOI registration metadata.
No original observations downloaded. No substitutions on lookup failure.
Retain raw bibliographic receipts and explicit holds; a DOI match alone does not verify a scientific claim or licence.
"""
import json,csv,sys,urllib.request,urllib.parse,hashlib,re,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
O=Path(sys.argv[1]);O.mkdir(parents=True,exist_ok=True)
ITEMS=[
('BritoMorales2020','10.1038/s41558-020-0773-5','article','Brito'),
('SantanaFalcon2022','10.1038/s41558-022-01476-5','article','Santana'),
('Gruenburg2025','10.1038/s41558-025-02300-6','article','Gruenburg'),
('Rizzi2026','10.1016/j.ecolind.2026.115018','article','Rizzi'),
('Ohlemuller2006','10.1111/j.1466-822X.2006.00245.x','article','Ohlem'),
('Williams2007','10.1890/070037','article','Williams'),
('Mesgaran2014','10.1111/ddi.12209','article','Mesgaran'),
('Mahony2017','10.1111/gcb.13645','article','Mahony'),
('Henson2017','10.1038/ncomms14682','article','Henson'),
('Lotterhos2021','10.1038/s41598-021-94872-4','article','Lotterhos'),
('Yegorova2025','10.1093/biosci/biaf031','article','Yegorova'),
('Krumhardt2026','10.1038/s41558-026-02561-9','article','Krumhardt'),
('Tarroux2020','10.1111/1365-2435.13632','article','Tarroux'),
('Clewlow2019','10.1111/1365-2656.12919','article','Clewlow'),
('PetrelNPDC','10.21334/npolar.2020.8a2f44d4','dataset',''),
('GPS_ADPE','10.5285/55b4d36f-c5e1-4d64-bb14-0b832dcd4b88','dataset',''),
('GPS_CHPE','10.5285/8f8ccba5-01af-4b00-8a3b-c3c85b24bf92','dataset',''),
('GPS_GEPE','10.5285/9cb04ca6-f88f-4368-b715-45ff73ff81eb','dataset',''),
('TDR_ADPE','10.5285/bf62d713-93e5-487f-acba-1ec2da35c7e1','dataset',''),
('TDR_CHPE','10.5285/da13e049-be2b-4345-bbdd-ab960cb24731','dataset',''),
('TDR_GEPE','10.5285/ff0cbcb7-bdad-4d03-bdf2-a54c54d67d9f','dataset',''),
('RAATD_original','10.4225/15/5afcadad6c130','dataset',''),
('RAATD_Zenodo','10.5281/zenodo.3722948','dataset',''),
('SCAR_coast','10.5285/dbaf29f5-c8dc-4e79-aeb1-1df316e951ec','dataset',''),
('SCAR_rock','10.5285/178ec50d-1ffb-42a4-a4a3-1145419da2bb','dataset',''),
('OSI_SAF','10.15770/EUM_SAF_OSI_0023','dataset',''),
]
def get(u):
 for i in range(2):
  try:
   with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'mina reference audit/1.0','Accept':'application/json'}),timeout=15) as f:return f.read(5000000)
  except Exception:
   if i:raise
   time.sleep(1)
def clean(s):return re.sub(r'\s+',' ',re.sub(r'<[^>]*>','',s or '')).strip()
def inspect(item):
 key,doi,kind,expected=item
 r=dict(key=key,doi=doi,kind=kind,expected_first=expected,status='HOLD',title='',authors=[],year=None,volume='',issue='',pages='',journal='',publisher='',version='',rights=[],url='',registry='',sha256='',error='')
 try:
  if kind=='article':
   b=get('https://api.crossref.org/works/'+urllib.parse.quote(doi,safe='/'))
   a=json.loads(b)['message'];assert a['DOI'].casefold()==doi.casefold();assert a['type']=='journal-article'
   authors=[{'family':x.get('family',''),'given':x.get('given',''),'name':x.get('name','')} for x in a.get('author',[])]
   title=clean(a['title'][0]);year=(a.get('published-print') or a.get('published') or a['issued'])['date-parts'][0][0]
   r.update(title=title,authors=authors,year=year,volume=a.get('volume',''),issue=a.get('issue',''),pages=a.get('page',a.get('article-number','')),journal=a['container-title'][0],publisher=a.get('publisher',''),url=a.get('URL',''),registry='Crossref')
  else:
   b=get('https://api.datacite.org/dois/'+doi)
   a=json.loads(b)['data']['attributes'];assert a['doi'].casefold()==doi.casefold()
   assert a['types']['resourceTypeGeneral']=='Dataset',a['types']
   authors=[{'family':x.get('familyName',''),'given':x.get('givenName',''),'name':x.get('name','')} for x in a['creators']]
   r.update(title=clean(a['titles'][0]['title']),authors=authors,year=a['publicationYear'],publisher=a['publisher'],version=a.get('version') or '',rights=a.get('rightsList',[]),url=a.get('url',''),registry='DataCite')
  assert r['authors'] and r['title'] and r['year']
  r['sha256']=hashlib.sha256(b).hexdigest()
  if expected:assert expected.casefold() in (r['authors'][0]['family'] or r['authors'][0]['name']).casefold(),r['authors'][0]
  r['status']='VERIFIED'
  (O/(key+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 except Exception as e:r['error']=repr(e)
 return r
with ThreadPoolExecutor(max_workers=6) as ex:rows=list(ex.map(inspect,ITEMS))
(O/'reference_registry.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps({'count':len(rows),'verified':sum(r['status']=='VERIFIED' for r in rows),'rows':[{**{k:r[k] for k in ['key','doi','status','title','year','volume','pages','version','error']},'first':r['authors'][0] if r['authors'] else None} for r in rows]},ensure_ascii=False,indent=2))
