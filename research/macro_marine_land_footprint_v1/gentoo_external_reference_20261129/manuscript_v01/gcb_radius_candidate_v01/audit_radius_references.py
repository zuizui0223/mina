"""Resolve only the cited DOI records, never replace an unresolved DOI with a guess.
A DOI registration is bibliographic metadata, not a licence or proof of source version.
"""
import json,sys,urllib.request,urllib.parse,unicodedata,re,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ARTICLES=[
("Sojitra",2024,"10.1111/gcb.17452"),
("Henson",2017,"10.1038/ncomms14682"),
("Lotterhos",2021,"10.1038/s41598-021-94872-4"),
("Burrows",2014,"10.1038/nature12976"),
("Yegorova",2025,"10.1093/biosci/biaf031"),
("Avaria-Llautureo",2026,"10.1038/s41558-026-02655-4"),
("Krumhardt",2026,"10.1038/s41558-026-02561-9"),
("Liu",2026,"10.1016/j.gloplacha.2026.105518"),
("Péron",2012,"10.1098/rspb.2011.2705"),
("Cristofari",2018,"10.1038/s41558-018-0084-2"),
("Cimatti",2025,"10.1111/gcb.70261"),
("Humphries",2017,"10.1017/S0032247417000055"),
]
DATA=[
("OSI SAF archived product","10.15770/EUM_SAF_OSI_0023"),
("SCAR ADD rock outcrop archived v7.3","10.5285/178ec50d-1ffb-42a4-a4a3-1145419da2bb"),
("SCAR ADD coastline polyline archived v7.12","10.5285/dbaf29f5-c8dc-4e79-aeb1-1df316e951ec"),
("BAS tracking ADPE/CHPE/GEPE source set","10.5285/55b4d36f-c5e1-4d64-bb14-0b832dcd4b88"),
("BAS tracking ADPE/CHPE/GEPE source set","10.5285/8f8ccba5-01af-4b00-8a3b-c3c85b24bf92"),
("BAS tracking ADPE/CHPE/GEPE source set","10.5285/9cb04ca6-f88f-4368-b715-45ff73ff81eb"),
("RAATD filtered trajectories","10.4225/15/5afcadad6c130"),
("Humble Island nesting data","10.6073/pasta/f9cb36ca8e097389b8525286b0e7cff7"),
]
def norm(x):return re.sub(r"[^a-z0-9]","",unicodedata.normalize("NFKD",x).encode("ascii","ignore").decode().lower())
def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"mina-research-bibliography/1.0 (metadata audit)","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=30) as f:
        raw=f.read(8_000_001)
    assert len(raw)<=8_000_000
    return json.loads(raw),hashlib.sha256(raw).hexdigest()
def date_year(x):
    d=x.get("date-parts",[])
    return d[0][0] if d and d[0] else None
def cross(doi):
    j,sha=fetch("https://api.crossref.org/works/"+urllib.parse.quote(doi,safe=""))
    a=j["message"];assert a["DOI"].lower()==doi.lower()
    authors=[{"family":v.get("family",""),"given":v.get("given",""),"name":v.get("name","")} for v in a.get("author",[])]
    years=sorted({y for k in ("published","published-print","published-online","issued") if (y:=date_year(a.get(k,{}))) is not None})
    return dict(doi=doi,registry="Crossref",sha256=sha,title=(a.get("title") or [""])[0],authors=authors,years=years,year=date_year(a.get("published",{})) or (years[0] if years else None),journal=(a.get("container-title") or [""])[0],volume=a.get("volume",""),issue=a.get("issue",""),pages=a.get("page") or a.get("article-number",""),publisher=a.get("publisher",""),type=a.get("type",""),rights=a.get("license",[]))
