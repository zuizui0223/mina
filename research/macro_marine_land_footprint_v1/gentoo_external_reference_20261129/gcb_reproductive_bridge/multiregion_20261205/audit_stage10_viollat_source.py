"""Bounded public Zenodo source audit. Never run author models or report outcomes."""
import csv, hashlib, io, json, re, sys, tarfile, tempfile, zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse
import requests
import numpy as np
import pandas as pd

DOI="10.5281/zenodo.10953627"
RECORD="https://zenodo.org/api/records/10953627"
CAP=35_000_000
EXPCAP=100_000_000
YEAR_NAMES={"year","years","season","seasons","annee","annees","an","seasonstart","breedingseason"}
def norm(x):return re.sub(r"[^a-z0-9]","",str(x).lower())
def get(url,cap=CAP):
    with requests.get(url,headers={"User-Agent":"academic-reproducibility-source-audit/1.0"},timeout=(10,25),stream=True) as r:
        rec=dict(url=url,http=r.status_code,content_type=r.headers.get("Content-Type"),final_host=urlparse(r.url).hostname)
        if r.status_code!=200:return None,rec
        b=bytearray()
        for c in r.iter_content(65536):
            b.extend(c)
            if len(b)>cap:raise ValueError("byte cap")
        rec.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
        return bytes(b),rec
def year(v):
    s=str(v).strip()
    m=re.fullmatch(r"((?:19|20)\d{2})(?:\.0+)?",s)
    if m:return int(m.group(1))
    m=re.fullmatch(r"((?:19|20)\d{2})\s*[-/]\s*(\d{2}|\d{4})",s)
    if m:
        y=int(m[1]);z=int(m[2])
        if (z==y+1 if len(m[2])==4 else z==(y+1)%100):return y
    return None
def field_role(c):
    q=norm(c)
    # Only literal documented candidate count names; no assumed mapping.
    if q in ("ya","yp","nad","npair","npairs","nchick","nchicks","adults","pairs","breedingpairs","chicks","fledglings","adelie","adeliepairs","adeliechicks","countad","countchick","countpairs","countchicks","nests","breedingnests") or re.search(r"adelie|pygoscelis|breedingpair|fledgling|crech",q):
        return True
    return False
def tab(frame):
    cols=[str(c) for c in frame.columns]
    o=dict(rows=len(frame),columns=cols,possible_count_fields=[x for x in cols if field_role(x)])
    yearcols=[c for c in frame.columns if norm(c) in YEAR_NAMES]
    if len(yearcols)!=1:return o
    yy=frame[yearcols[0]].map(year);o["year_field"]=str(yearcols[0]);o["year_parse_count"]=int(yy.notna().sum())
    o["year_labels"]=sorted({int(x) for x in yy.dropna()})
    mask=yy.between(2005,2018)
    cands=[c for c in frame.columns if field_role(c)]
    # Field presence only for explicitly named candidate columns; no count values or ratios.
    def present(x):
        if pd.isna(x):return False
        return str(x).strip().lower() not in ("","na","nan","none","null","n/a","-")
    if cands:
        o["window_field_presence"]={str(c):int(frame.loc[mask,c].map(present).sum()) for c in cands}
        o["target_year_field_presence"]={str(y):{str(c):int(frame.loc[yy==y,c].map(present).sum()) for c in cands} for y in (2013,2016)}
    return o
def inspect_r(b,n):
    try:
        import rdata
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/PurePosixPath(n).name;path.write_bytes(b)
            v=rdata.read_rds(path) if n.lower().endswith(".rds") else rdata.read_rda(path)
        def inventory(v,level=0):
            if level>3:return {"type":type(v).__name__}
            if isinstance(v,pd.DataFrame):return {"type":"DataFrame",**tab(v)}
            if isinstance(v,dict):return {"type":"mapping","objects":{str(k):inventory(w,level+1) for k,w in list(v.items())[:100]}}
            if isinstance(v,(list,tuple)):return {"type":type(v).__name__,"length":len(v),"members":[inventory(w,level+1) for w in v[:20]]}
            if hasattr(v,"shape"):
                d={"type":type(v).__name__,"shape":list(v.shape)}
                if hasattr(v,"dims"):d["dimension_names"]=[str(x) for x in v.dims]
                return d
            return {"type":type(v).__name__}
        return inventory(v)
    except Exception as e:return {"status":"R_OBJECT_PARSER_HOLD","error_type":type(e).__name__}
def inspect_code(b):
    t=b.decode("utf-8",errors="replace")
    # Extract only documented file references and assignment identifiers. Never emit whole lines.
    files=sorted(set(re.findall(r"""["']([^"'\n]{1,180}\.(?:csv|txt|tsv|rds|rdata|rda|xlsx?))["']""",t,re.I)))
    names=sorted(set(re.findall(r"(?m)^\s*([A-Za-z][A-Za-z0-9_.]*)\s*(?:<-|=(?!=))",t)))
    return dict(referenced_source_files=files[:150],assignment_names=names[:180],note="Code not executed; names not sufficient for endpoint mapping.")
