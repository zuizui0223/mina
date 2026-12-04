"""Bounded public supplementary-document source retry, before outcome analysis.
Use the actual Wiley supplementary links, NCBI OA service's public package
locator, and one direct Europe PMC retry. No bypass of login/captcha, no
downloaded executable code, no outcome values extracted. Preserve failures.
"""
import io,json,hashlib,re,sys,tarfile,zipfile,urllib.parse
from pathlib import Path
from xml.etree import ElementTree as ET
from settlement_zenodo_source_audit import fetch
from settlement_supplement_audit import doc
FILES={"s001":"jane70201-sup-0001-AppendixS1.docx","s002":"jane70201-sup-0002-AppendixS2.docx","s003":"jane70201-sup-0003-AppendixS3.docx","s006":"jane70201-sup-0006-AppendixS6.docx"}
PUBLISHER="https://besjournals.onlinelibrary.wiley.com/action/downloadSupplement?"
OA="https://www.ncbi.nlm.nih.gov/pmc/utils/oa/oa.fcgi?id=PMC12957737"
EUROPE="https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12957737/supplementaryFiles"
def main(out):
    out.mkdir(exist_ok=True,parents=True)
    r=dict(status="SOURCE_HOLD",documents={},failures=[],limits="Published document metadata only, no settlement response modelling. If no explicit date origin, keep date gate open.")
    def add(name,b,rr):
        t,p=doc(b);rec=dict(receipt=rr,table_shapes=[dict(n_rows=len(x),header=x[0] if x else []) for x in t],
            date_definition_candidates=[x for x in p if re.search(r"julian|day of year|days? since|days? from|starting on|first of|1st of|1 july|1 august|1 september|date origin",x,re.I)][:30])
        if name=="s001":rec["camera_tables"]=t
        r["documents"][name]=rec
    for name,file in FILES.items():
        try:
            url=PUBLISHER+urllib.parse.urlencode({"doi":"10.1111/1365-2656.70201","file":file})
            b,rr=fetch(url,10_000_000);add(name,b,rr)
        except Exception as e:r["failures"].append(dict(source="Wiley public link",file=name,error=str(e)[:300]))
    if "s001" not in r["documents"]:
        try:
            b,rr=fetch(OA,200_000);root=ET.fromstring(b)
            links=[x.get("href") for x in root.iter("link") if x.get("format")=="tgz"]
            assert len(links)==1 and links[0]
            u=urllib.parse.urlsplit(links[0]);assert u.hostname=="ftp.ncbi.nlm.nih.gov" and u.path.startswith("/pub/pmc/"),u
            url="https://"+u.hostname+u.path
            raw,receipt=fetch(url,65_000_000)
            with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as z:
                for name in FILES:
                    if name in r["documents"]:continue
                    found=[m for m in z.getmembers() if m.isfile() and re.search(r"[-_]"+name+r"\.docx$",m.name,re.I)]
                    if len(found)!=1:continue
                    m=found[0];assert m.size<=10_000_000
                    b=z.extractfile(m).read()
                    add(name,b,dict(archive=receipt,member=m.name,sha256=hashlib.sha256(b).hexdigest()))
        except Exception as e:r["failures"].append(dict(source="NCBI OA public package",error=str(e)[:300]))
    if "s001" not in r["documents"]:
        try:
            raw,receipt=fetch(EUROPE,50_000_000)
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                for name in FILES:
                    if name in r["documents"]:continue
                    found=[i for i in z.infolist() if re.search(r"[-_]"+name+r"\.docx$",i.filename,re.I)]
                    if len(found)!=1:continue
                    m=found[0];assert m.file_size<=10_000_000
                    b=z.read(m)
                    add(name,b,dict(archive=receipt,member=m.filename,sha256=hashlib.sha256(b).hexdigest()))
        except Exception as e:r["failures"].append(dict(source="Europe PMC public supplement retry",error=str(e)[:300]))
    r["status"]="CAMERA_DOCUMENTATION_READ" if "s001" in r["documents"] else "SOURCE_HOLD"
    (out/"supplement_retry.json").write_text(json.dumps(r,indent=2,ensure_ascii=False))
    print("SETTLEMENT_SUPPLEMENT_RETRY",json.dumps(r,ensure_ascii=True),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]))
