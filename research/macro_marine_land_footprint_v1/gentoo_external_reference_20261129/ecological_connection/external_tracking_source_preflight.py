"""Outcome-blind public-source preflight, no track outcomes or access workarounds.
BAS PTT entries are explicitly unrestricted OGL3. Follow only links actually
published by the provider; read small metadata/readme files, not movement
coordinates. Palmer USAP download CAPTCHA is not automated. Figshare search
uses its documented public search endpoint; do not assume release.
"""
import csv,io,json,re,hashlib,urllib.request,urllib.parse
from pathlib import Path
from html.parser import HTMLParser
from collections import Counter
BAS={"ADPE":"e3dee1ae-2892-4624-93c5-83fd3af69be6","CHPE":"30c1454c-d733-4a0a-a27b-2435e0922951"}
def get(url,cap=2_000_000,post=None):
    h={"User-Agent":"Antarctic-research-source-audit/1.0","Accept":"*/*"}
    if post is not None:h["Content-Type"]="application/json"
    with urllib.request.urlopen(urllib.request.Request(url,headers=h,data=post),timeout=40) as f:
        b=f.read(cap+1)
        assert len(b)<=cap,"size cap"
        return b,dict(url=f.geturl(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),content_type=f.headers.get("Content-Type"))
class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.active=None;self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            d=dict(attrs)
            if d.get("href"):self.active=[d["href"],""]
    def handle_data(self,data):
        if self.active is not None:self.active[1]+=data
    def handle_endtag(self,tag):
        if tag=="a" and self.active is not None:
            self.links.append(self.active);self.active=None
def public_bas(url):
    p=urllib.parse.urlparse(url)
    return p.scheme in ("https","http") and (p.hostname or "").endswith(".bas.ac.uk")
def links(url,b):
    h=Links();h.feed(b.decode("utf-8",errors="replace"))
    return [dict(url=urllib.parse.urljoin(url,u),label=t.strip()) for u,t in h.links]
def bas(sp,id):
    result=dict(species=sp,doi="10.5285/"+id,metadata_only=True)
    try:
        u="https://ramadda.data.bas.ac.uk/repository/entry/show?entryid="+id
        b,rec=get(u);result["landing"]=rec
        if re.search(r"captcha|access denied|sign in to download",b.decode(errors="replace"),re.I):
            result["access_note"]="possible access interstitial; no workaround attempted"
        ll=[x for x in links(rec["url"],b) if public_bas(x["url"]) and re.search(r"\.csv|\.txt|\.zip|metadata|readme|entry/get|download",x["label"]+" "+x["url"],re.I)]
        result["links"]=ll[:60]
        # Read only directly linked, explicitly named metadata/readme text.
        docs=[]
        for x in ll:
            label=x["label"]+" "+urllib.parse.unquote(x["url"])
            if not re.search(r"metadata|read.?me",label,re.I):continue
            if not re.search(r"\.csv|\.txt",label,re.I):continue
            try:
                bb,rr=get(x["url"],cap=1_000_000)
                if "html" in (rr["content_type"] or "").lower():continue
                t=bb.decode("utf-8-sig",errors="replace")
                entry=dict(receipt=rr)
                if "read" in label.lower() and "me" in label.lower():
                    # Store only header/description text, not arbitrary track rows.
                    entry["document"]=t[:10000]
                else:
                    reader=csv.DictReader(io.StringIO(t))
                    headers=reader.fieldnames or []
                    entry["headers"]=headers
                    rows=list(reader)
                    entry["n_metadata_rows"]=len(rows)
                    safe=[h for h in headers if re.search(r"stage|status|site|colony|island|season|year|breed",h,re.I)]
                    entry["category_counts"]={h:dict(Counter(str(z.get(h,"")) for z in rows)) for h in safe}
                docs.append(entry)
            except Exception as e:docs.append(dict(url=x["url"],error=repr(e)))
        result["metadata_docs"]=docs
        result["status"]="CATALOG_READ" if ll else "NO_PUBLIC_FILE_LINKS"
    except Exception as e:result.update(status="SOURCE_HOLD",error=repr(e))
    return result
def figshare():
    q="Flexible foraging effort shapes Adélie penguin reproductive success"
    try:
        b,r=get("https://api.figshare.com/v2/articles/search",post=json.dumps({"search_for":q,"limit":50}).encode())
        a=json.loads(b);return dict(receipt=r,matches=[{k:x.get(k) for k in ("id","title","doi","url_public_html","published_date")} for x in a],limit="Search matches are not proof of availability; no data outcomes opened.")
    except Exception as e:return dict(error=repr(e))
def main():
    out=Path("out_external");out.mkdir(exist_ok=True)
    result=dict(bas=[bas(sp,id) for sp,id in BAS.items()],figshare=figshare(),
        palmer=dict(doi="10.15784/602035",status="USER_MEDIATED_DOWNLOAD_REQUIRED",reason="provider selected-file download requires reCAPTCHA; no bypass"),
        ross=dict(sources=["https://www.usap-dc.org/view/dataset/600012","https://www.usap-dc.org/view/dataset/600014"],status="CATALOG_ONLY",reason="same USAP download flow; satellite tracks 2000-2009, weighbridge 1994-2009; actual eligible years unknown"),
        limits="Source metadata only; no new biological results. PTT differs from GPS and may include migration; do not combine or infer stages.")
    (out/"external_source_preflight.json").write_text(json.dumps(result,indent=2,ensure_ascii=False))
    print("EXTERNAL_SOURCE_PREFLIGHT",json.dumps(result,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