def examine(n,b,out,depth=0,state=None):
    state["expanded"]+=len(b)
    if state["expanded"]>EXPCAP:raise ValueError("expanded cap")
    e=dict(member=n,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    out.append(e)
    low=n.lower()
    try:
        if depth<2 and low.endswith(".zip") and zipfile.is_zipfile(io.BytesIO(b)):
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                assert sum(m.file_size for m in z.infolist())+state["expanded"]<=EXPCAP
                assert z.testzip() is None
                for m in z.infolist():
                    if not m.is_dir():examine(n+"::"+m.filename,z.read(m),out,depth+1,state)
        elif depth<2 and low.endswith((".tar.gz",".tgz",".tar")):
            with tarfile.open(fileobj=io.BytesIO(b),mode="r:*") as z:
                mm=[x for x in z.getmembers() if x.isfile()]
                assert sum(x.size for x in mm)+state["expanded"]<=EXPCAP
                for m in mm:examine(n+"::"+m.name,z.extractfile(m).read(),out,depth+1,state)
        elif low.endswith((".csv",".tsv",".txt")):
            if len(b)<100:return
            d=pd.read_csv(io.BytesIO(b),sep=None,engine="python",dtype=str,keep_default_na=False)
            if d.shape[1]>200:raise ValueError("unresolved table")
            # Fail closed if a header appears numeric (possibly headerless values).
            if any(re.fullmatch(r"[+\-]?\d+(?:[.,]\d+)?",str(c).strip()) for c in d.columns):
                e["status"]="POSSIBLE_HEADERLESS_TABLE_HOLD";return
            e["table"]=tab(d)
        elif low.endswith(".xlsx"):
            xl=pd.ExcelFile(io.BytesIO(b))
            e["sheets"]=[]
            for sn in xl.sheet_names:
                f=pd.read_excel(xl,sheet_name=sn,dtype=str)
                if any(re.fullmatch(r"[+\-]?\d+(?:[.,]\d+)?",str(c).strip()) for c in f.columns):continue
                e["sheets"].append({"sheet":sn,**tab(f)})
        elif low.endswith((".rdata",".rda",".rds")):e["r_objects"]=inspect_r(b,n)
        elif low.endswith((".r",".rmd",".jags",".bug")):e["code_inventory"]=inspect_code(b)
    except Exception as exc:e["status"]="SCHEMA_OR_ARCHIVE_HOLD";e["error_type"]=type(exc).__name__
def main():
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
    res=dict(status="SOURCE_ACCESS_HOLD",doi=DOI,outcome_magnitudes_exported=False,models_fitted=False,eligible_matched_regions_verified=0)
    try:
        b,r=get("https://api.datacite.org/dois/"+DOI,2_000_000);res["datacite_receipt"]=r
        if b:
            d=json.loads(b)["data"]["attributes"]
            assert d["doi"].casefold()==DOI
            res["datacite"]={k:d.get(k) for k in ("titles","url","rightsList","relatedIdentifiers")}
    except Exception as e:res["datacite_error_type"]=type(e).__name__
    try:
        b,r=get(RECORD,2_000_000);res["record_receipt"]=r
        if b:
            d=json.loads(b);m=d["metadata"]
            identifiers={str(d.get("doi","")).lower(),str(d.get("conceptdoi","")).lower(),str(m.get("doi","")).lower()}
            assert DOI in identifiers,identifiers
            res["record"]=dict(id=d.get("id"),doi=d.get("doi"),conceptdoi=d.get("conceptdoi"),title=m.get("title"),license=m.get("license"),access_right=m.get("access_right"))
            entries=d.get("files",[])
            res["files"]=[{k:f.get(k) for k in ("key","size","checksum","links")} for f in entries]
            assert m.get("access_right")=="open","record not verified openly accessible"
            targets=[f for f in entries if str(f.get("key","")).lower().endswith((".zip",".tar.gz",".tgz",".tar",".csv",".tsv",".txt",".xlsx",".rda",".rdata",".rds",".r",".rmd",".jags",".bug"))]
            assert sum(int(f.get("size",0)) for f in targets)<=CAP
            inventory=[];receipts=[];state={"expanded":0}
            for f in targets:
                name=f["key"];u=f.get("links",{}).get("self") or f.get("links",{}).get("download")
                assert u and urlparse(u).hostname=="zenodo.org"
                raw,rec=get(u);receipts.append({"file":name,**rec})
                if raw is None:continue
                assert len(raw)==int(f["size"])
                algo,digest=f["checksum"].split(":",1);assert hashlib.new(algo,raw).hexdigest()==digest
                examine(name,raw,inventory,state=state)
            res.update(status="SOURCE_SCHEMA_INSPECTED" if inventory else "SOURCE_PAYLOAD_HOLD",payload_receipts=receipts,inventory=inventory)
    except Exception as e:res["record_or_payload_error_type"]=type(e).__name__
    res["boundary"]="No modeled rates, biological effects, inferred missing-year values, or automatic source substitution. Candidate field presence does not establish same-footprint endpoint or eligibility."
    (out/"receipt.json").write_text(json.dumps(res,indent=2,ensure_ascii=False,allow_nan=False,default=str)+"\n")
    print("STAGE10_SOURCE",json.dumps(res,ensure_ascii=False,default=str)[:35000],flush=True)
if __name__=="__main__":main()
