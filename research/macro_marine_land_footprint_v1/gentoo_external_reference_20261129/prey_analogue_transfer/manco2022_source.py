"""Download two publicly advertised Manco source files once, inspect metadata only."""
import csv,hashlib,io,json,re,sys
from pathlib import Path
import requests
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
files={"ChinstrapForagingDiveOutcomesVariables.csv":"https://datadryad.org/downloads/file_stream/1555935","README_file.txt":"https://datadryad.org/downloads/file_stream/1555936"}
receipts=[]
for name,url in files.items():
    rec={"name":name,"url":url}
    try:
        with requests.get(url,stream=True,timeout=(20,60),headers={"User-Agent":"Academic ecological source audit/1.0"}) as r:
            rec.update(http_status=r.status_code,content_type=r.headers.get("Content-Type"),final_url=r.url)
            r.raise_for_status()
            b=bytearray()
            for c in r.iter_content(65536):
                b.extend(c)
                if len(b)>2_000_000:raise ValueError("Fixed source size cap exceeded")
        raw=bytes(b);rec.update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        txt=raw.decode("utf-8-sig")
        if txt.lstrip().lower().startswith(("<!doctype","<html")):raise ValueError("HTML rather than advertised data file")
        if name.endswith(".csv"):
            rows=csv.reader(io.StringIO(txt))
            header=next(rows)
            if len(header)<2:raise ValueError("Not a valid multi-column CSV")
            nrows=0;badwidth=0;nonmissing=[0]*len(header)
            for row in rows:
                if not row:continue
                nrows+=1
                if len(row)!=len(header):badwidth+=1;continue
                for i,v in enumerate(row):
                    if v.strip().lower() not in ("","na","nan","null"):nonmissing[i]+=1
            rec.update(header=header,rows=nrows,badwidth=badwidth,nonmissing=dict(zip(header,nonmissing)))
            rec["identity_candidates"]=[h for h in header if re.search(r"bird|animal|individual|deploy|tag|logger|^id$|trip",h,re.I)]
            rec["sequence_candidates"]=[h for h in header if re.search(r"date|timestamp|start|clock|dive.?id|dive.?num|dive.?no|sequence|dive.?index",h,re.I)]
            # File has been read; raw rows remain runner-local.
        else:
            # Source documentation only, no raw observation rows.
            rec["readme"]=txt
        rec["status"]="FILE_BYTES_VERIFIED"
    except Exception as exc:
        rec.update(status="SOURCE_HOLD",error=str(exc)[:350])
    receipts.append(rec)
    print("MANCO_FILE "+json.dumps(rec,ensure_ascii=False,separators=(",",":")),flush=True)
d={"status":"SOURCE_METADATA_ONLY","doi":"10.5061/dryad.x69p8czmk","files":receipts,"both_files_verified":all(x["status"]=="FILE_BYTES_VERIFIED" for x in receipts),"chronology_verified":False,"effect_estimates_computed":False}
(out/"manco_source_receipt.json").write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
print("MANCO_GATE "+json.dumps({k:v for k,v in d.items() if k!="files"},separators=(",",":")),flush=True)