def datacite(doi):
    j,sha=fetch("https://api.datacite.org/dois/"+urllib.parse.quote(doi,safe=""))
    a=j["data"]["attributes"];assert a["doi"].lower()==doi.lower()
    authors=[{"family":v.get("familyName",""),"given":v.get("givenName",""),"name":v.get("name","")} for v in a.get("creators",[])]
    year=a.get("publicationYear")
    return dict(doi=doi,registry="DataCite",sha256=sha,title=(a.get("titles") or [{}])[0].get("title",""),authors=authors,years=[year] if year else [],year=year,journal="",volume="",issue="",pages="",publisher=a.get("publisher",""),type=a.get("types",{}).get("resourceTypeGeneral",""),version=a.get("version"),rights=a.get("rightsList",[]))
def audit(item):
    kind,label,year,doi=item
    errors=[]
    for method in ([cross,datacite] if kind=="article" else [datacite,cross]):
        try:
            r=method(doi)
            assert r["title"] and r["authors"] and r["year"]
            if kind=="article":
                first=r["authors"][0]
                assert norm(first["family"] or first["name"])==norm(label),("author mismatch",first,label)
                assert year in r["years"],("year mismatch",r["years"],year)
                assert r["journal"],"missing journal"
                r["citation_year"]=year
            else:r["citation_year"]=r["year"]
            return dict(kind=kind,expected=label,status="VERIFIED_METADATA",**r)
        except Exception as e:errors.append(method.__name__+": "+type(e).__name__+": "+str(e)[:250])
    return dict(kind=kind,expected=label,doi=doi,status="HOLD",errors=errors)
def fmt(r):
    def author(a):
        if not a["family"]:return a["name"]
        initials=" ".join(x[0]+"." for x in re.split(r"[\s-]+",a["given"]) if x)
        return a["family"]+(", "+initials if initials else "")
    aa="; ".join(author(a) for a in r["authors"])
    detail=", ".join(str(r[k]) for k in ("volume","issue","pages") if r.get(k))
    pub=r["journal"] if r["kind"]=="article" else r["publisher"]
    return f"{aa} ({r['citation_year']}). {r['title']}. {pub}"+(f", {detail}" if detail else "")+f". https://doi.org/{r['doi']}"
def main(out):
    out.mkdir(parents=True,exist_ok=True)
    items=[("article",a,y,d) for a,y,d in ARTICLES]+[("dataset",a,None,d) for a,d in DATA]
    with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(audit,items))
    for kind,fn in [("article","ARTICLE_REFERENCES_v05.md"),("dataset","DATASET_REFERENCES_v05.md")]:
        subset=[r for r in rows if r["kind"]==kind]
        verified=sorted([r for r in subset if r["status"]=="VERIFIED_METADATA"],key=lambda r:norm(r["authors"][0]["family"] or r["authors"][0]["name"]))
        lines=["# Registry-verified "+kind+" citation records","Metadata audit only; exact source version and reuse conditions are separate. Final journal formatting and author review pending.",""]
        lines+=["- "+fmt(r) for r in verified]
        lines+=["","## Unresolved records"]+["- "+r["expected"]+": https://doi.org/"+r["doi"]+" — HOLD" for r in subset if r["status"]!="VERIFIED_METADATA"]
        if kind=="dataset":lines+=["","Non-DOI/edition gate: MAPPPD v5.0 and the exact EN4 version/bias correction/access receipt must be reconciled separately. CMIP6 collection references are in the already verified 81-entry data reference file. Registry rights are not permission to redistribute combined datasets."]
        (out/fn).write_text("\n".join(lines)+"\n",encoding="utf-8")
    (out/"reference_registry_receipt.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    report={k:{"verified":sum(r["kind"]==k and r["status"]=="VERIFIED_METADATA" for r in rows),"total":sum(r["kind"]==k for r in rows)} for k in ("article","dataset")}
    print("REFERENCE_QA",json.dumps(dict(report=report,holds=[{"doi":r["doi"],"errors":r["errors"]} for r in rows if r["status"]=="HOLD"])),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]))
