"""Source-only audit of Juarez Martinez et al. (2026) settlement dataset.
Official public Zenodo DOI 10.5281/zenodo.17642754. No outcome values,
climate fits, camera coordinate publication or execution of downloaded code.
Archive/schema audit distinguishes record metadata, actual file bytes and
eligibility; preserve errors as holds. Published article measures continuous
settlement onset, NOT clutch initiation. Previously audited Dryad image
annotations are not this data release.
"""
import hashlib,io,json,re,sys,zipfile,urllib.request,urllib.parse
from pathlib import Path
from collections import Counter
import pandas as pd
REC="17642754"
DOI="10.5281/zenodo."+REC
API="https://zenodo.org/api/records/"+REC
CAP=100*1024*1024
MAX_TOTAL=250*1024*1024
def fetch(url,cap=CAP):
    req=urllib.request.Request(url,headers={"User-Agent":"Academic reproducibility source audit (Python urllib)","Accept":"*/*"})
    with urllib.request.urlopen(req,timeout=90) as r:
        b=r.read(cap+1)
        if len(b)>cap:raise ValueError("Download exceeds frozen byte cap")
        return b,dict(url=url,final_host=urllib.parse.urlsplit(r.geturl()).hostname,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),content_type=r.headers.get("Content-Type"))
def clean(s):return re.sub(r"[^a-z0-9]","",str(s).lower())
ALIASES={
    "site":{"site","sitename","colony","colonyname","colonyid","location","locality"},
    "camera":{"camera","cameraid","cameraname","cam","camid","cameracode"},
    "species":{"species","spp","sp","penguin","penguinspecies","speciescode"},
    "year":{"year","season","seasonyear","breedingseason","studyyear","seasonstart","seasonend"},
    "lat":{"lat","latitude","collat","cameralat","colonylatitude","colonylat"},
    "lon":{"lon","long","longitude","collon","cameralon","colonylongitude","colonylon"},
    "settlement":{"settlement","settlementdate","settlementday","settlementdoy","settlementjulian","settlementjd","doysettlement","dateofsettlement","settled","arrival","arrivaldate","doy","julianday","julian","dayofyear","date"},
}
def audit_table(d):
    d=d.dropna(how="all")
    heads=[str(x) for x in d.columns]
    matches={k:[c for c in heads if clean(c) in v] for k,v in ALIASES.items()}
    counts={}
    for k in ("site","camera","species","year"):
        for c in matches[k]:
            x=d[c].dropna().astype(str).str.strip()
            vc=x[x!=""].value_counts()
            counts[c]=dict(n_unique=len(vc),n_nonempty=int(vc.sum()),categories={str(a):int(b) for a,b in vc.head(160).items()},truncated=len(vc)>160)
    # Report counts of nonempty date candidates only; do not read outcome values into logs.
    date_presence={c:int(d[c].notna().sum()) for c in matches["settlement"]}
    def one(k):
        return matches[k][0] if len(matches[k])==1 else None
    support=[]
    keys=[one(k) for k in ("site","camera","species","year") if one(k)]
    if one("species") and one("year") and (one("site") or one("camera")):
        z=d.dropna(subset=keys).groupby(keys,dropna=False).size()
        # No locations or date outcomes are output.
        support=[dict(zip(keys,map(str,key if isinstance(key,tuple) else (key,))),rows=int(n)) for key,n in z.items()]
    return dict(n_rows=len(d),headers=heads,matches=matches,category_counts=counts,date_candidate_nonmissing=date_presence,
        support=support[:1000],support_truncated=len(support)>1000,limits="Exact alias matches are candidates only; year, camera, colony, species, endpoint semantics require documentation.")
