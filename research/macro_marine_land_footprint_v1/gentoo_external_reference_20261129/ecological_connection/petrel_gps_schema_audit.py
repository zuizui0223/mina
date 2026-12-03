"""GPS source-only format audit. Read released public manifest, verify bytes/checksums,
download documentation and deterministic file-header/archive-member samples;
never output coordinate rows, use distances, or infer stages from file names.
Default Dataverse transformed tab files may differ from original bytes; record
any discrepancy and do not use unverified sample. No data redistributions.
"""
import collections,concurrent.futures,csv,hashlib,io,json,re,subprocess,tempfile,urllib.request,zipfile
from pathlib import Path
import longterm_tracking_source_audit as source
DOI="10.48579/PRO/SKYU5N"
BASE="https://data.indores.fr/api/access/datafile/"
def fetch(f,cap):
    if f["restricted"] is not False:raise ValueError("not openly listed")
    if not f["bytes"] or f["bytes"]>cap:raise ValueError("size gate")
    u=BASE+str(f["id"])
    # Native tabular download or ordinary file as recorded by provider.
    with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Antarctic-research-source-audit/1.0"}),timeout=60) as r:
        b=r.read(cap+1)
    if len(b)>cap:raise ValueError("response exceeds cap")
    c=f["checksum"]
    if not c or c["type"] not in ("MD5","SHA-1","SHA-256"):raise ValueError("checksum type")
    h=hashlib.new(c["type"].replace("-","").lower(),b).hexdigest()
    if h.lower()!=c["value"].lower() or len(b)!=f["bytes"]:
        raise ValueError("manifest digest/size mismatch; no unverified bytes used")
    return b
def decode(b):
    for enc in ["utf-8-sig","cp1252"]:
        try:return b.decode(enc)
        except UnicodeDecodeError:pass
    raise ValueError("unknown text encoding")
def headers(b):
    t=decode(b[:65536]);lines=t.splitlines()
    if not lines:return []
    # Only candidate header tokens, never raw first-row if it looks numeric.
    for l in lines[:20]:
        d="\t" if "\t" in l else "," if "," in l else ";" if ";" in l else None
        if not d:continue
        x=next(csv.reader([l],delimiter=d))
        if len(x)>=2 and all(len(s)<160 for s in x):
            # Numeric/date/location rows are not safe schema headers.
            if any(re.search(r"[A-Za-z]",s) for s in x) and not any(re.fullmatch(r"[-+]?\d+(?:\.\d+)?",s.strip()) for s in x):
                return x
    return []
def docs(f,b):
    suffix=Path(f["name"]).suffix.lower()
    if suffix in (".txt",".md",".rtf"):return decode(b)[:20000]
    if suffix==".docx":
        import xml.etree.ElementTree as ET
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            r=ET.fromstring(z.read("word/document.xml"))
            return "\n".join(t.text for t in r.iter() if t.tag.endswith("}t") and t.text)[:20000]
    if suffix==".pdf":
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"source.pdf";p.write_bytes(b)
            return subprocess.check_output(["pdftotext","-layout",str(p),"-"],timeout=30).decode("utf-8",errors="replace")[:20000]
    return None
def inspect(task):
    f,is_doc=task
    row={"file":f,"role":"documentation" if is_doc else "schema_sample"}
    try:
        b=fetch(f,25_000_000)
        row["verified"]=True
        ext=Path(f["name"]).suffix.lower()
        if is_doc:
            row["documentation_text"]=docs(f,b)
        elif ext==".zip":
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                row["members"]=[{"name":m.filename,"bytes":m.file_size} for m in z.infolist()][:100]
                row["n_members"]=len(z.infolist())
                row["member_headers"]=[]
                for m in sorted(z.infolist(),key=lambda m:m.filename):
                    if Path(m.filename).suffix.lower() in (".csv",".txt",".tab",".tsv") and not re.search("read.?me|metadata",m.filename,re.I) and m.file_size>0:
                        with z.open(m) as a: h=headers(a.read(65536))
                        row["member_headers"].append({"name":m.filename,"headers":h})
                        if len(row["member_headers"])>=2:break
        elif ext in (".csv",".txt",".tab",".tsv"):
            row["headers"]=headers(b)
        else:row["unsupported_schema"]=ext
    except Exception as e:row.update(verified=False,error=repr(e))
    return row
def main():
    a=source.audit(DOI)
    assert a["status"]=="PUBLIC_MANIFEST_VERIFIED" and a["license"]["name"]=="CC BY 4.0"
    files=a["files"]
    ds=[f for f in files if re.search(r"read.?me|manual|description|explanation|metadata",f["name"],re.I) or Path(f["name"]).suffix.lower() in (".pdf",".docx",".doc",".rtf")]
    sel={}
    for f in files:
        if f in ds or f["restricted"] or not f["bytes"] or f["bytes"]>25_000_000:continue
        ext=Path(f["name"]).suffix.lower()
        if ext not in (".tab",".csv",".txt",".tsv",".zip",".xlsx",".xls"):continue
        # One lexical-first file per top-level source directory and format.
        k=(str(f["directory"] or "ROOT").split("/")[0],ext)
        if k not in sel or f["name"]<sel[k]["name"]:sel[k]=f
    tasks=[(f,True) for f in ds]+[(f,False) for f in sel.values()]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(inspect,tasks))
    roster=collections.Counter((str(f["directory"] or "ROOT").split("/")[0],Path(f["name"]).suffix.lower()) for f in files)
    result=dict(doi=DOI,manifest_sha=a["dataverse_receipt"]["sha256"],n_files=len(files),
                n_samples=len(rows),roster=[dict(directory=k[0],extension=k[1],n=n) for k,n in sorted(roster.items())],
                rows=rows,limits="Only documentation, archive names and header-like schema strings. No distances, use outcomes, stage assignment or independent-deployment inference.")
    out=Path("out_schema");out.mkdir(exist_ok=True)
    (out/"petrel_gps_schema.json").write_text(json.dumps(result,indent=2,ensure_ascii=False))
    print("GPS_SCHEMA_ROSTER",json.dumps(result["roster"],ensure_ascii=False),flush=True)
    for r in rows:print("GPS_SCHEMA_SAMPLE",json.dumps(r,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
