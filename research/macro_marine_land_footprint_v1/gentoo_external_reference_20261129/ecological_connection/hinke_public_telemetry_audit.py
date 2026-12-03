"""Public article supplement source audit; no animal distances or response fits.
Hinke et al. 2017 PLoS ONE, DOI 10.1371/journal.pone.0170132; authors publish
S1 Data ZIP under the article's CC0 statement. This is the published subset,
not a workaround for the separate restricted NOAA telemetry accession.
Verify bytes, enumerate safe archive members, read schema and category support.
Keep original (raw vs SSM) provenance separate, no inferred breeding stage
from calendar date, no equivalence of Argos and GPS. No raw data redistribution.
"""
import csv,hashlib,io,json,re,urllib.request,urllib.parse,zipfile
from collections import Counter
from pathlib import Path,PurePosixPath
import pandas as pd
URL="https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0170132.s001&type=supplementary"
CAP=150_000_000
def get():
    req=urllib.request.Request(URL,headers={"User-Agent":"Antarctic-research-source-audit/1.0","Accept":"application/zip,application/octet-stream,*/*"})
    with urllib.request.urlopen(req,timeout=120) as f:
        b=f.read(CAP+1)
        receipt=dict(request=URL,final=f.geturl(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),content_type=f.headers.get("Content-Type"))
    assert len(b)<=CAP and zipfile.is_zipfile(io.BytesIO(b)),"public supplement not a bounded ZIP"
    return b,receipt
def norm(x):return re.sub(r"[^a-z0-9]","",str(x).lower())
CATS={"species":{"species","sp","spp","speciescode","taxon","animaltype"},
      "site":{"site","colony","location","deploymentsite","taggingsite","rookery"},
      "stage":{"stage","breedingstage","breedstage","breedingstatus","reproductivestage","breedingperiod"},
      "season":{"season","breedingseason","year","deploymentyear","tagyear"},
      "sex":{"sex","gender"},"device":{"device","tagtype","tagmodel","instrument","devicetype","datatype","tag"},
      "id":{"id","ptt","pttid","animalid","individualid","deploymentid","deployid","tagid","birdid","trackid"},
      "time":{"date","datetime","timestamp","datetimeutc","datetimeloc","dategmt","timegmt","locationdate","utcdatetime","time","dateandtime"}}
def parse(b,name):
    ext=Path(name).suffix.lower()
    if ext not in {".csv",".txt",".tsv",".tab"}:return dict(status="FORMAT_PENDING")
    if b"\x00" in b[:1024]:return dict(status="BINARY_OR_NONSTANDARD")
    t=None
    for enc in ("utf-8-sig","cp1252"):
        try:t=b.decode(enc);break
        except UnicodeDecodeError:pass
    if t is None:return dict(status="ENCODING_HOLD")
    if re.search(r"read.?me|data.?dictionary",name,re.I):
        return dict(status="DOCUMENTATION",text=t[:18000])
    sample=t[:16384]
    try:
        dialect=csv.Sniffer().sniff(sample,delimiters=",\t;|")
        sep=dialect.delimiter
    except csv.Error:return dict(status="DELIMITER_HOLD")
    try:d=pd.read_csv(io.StringIO(t),sep=sep,dtype=str,keep_default_na=False,low_memory=False,on_bad_lines="error")
    except Exception as e:return dict(status="PARSE_HOLD",error=type(e).__name__)
    headers=list(d.columns)
    matches={k:[h for h in headers if norm(h) in aliases] for k,aliases in CATS.items()}
    # Audit only explicit categorical metadata. No locations/response values.
    counts={}
    for k in ("species","site","stage","season","sex","device"):
        for h in matches[k]:
            if d[h].nunique()<=100:counts[h]={str(a):int(v) for a,v in d[h].value_counts(dropna=False).items()}
    support=[]
    if len(matches["id"])==1:
        idcol=matches["id"][0]
        keep=[matches[k][0] for k in ("site","species","stage","season","device") if len(matches[k])==1 and d[matches[k][0]].nunique()<=100]
        z=d[[idcol,*keep]].drop_duplicates()
        z=z[z[idcol].str.strip()!=""]
        if keep and len(z)<=100000:
            for key,dd in z.groupby(keep,dropna=False,sort=True):
                key=(key,) if len(keep)==1 and not isinstance(key,tuple) else tuple(key)
                support.append(dict(categories=dict(zip(keep,key)),n_ids=int(dd[idcol].nunique())))
        nids=int(d.loc[d[idcol].str.strip()!="",idcol].nunique())
    else:nids=None
    return dict(status="SCHEMA_READ",n_rows=len(d),headers=headers,matched_fields=matches,category_counts=counts,n_unique_candidate_ids=nids,explicit_category_support=support[:300],support_truncated=len(support)>300,
                limits="Identifier counts are not confirmed independent deployments; no time or stage inference.")
def main():
    out=Path("out_hinke");out.mkdir(exist_ok=True)
    result=dict(doi="10.1371/journal.pone.0170132.s001",status="SOURCE_HOLD",members=[])
    try:
        b,receipt=get();result.update(status="ARCHIVE_VERIFIED",receipt=receipt)
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            members=[m for m in z.infolist() if not m.is_dir() and "__MACOSX" not in m.filename]
            assert len(members)<3000 and sum(m.file_size for m in members)<=600_000_000
            for m in members:
                path=PurePosixPath(m.filename)
                assert not path.is_absolute() and ".." not in path.parts
                row=dict(name=m.filename,bytes=m.file_size,crc32=hex(m.CRC))
                if m.file_size<=80_000_000:
                    raw=z.read(m);row["sha256"]=hashlib.sha256(raw).hexdigest()
                    row.update(parse(raw,m.filename))
                else:row["status"]="MEMBER_SIZE_HOLD"
                result["members"].append(row)
    except Exception as e:result.update(status="SOURCE_HOLD",error=repr(e))
    result["limits"]="Published supplement only. No ecological outcomes or track-derived distances calculated; stage/season/location identity must be audited before a new test."
    (out/"hinke_source_audit.json").write_text(json.dumps(result,indent=2,ensure_ascii=False))
    print("HINKE_SOURCE_AUDIT",json.dumps(result,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