def inspect(name,b,depth=0):
    ext=Path(name).suffix.lower()
    row=dict(name=name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    try:
        if ext==".zip" and depth<2:
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                inf=[i for i in z.infolist() if not i.is_dir()]
                if len(inf)>1000 or sum(i.file_size for i in inf)>MAX_TOTAL:raise ValueError("Archive expansion cap")
                row["status"]="ZIP_READ"
                row["members"]=[inspect(i.filename,z.read(i),depth+1) for i in inf]
        elif ext in (".csv",".tsv",".tab",".txt",".dat"):
            if re.search(r"read.?me|metadata|description|codebook",name,re.I):
                row.update(status="DOCUMENTATION",text=b[:16000].decode("utf-8-sig",errors="replace"))
            else:
                try:d=pd.read_csv(io.BytesIO(b),sep=None,engine="python",encoding="utf-8-sig",dtype=str)
                except UnicodeDecodeError:d=pd.read_csv(io.BytesIO(b),sep=None,engine="python",encoding="latin1",dtype=str)
                row.update(status="SCHEMA_READ",**audit_table(d))
        elif ext in (".xlsx",".xls"):
            f=pd.ExcelFile(io.BytesIO(b))
            if len(f.sheet_names)>100:raise ValueError("Workbook sheet cap")
            row.update(status="WORKBOOK_READ",sheets=[dict(sheet=n,**audit_table(pd.read_excel(f,sheet_name=n,dtype=str))) for n in f.sheet_names])
        elif ext in (".md",".r",".py",".rmd",".json"):
            row["status"]="DOCUMENTATION_OR_CODE_NOT_EXECUTED"
            if re.search(r"read.?me|metadata|description|codebook",name,re.I):
                row["text"]=b[:16000].decode("utf-8",errors="replace")
        else:row["status"]="FORMAT_REVIEW_REQUIRED"
    except Exception as e:row.update(status="PARSE_HOLD",error=str(e)[:500])
    return row
def main(out):
    out.mkdir(exist_ok=True,parents=True)
    result=dict(doi=DOI,article="10.1111/1365-2656.70201",status="SOURCE_HOLD",files=[],limits="Source and schema audit only; settlement is continuous occupation onset. No response estimates, no independence or stage assumption.")
    try:
        b,r=fetch(API,5*1024*1024);z=json.loads(b)
        m=z.get("metadata",{});doi=z.get("doi") or m.get("doi")
        assert str(z.get("id"))==REC and (str(doi).lower()==DOI or str(z.get("conceptdoi")).lower()==DOI),"DOI or record mismatch"
        result.update(record_receipt=r,version_doi=doi,concept_doi=z.get("conceptdoi"),title=m.get("title"),description=m.get("description"),license=m.get("license"),access_right=m.get("access_right"),publication_date=m.get("publication_date"))
        assert m.get("access_right")=="open","Not explicitly open; do not retrieve"
        files=z.get("files",[])
        assert files and len(files)<=100 and sum(int(f.get("size",0)) for f in files)<=MAX_TOTAL,"File manifest absent or exceeds cap"
        result["manifest"]=[{k:f.get(k) for k in ("key","size","checksum")} for f in files]
        for f in files:
            name=f["key"];size=int(f["size"]);checksum=f["checksum"]
            if size>CAP:
                result["files"].append(dict(name=name,status="SIZE_HOLD"));continue
            url=f["links"].get("content") or f["links"].get("self")
            assert urllib.parse.urlsplit(url).scheme=="https" and urllib.parse.urlsplit(url).hostname=="zenodo.org","Unexpected file URL"
            try:
                raw,rr=fetch(url)
                assert len(raw)==size
                alg,expected=checksum.split(":",1)
                assert alg in ("md5","sha256") and hashlib.new(alg,raw).hexdigest()==expected,"Published checksum mismatch"
                result["files"].append(dict(receipt=rr,published_checksum=checksum,**inspect(name,raw)))
            except Exception as e:result["files"].append(dict(name=name,status="FILE_HOLD",error=str(e)[:500]))
        result["status"]="PUBLIC_MANIFEST_AND_FILE_AUDIT"
    except Exception as e:result["error"]=str(e)[:800]
    (out/"settlement_source_audit.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,default=str))
    print("SETTLEMENT_SOURCE_AUDIT",json.dumps(result,ensure_ascii=True,default=str),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]))
