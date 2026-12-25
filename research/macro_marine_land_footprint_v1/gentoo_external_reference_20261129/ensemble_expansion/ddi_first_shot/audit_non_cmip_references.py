"""Metadata-only audit of non-CMIP6 DOI references in the frozen DDI v0.11 draft."""
import json,re,hashlib,sys,urllib.request,urllib.error
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Research bibliography consistency audit/1.0","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=25) as f:
        b=f.read(3000001)
        assert len(b)<3000001
        return json.loads(b),hashlib.sha256(b).hexdigest()
def audit(doi,lines):
    errors=[]
    order=["DataCite","Crossref"] if any(doi.lower().startswith(p) for p in ["10.5281/","10.5285/","10.7265/","10.7910/","10.6073/","10.48670/","10.15770/","10.6084/"]) else ["Crossref","DataCite"]
    for registry in order:
        try:
            if registry=="Crossref":
                raw,h=get("https://api.crossref.org/works/"+doi);a=raw["message"]
                assert a["DOI"].lower()==doi.lower()
                creators=[{"given":z.get("given",""),"family":z.get("family",""),"name":z.get("name","")} for z in a.get("author",[])]
                title=a.get("title",[""])[0]
                year=a.get("published",a.get("issued",{})).get("date-parts",[[None]])[0][0]
                rec=dict(doi=doi,registry=registry,title=title,creators=creators,year=year,journal=a.get("container-title",[""])[0] if a.get("container-title") else "",volume=a.get("volume"),issue=a.get("issue"),page=a.get("page"),article_number=a.get("article-number"),publisher=a.get("publisher"),type=a.get("type"),metadata_sha256=h)
            else:
                raw,h=get("https://api.datacite.org/dois/"+doi);a=raw["data"]["attributes"]
                assert a["doi"].lower()==doi.lower()
                creators=[{"given":z.get("givenName",""),"family":z.get("familyName",""),"name":z.get("name","")} for z in a.get("creators",[])]
                rec=dict(doi=doi,registry=registry,title=a["titles"][0]["title"],creators=creators,year=a.get("publicationYear"),publisher=a.get("publisher"),type=a.get("types",{}).get("resourceTypeGeneral"),rights=a.get("rightsList",[]),metadata_sha256=h)
            assert rec["title"]
            return rec|dict(status="RESOLVED",source_reference_lines=lines)
        except Exception as ex:errors.append(registry+": "+repr(ex)[:220])
    return dict(doi=doi,status="UNRESOLVED",errors=errors,source_reference_lines=lines)
def run(inp,out):
    out.mkdir(parents=True,exist_ok=True)
    txt=inp.read_text()
    refs=txt.split("## References\n",1)[1].split("### CMIP6 experiment-level data references",1)[0]
    by={}
    for l in refs.splitlines():
        for d in re.findall(r"https://doi\.org/(10\.[0-9]{4,9}/[-._;()/:A-Za-z0-9]+)",l):
            d=d.rstrip(".);")
            by.setdefault(d.lower(),[]).append(l)
    with ThreadPoolExecutor(max_workers=6) as ex:rows=list(ex.map(lambda k:audit(k,by[k]),sorted(by)))
    (out/"non_cmip_doi_metadata.json").write_text(json.dumps(rows,indent=2,ensure_ascii=False))
    for r in rows:
        print("DOI_AUDIT",json.dumps({k:v for k,v in r.items() if k not in ["source_reference_lines","rights"]},ensure_ascii=False))
    print("NON_CMIP_DOI_COUNTS",len(rows),sum(r["status"]=="RESOLVED" for r in rows))
if __name__=="__main__":run(*map(Path,sys.argv[1:3]))
