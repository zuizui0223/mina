"""Metadata and schema only; no positions/distance outcomes read or logged.
Documentation from prior schema audit defines F1/M1/CR. These are source
categories, not finer guard/creche. Duplicate filenames are flags, not evidence
of identical individuals; identical provider hash or verified bytes flag all
copies for review. Directory/filename disagreement is never resolved by guess.
For ingested Dataverse tab files, try official format=original with explicit
original checksum (or provider checksum), original size when supplied. Report
mismatch rather than accepting transformed or unchecked bytes.
"""
import collections,concurrent.futures,hashlib,io,json,re,urllib.request,urllib.parse,zipfile
from pathlib import Path
import longterm_tracking_source_audit as source
DOI="10.48579/PRO/SKYU5N"
BASE="https://data.indores.fr/api/access/datafile/"
CAP=25_000_000
def md5(b):return hashlib.md5(b).hexdigest()
def stage_tokens(s):
    return sorted(set(re.findall(r"(?<![A-Za-z0-9])(F1|M1|CR)(?![A-Za-z0-9])",str(s).upper())))
def nameflags(f):
    dirs=(f.get("directoryLabel") or "").split("/")
    cat=[x.upper() for x in dirs if x.upper() in {"F1","M1","CR"}]
    fname=f.get("label") or f["dataFile"].get("filename")
    return cat,stage_tokens(fname)
def download(id,original=False):
    u=BASE+str(id)+("?format=original" if original else "")
    with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Antarctic-research-source-audit/1.0"}),timeout=60) as r:
        b=r.read(CAP+1)
    if len(b)>CAP:raise ValueError("size gate")
    return b
def checksum(b,c):
    if not isinstance(c,dict) or not c.get("value"):return False
    try:return hashlib.new(c["type"].replace("-","").lower(),b).hexdigest().lower()==c["value"].lower()
    except Exception:return False
def read_checked(f):
    d=f["dataFile"];assert f.get("restricted") is False
    attempts=[]
    for original in ([True,False] if d.get("contentType")=="text/tab-separated-values" else [False]):
        try:
            b=download(d["id"],original)
            c=(d.get("originalFileChecksum") or d.get("checksum")) if original else d.get("checksum")
            size=d.get("originalFileSize") if original else d.get("filesize")
            good=checksum(b,c) and (size is None or len(b)==size)
            attempts.append(dict(original=original,bytes=len(b),md5=md5(b),expected_size=size,checksum=c,verified=good))
            if good:return b,attempts
        except Exception as e:attempts.append(dict(original=original,error=repr(e),verified=False))
    return None,attempts
def safe_header(b):
    # Only emit known semantic labels/units found together on a candidate header
    # line; do not output arbitrary strings or coordinate records.
    t=b[:65536].decode("utf-8-sig",errors="replace")
    for l in t.splitlines()[:100]:
        z=l.lower()
        if ("latitude" in z or re.search(r"\blat\b",z)) and ("longitude" in z or re.search(r"\blon\b|\blong\b",z)):
            return sorted(set(re.findall(r"\b(?:date|time|datetime|latitude|longitude|lat|lon|long|altitude|depth|pressure|temperature|speed|hdop|pdop|satellites|acceleration|utc|fix|gps)\b",z)))
    return []
def inspect(f):
    d=f["dataFile"];name=f.get("label") or d.get("filename")
    b,attempts=read_checked(f)
    row=dict(id=d["id"],name=name,directory=f.get("directoryLabel"),original_name=d.get("originalFileName"),original_size=d.get("originalFileSize"),attempts=attempts,verified=b is not None)
    if b is None:return row
    if name.lower().endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            files=[m for m in z.infolist() if not m.is_dir() and "__MACOSX" not in m.filename and not Path(m.filename).name.startswith(".")]
            categories=collections.Counter()
            for m in files:
                parts=m.filename.split("/")
                cat=[x.upper() for x in parts[:-1] if x.upper() in {"F1","M1","CR"}]
                categories[(parts[0],"/".join(cat) or "unknown",Path(m.filename).suffix.lower())]+=1
            row["archive_roster"]=[dict(season=k[0],category=k[1],ext=k[2],n=n) for k,n in sorted(categories.items())]
            sel={}
            for m in sorted(files,key=lambda m:m.filename):
                if Path(m.filename).suffix.lower() in (".csv",".tab",".txt"):
                    key=Path(m.filename).suffix.lower()
                    sel.setdefault(key,m)
            row["header_samples"]=[]
            for ext,m in sel.items():
                with z.open(m) as x:h=safe_header(x.read(65536))
                row["header_samples"].append(dict(ext=ext,header=h))
    else:row["header"]=safe_header(b)
    return row
def main():
    a=source.audit(DOI);assert a["status"]=="PUBLIC_MANIFEST_VERIFIED" and a["license"]["name"]=="CC BY 4.0"
    u="https://data.indores.fr/api/datasets/:persistentId/?"+urllib.parse.urlencode({"persistentId":"doi:"+DOI})
    d,r=source.get(u);v=d["data"]["latestVersion"];assert v.get("versionState")=="RELEASED"
    files=v["files"];assert len(files)==307 and all(f.get("restricted") is False for f in files)
    names=collections.defaultdict(list);hashes=collections.defaultdict(list)
    stages=collections.Counter();conflicts=[];sel={}
    for f in files:
        b=f["dataFile"];n=f.get("label") or b["filename"];dr=f.get("directoryLabel") or "ROOT"
        k=(dr.split("/")[0],Path(n).suffix.lower());cat,tok=nameflags(f)
        rec=dict(id=b["id"],directory=dr,name=n)
        names[n.lower()].append(rec)
        if b.get("checksum",{}).get("value"):hashes[b["checksum"]["value"].lower()].append(rec)
        stages[(k[0],"/".join(cat) or "unknown",k[1])]+=1
        if cat and tok and set(tok)!=set(cat):conflicts.append(dict(**rec,directory_stage=cat,filename_tokens=tok))
        if k[1]==".zip" or (k[1] in (".tab",".txt",".csv") and n.lower()!="readme.txt"):
            sk=(k[0],k[1],b["id"] if k[1]==".zip" else 0)
            if b.get("filesize",CAP+1)<=CAP and (sk not in sel or n<(sel[sk].get("label") or sel[sk]["dataFile"]["filename"])):sel[sk]=f
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:sample=list(ex.map(inspect,sel.values()))
    result=dict(doi=DOI,manifest_receipt=r,n_files=len(files),stage_roster=[dict(season=k[0],stage=k[1],ext=k[2],n=n) for k,n in sorted(stages.items())],
                duplicate_names=[x for x in names.values() if len(x)>1],duplicate_checksums=[x for x in hashes.values() if len(x)>1],
                category_conflicts=conflicts,samples=sample,
                limits="File/header audit only. No individuals or outcomes; archive members not globally deduplicated yet. Do not infer stage for conflict cases; exact duplicate checksum groups require exclusion or documented resolution.")
    out=Path("out_qc");out.mkdir(exist_ok=True)
    (out/"petrel_gps_manifest_qc.json").write_text(json.dumps(result,indent=2,ensure_ascii=False))
    print("GPS_QC_SUMMARY",json.dumps({k:v for k,v in result.items() if k!="samples"},ensure_ascii=False),flush=True)
    for s in sample:print("GPS_QC_SAMPLE",json.dumps(s,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
