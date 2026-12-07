import hashlib, io, json, sys
from pathlib import Path
import pandas as pd
import requests
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
files=[("divescaledata.csv",4797348),("GLMMstats.R",4797349),("README.md",4797352)]
receipts=[]
for name,ident in files:
    url=f"https://datadryad.org/downloads/file_stream/{ident}"
    rec={"file":name,"url":url}
    try:
        r=requests.get(url,timeout=(15,60),headers={"User-Agent":"Academic ecological source audit/1.0"})
        rec["http_status"]=r.status_code
        r.raise_for_status()
        raw=r.content
        if len(raw)>2_000_000:raise ValueError("Unexpected source file size")
        rec.update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),content_type=r.headers.get("Content-Type"))
        if raw.lstrip().lower().startswith(b"<!doctype html") or "text/html" in str(rec["content_type"]).lower():raise ValueError("HTML instead of advertised source")
        if name.endswith(".csv"):
            d=pd.read_csv(io.BytesIO(raw),dtype=str)
            rec.update(rows=len(d),columns=list(d.columns))
            for col in ["BirdID","BoutID","ForagingBoutID"]:
                if col in d:rec[col+"_distinct_labels"]=int(d[col].nunique())
            for col in ["Stime","Etime","nFE","diveDur","maxDepth"]:
                if col in d:rec[col+"_nonmissing"]=int(d[col].notna().sum())
        rec["status"]="PUBLIC_SOURCE_READ"
    except Exception as ex:rec.update(status="HOLD",error=str(ex)[:300])
    receipts.append(rec)
    print("WATANABE_SOURCE "+json.dumps(rec,separators=(",",":")),flush=True)
result={"doi":"10.5061/dryad.1g1jwsv9n","files":receipts,"source_gate_pass":all(x["status"]=="PUBLIC_SOURCE_READ" for x in receipts),"effects_computed":False,"note":"No response magnitudes or raw records exported"}
(out/"source_receipt.json").write_text(json.dumps(result,indent=2)+"\n")
print("WATANABE_GATE "+json.dumps(result,separators=(",",":")),flush=True)
