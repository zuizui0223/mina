"""Read public author supplementary tables, not downloaded executable content.
Only published camera/colony documentation, identifier crosswalk and possible
date coding notes. No CSV settlement outcomes or effects computed. If the
supplement cannot be retrieved through official public endpoints, record hold.
"""
import io,json,hashlib,re,sys,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from settlement_zenodo_source_audit import fetch
PMC="https://pmc.ncbi.nlm.nih.gov/articles/instance/12957737/bin/"
EUROPE="https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12957737/supplementaryFiles"
NS={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
DOCS={"s001":"camera_locations","s002":"environmental_definition","s003":"models","s006":"historical_dates"}
def doc(raw):
    assert raw.startswith(b"PK"),"Not a DOCX archive"
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        info=z.getinfo("word/document.xml")
        assert info.file_size<=10_000_000
        root=ET.fromstring(z.read(info))
    def t(x):return "".join(y.text or "" for y in x.findall(".//w:t",NS))
    tables=[]
    for tb in root.findall(".//w:tbl",NS):
        rows=[]
        for tr in tb.findall("w:tr",NS):
            rows.append([t(tc) for tc in tr.findall("w:tc",NS)])
        tables.append(rows)
    pars=[t(x) for x in root.findall(".//w:p",NS)]
    return tables,pars
def main(out):
    out.mkdir(exist_ok=True,parents=True)
    r=dict(status="SOURCE_HOLD",documents={},failures=[],limits="Author supplements only. No outcome values or causal claims. Table schema and metadata only; date coding must be explicit.")
    public={}
    for name in DOCS:
        u=PMC+"JANE-95-455-"+name+".docx"
        try:
            b,receipt=fetch(u,10_000_000)
            tb,pa=doc(b)
            public[name]=(tb,pa,receipt)
        except Exception as e:r["failures"].append({"file":name,"source":"PMC","error":str(e)[:300]})
    if "s001" not in public or "s002" not in public:
        try:
            raw,rr=fetch(EUROPE,40_000_000)
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                for name in DOCS:
                    if name in public:continue
                    found=[i for i in z.infolist() if re.search(r"[-_]"+name+r"\.docx$",i.filename,re.I)]
                    if len(found)!=1:continue
                    i=found[0];assert i.file_size<=10_000_000
                    b=z.read(i);tb,pa=doc(b)
                    public[name]=(tb,pa,dict(parent_receipt=rr,name=i.filename,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
        except Exception as e:r["failures"].append({"source":"Europe PMC public supplement archive","error":str(e)[:300]})
    for name,(tb,pa,receipt) in public.items():
        # Location supplement tables are publicly published camera metadata.
        # Do not emit raw settlement outcomes from statistical supplements.
        rec=dict(receipt=receipt,table_shapes=[{"n_rows":len(t),"header":t[0] if t else []} for t in tb],
          relevant_text=[p for p in pa if re.search(r"julian|day of year|days? since|days? from|starting on|first of|1st of|1 july|1 august|1 september|settlement date|camera code|camera id|winter|net primary productivity|october|colony id",p,re.I) and len(p)>40][:40])
        if name=="s001":
            rec["camera_tables"]=tb
        r["documents"][name]=rec
    r["status"]="CAMERA_DOCUMENTATION_READ" if "s001" in public else "SOURCE_HOLD"
    (out/"supplement_audit.json").write_text(json.dumps(r,indent=2,ensure_ascii=False))
    print("SETTLEMENT_SUPPLEMENT_AUDIT",json.dumps(r,ensure_ascii=True),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]))
