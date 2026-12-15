import urllib.request,urllib.parse,json,hashlib,concurrent.futures,re
from pathlib import Path
out=Path("use_source");out.mkdir(exist_ok=True)
urls={"datacite.json":"https://api.datacite.org/dois/10.21334/npolar.2020.8a2f44d4","doi.html":"https://doi.org/10.21334/npolar.2020.8a2f44d4","npolar_search.json":"https://api.npolar.no/dataset/?q=8a2f44d4&limit=10","pmc.xml":"https://www.ebi.ac.uk/europepmc/webservices/rest/MED/40771544/fullTextXML","pmc_supp.zip":"https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12326084/supplementaryFiles"}
def fetch(n,u):
    try:
        req=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0 research data audit"})
        with urllib.request.urlopen(req,timeout=30) as r:
            b=r.read(150000001);assert len(b)<=150000000
            result=dict(file=n,url=r.geturl(),type=r.headers.get("Content-Type"),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
        (out/n).write_bytes(b)
        if n=="datacite.json":
            a=json.loads(b)["data"]["attributes"];result["metadata"]={k:a.get(k) for k in ["url","titles","rightsList","relatedIdentifiers","descriptions","contentUrl"]}
        if n=="doi.html":result["links"]=re.findall(r'href=["\']([^"\']+)["\']',b.decode(errors="replace"))[:150]
        print(json.dumps(result,ensure_ascii=False)[:18000],flush=True);return result
    except Exception as e:
        result=dict(file=n,requested=u,error=repr(e));print(json.dumps(result),flush=True);return result
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as e:res=list(e.map(lambda x:fetch(*x),urls.items()))
for a in res:
    if a["file"]=="datacite.json" and "metadata" in a:
        u=a["metadata"].get("url","");m=re.search(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})",u)
        if m:res.append(fetch("npolar_record.json","https://api.npolar.no/dataset/"+m.group(1)))
        break
(out/"receipt.json").write_text(json.dumps(res,indent=2,ensure_ascii=False))
