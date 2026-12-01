"""Exact experiment-level citation crosswalk; no climate or biological values retrieved."""
import csv,hashlib,json,re,sys,time,urllib.request
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup

CV="https://wcrp-cmip.github.io/CMIP6_CVs/docs/CMIP6_source_id_experiment_citation.html"
DC="https://api.datacite.org/dois/"
def get(url,cap=20000000):
    req=urllib.request.Request(url,headers={"User-Agent":"Antarctic-coastal-research-citation-audit/1.0","Accept":"application/json" if url.startswith(DC) else "text/html"})
    with urllib.request.urlopen(req,timeout=35) as f:
        b=f.read(cap+1);assert 0<len(b)<=cap
        return b
def sha(b):return hashlib.sha256(b).hexdigest()
def key(s):
    return (s["source_id"],s["institution_id"],"CMIP" if s["experiment_id"]=="historical" else "ScenarioMIP",s["experiment_id"])
def normdoi(s):
    match=re.search(r"10\.22033/ESGF/CMIP6\.\d+",s,re.I)
    return match.group(0).lower() if match else None
def parse(raw):
    soup=BeautifulSoup(raw,"html.parser")
    out={}
    for tr in soup.find_all("tr"):
        td=[v.get_text(" ",strip=True) for v in tr.find_all("td")]
        if len(td)!=7:continue
        k=tuple(td[:4])
        if k[3] not in ("historical","ssp245","ssp585"):continue
        doi=normdoi(td[6]);c=normdoi(td[4])
        if doi and c and c!=doi:raise ValueError(("CV DOI discrepancy",k,td))
        row=dict(source_id=k[0],institution_id=k[1],activity_id=k[2],experiment_id=k[3],cv_citation=td[4],cv_license=td[5],collection_doi=doi or "")
        if k in out and out[k]!=row:raise ValueError(("ambiguous CV row",k))
        out[k]=row
    return out
def audit(row):
    d=row["collection_doi"]
    if not d:return row|dict(registry_status="MISSING_CV_DOI")
    for attempt in range(2):
        try:
            raw=get(DC+d,4000000);a=json.loads(raw)["data"]["attributes"]
            assert a["doi"].lower()==d.lower()
            titles=[t["title"] for t in a.get("titles",[])]
            creators=[c.get("name") or ", ".join([c.get("familyName",""),c.get("givenName","")]).strip(", ") for c in a.get("creators",[])]
            rights=a.get("rightsList",[])
            assert titles and creators and a.get("publicationYear")
            title=titles[0]
            # The official CV tuple supplies exact identity; display model spelling
            # can vary in registered title. Verify experiment and institution separately.
            text=title.lower();exp=row["experiment_id"].lower()
            exp_ok=bool(re.search(r"(?<![a-z0-9])"+re.escape(exp)+r"(?![a-z0-9])",text))
            def flat(s):return re.sub("[^a-z0-9]","",s.lower())
            source_ok=flat(row["source_id"]) in flat(title)
            return row|dict(registry_status="VERIFIED" if exp_ok else "EXPERIMENT_TITLE_REVIEW",registry_title=title,registry_creators=creators,registry_year=a["publicationYear"],registry_publisher=a.get("publisher"),registry_rights=rights,registry_url=a.get("url"),registry_metadata_sha256=sha(raw),title_source_string_match=source_ok,experiment_title_match=exp_ok)
        except Exception as e:
            err=type(e).__name__+": "+str(e)[:160]
            if attempt==0:time.sleep(1)
    return row|dict(registry_status="REGISTRY_UNRESOLVED",error=err)
def writecsv(path,rows):
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()})
def run(inp,old,out):
    out.mkdir(parents=True,exist_ok=True)
    with inp.open() as f:stores=list(csv.DictReader(f))
    assert len(stores)==441 and len({(s["source_id"],s["member_id"],s["variable_id"],s["experiment_id"]) for s in stores})==441
    keys=sorted({key(s) for s in stores});assert len(keys)==81
    raw=get(CV);registry=parse(raw)
    print('CV_RELEVANT_ROWS',len(registry),'exact matches',sum(k in registry for k in keys),flush=True)
    assert len(registry)>=81,('CV parsing insufficient',len(registry),len(raw))
    selected=[]
    for k in keys:
        if k in registry:selected.append(registry[k])
        else:selected.append(dict(source_id=k[0],institution_id=k[1],activity_id=k[2],experiment_id=k[3],collection_doi="",cv_citation="",cv_license=""))
    with ThreadPoolExecutor(max_workers=8) as pool:rows=list(pool.map(audit,selected))
    found={key(s):s for s in rows}
    # Validate previous published exact mapping if the old inventory has a collection DOI column.
    oldrows=list(csv.DictReader(old.open()))
    print("OLD_INVENTORY_FIELDS",json.dumps(list(oldrows[0])))
    for s in oldrows:
        d=next((normdoi(s.get(k,"")) for k in s if "doi" in k.lower() and normdoi(s.get(k,""))),None)
        if d:
            assert found[key(s)]["collection_doi"]==d,("original DOI mismatch",key(s),d)
    cross=[s|{k:v for k,v in found[key(s)].items() if k not in s} for s in stores]
    assert len(cross)==441
    writecsv(out/"CMIP6_COLLECTION_CITATIONS.csv",rows)
    writecsv(out/"CMIP6_441_STORE_CROSSWALK.csv",cross)
    (out/"collection_metadata.json").write_text(json.dumps(rows,indent=2,ensure_ascii=False))
    refs=["# CMIP6 experiment-level data references","Official CV citations, one per verified experiment collection; exact member/grid/variable/version in the 441-store crosswalk. Collection DOIs are not store-specific identifiers.",""]
    refs.extend("- "+s["cv_citation"] for s in rows if s["collection_doi"] and s["registry_status"]=="VERIFIED")
    (out/"CMIP6_DATA_REFERENCES.md").write_text("\n".join(refs)+"\n")
    status=Counter(r["registry_status"] for r in rows)
    res=dict(status="CITATION_COMPLETE" if status=={"VERIFIED":81} else "CITATION_REVIEW_REQUIRED",cv_url=CV,cv_sha256=sha(raw),cv_rows=len(registry),collections=len(rows),unique_dois=len({r["collection_doi"] for r in rows if r["collection_doi"]}),stores=len(stores),primary=sum(r.get("role")=="primary" for r in stores),extra=sum(r.get("role")=="extra" for r in stores),registry_status=dict(status),cv_licenses=dict(Counter(r["cv_license"] for r in rows)),title_spelling_review=[dict(source_id=r["source_id"],experiment_id=r["experiment_id"],title=r.get("registry_title"),doi=r["collection_doi"]) for r in rows if r.get("title_source_string_match")==False],unresolved=[r for r in rows if r["registry_status"]!="VERIFIED"],limits="Formal collection citation, not a separate DOI per Zarr store or permission for mixed biological tables.")
    (out/"citation_receipt.json").write_text(json.dumps(res,indent=2,ensure_ascii=False))
    print("CITATION_RESULT",json.dumps(res,ensure_ascii=False),flush=True)
    print("COLLECTION_DOIS",json.dumps([{"model":r["source_id"],"experiment":r["experiment_id"],"doi":r["collection_doi"],"status":r["registry_status"]} for r in rows]),flush=True)
if __name__=="__main__":run(*map(Path,sys.argv[1:4]))
