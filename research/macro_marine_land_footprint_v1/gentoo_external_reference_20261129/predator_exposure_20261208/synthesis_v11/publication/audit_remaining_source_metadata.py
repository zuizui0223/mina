"""Metadata-only exact-version audit; no original biological observations exported."""
import sys,json,re,hashlib,urllib.request,urllib.parse,xml.etree.ElementTree as ET
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
O=Path(sys.argv[1]); O.mkdir(parents=True,exist_ok=True)
IDS={'net_historical':'03e6d72a78bc2512ef5bb327e686f8fa','net_current':'434b2f73803b9d3d8088cd094cf46cca','chlorophyll':'585ba08c3ab00f7d36f3756bb8e7f79b','primary_production':'a1aed6631a1e1c2b4a09aad0b352c526'}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Research metadata version audit/1.0'}),timeout=25) as f:
        b=f.read(5000001);assert len(b)<=5000000
        return b,f.geturl()
def txt(el):return ' '.join(' '.join(el.itertext()).split()) if el is not None else ''
def inspect(kv):
    label,key=kv;doi='10.6073/pasta/'+key;url='https://pasta.lternet.edu/package/doi/doi:10.6073/pasta/'+key
    r={'source':label,'doi':doi,'lookup':url,'status':'HOLD'}
    try:
        b,u=get(url)
        links=re.findall(r'https?://[^\s<>"\']+',b.decode())
        candidates=list(dict.fromkeys(x for x in links if re.fullmatch(r'https?://pasta\.lternet\.edu/package/metadata/eml/[^/]+/\d+/\d+',x)))
        assert len(candidates)==1,('metadata link count',len(candidates))
        meta,actual=get(candidates[0]); eml=ET.fromstring(meta)
        for e in eml.iter():e.tag=e.tag.split('}')[-1]
        dataset=eml.find('dataset');assert dataset is not None
        package=eml.attrib.get('packageId','')
        rights=txt(dataset.find('intellectualRights'))
        creators=[]
        for c in dataset.findall('creator'):
            creators.append(txt(c.find('individualName')) or txt(c.find('organizationName')))
        assert package and txt(dataset.find('title')) and creators
        # PASTA exact DOI map is the identity gate; do not use latest revision.
        assert package.replace('.','/')==candidates[0].split('/eml/')[1]
        # Report literal rights separately from automated screening. Human interpretation required.
        r.update(status='EXACT_METADATA',metadata_url=actual,package_id=package,
                 title=txt(dataset.find('title')),creators=creators,
                 pub_date=txt(dataset.find('pubDate')),rights=rights,
                 metadata_sha256=hashlib.sha256(meta).hexdigest())
    except Exception as e:r['error']=repr(e)
    return r
with ThreadPoolExecutor(max_workers=4) as ex:rows=list(ex.map(inspect,IDS.items()))
(O/'lter_exact_metadata.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
# Check the published SWARM directory listing only, without fetching any animal data.
u='http://modata.ceoe.udel.edu/public/Antarctica_2020/SWARM_Penguin_CSVs/'
q={'url':u,'status':'HOLD_NO_DATA_SPECIFIC_LICENCE_VERIFIED'}
try:
    b,actual=get(u);s=b.decode(errors='replace')
    q.update(resolved_url=actual,index_sha256=hashlib.sha256(b).hexdigest(),
             listed_documents=[x for x in re.findall(r'href=["\']([^"\']+)["\']',s,re.I) if re.search(r'(licen[cs]e|readme|terms|copyright)',x,re.I)],
             licence_word_present=bool(re.search(r'licen[cs]e|creative commons|copyright|terms of use',s,re.I)))
except Exception as e:q['error']=repr(e)
(O/'swarm_index_audit.json').write_text(json.dumps(q,indent=2)+'\n')
print(json.dumps({'lter':rows,'swarm':q},indent=2,ensure_ascii=False))

# Independent DOI registration metadata: this does not grant access to the
# blocked EDI metadata endpoint or override the original data-use policy.
def registry(kv):
    label,key=kv;doi='10.6073/pasta/'+key
    r={'source':label,'doi':doi,'status':'REGISTRY_HOLD'}
    try:
        b,u=get('https://api.datacite.org/dois/'+doi)
        a=json.loads(b)['data']['attributes']
        assert a['doi'].casefold()==doi.casefold()
        assert a['types']['resourceTypeGeneral']=='Dataset'
        r.update(status='EXACT_DOI_REGISTRATION',
            title=a['titles'][0]['title'],creators=[x['name'] for x in a['creators']],
            year=a['publicationYear'],publisher=a['publisher'],version=a.get('version'),
            registered_url=a.get('url'),rightsList=a.get('rightsList',[]),
            metadata_sha256=hashlib.sha256(b).hexdigest())
    except Exception as e:r['error']=repr(e)
    return r
with ThreadPoolExecutor(max_workers=4) as ex: rr=list(ex.map(registry,IDS.items()))
(O/'lter_registry_metadata.json').write_text(json.dumps(rr,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'registry':rr},indent=2,ensure_ascii=False))
