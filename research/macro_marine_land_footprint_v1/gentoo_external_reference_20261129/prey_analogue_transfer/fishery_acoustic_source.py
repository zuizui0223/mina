"""Verify and inventory published processed acoustic archive without fitting or dumping raw rows."""
import csv,hashlib,io,json,re,sys,zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests

out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
name="predatorEncountersWorkflowAndScripts.zip"
url="https://zenodo.org/records/15374707/files/"+name+"?download=1"
expected="525d4f40ad71373c462350afee6c91e2"
path=Path(sys.argv[2])/name
rec={"doi":"10.5281/zenodo.15374707","file":name,"url":url,"expected_md5":expected,
     "outcome_fitted":False,"source_admission":False}
def log(tag,v):print(tag+" "+json.dumps(v,ensure_ascii=False,separators=(",",":")),flush=True)
try:
    m=hashlib.md5();s=hashlib.sha256();n=0
    with requests.get(url,stream=True,timeout=(30,120),headers={"User-Agent":"Academic ecological source audit/1.0"}) as r:
        rec["http_status"]=r.status_code
        rec["content_type"]=r.headers.get("Content-Type")
        r.raise_for_status()
        with path.open("wb") as f:
            for b in r.iter_content(1048576):
                n+=len(b)
                if n>650_000_000:raise ValueError("Archive exceeds fixed size cap")
                f.write(b);m.update(b);s.update(b)
    rec.update(bytes=n,md5=m.hexdigest(),sha256=s.hexdigest())
    if rec["md5"]!=expected:raise ValueError("Publisher MD5 mismatch")
    rec["status"]="VERIFIED_ORIGINAL_ARCHIVE"
    log("FISHERY_SOURCE",rec)
    with zipfile.ZipFile(path) as z:
        entries=[{"path":i.filename,"bytes":i.file_size,"compressed_bytes":i.compress_size,"crc32":f"{i.CRC:08x}"} for i in z.infolist() if not i.is_dir()]
        tables=[];docs=[]
        for i in z.infolist():
            if i.is_dir():continue
            n=i.filename.lower()
            if re.search(r"\.(csv|tsv|txt)$",n) and i.file_size>0:
                try:
                    with z.open(i) as f:raw=f.read(8192)
                    a=raw.decode("utf-8-sig",errors="replace").splitlines()
                    if a:
                        line=a[0][:4000]
                        delimiter="\t" if "\t" in line else ";" if line.count(";")>line.count(",") else ","
                        header=next(csv.reader([line],delimiter=delimiter))
                        tables.append({"path":i.filename,"header":header,"size":i.file_size})
                except Exception as e:tables.append({"path":i.filename,"hold":str(e)[:200]})
            if re.search(r"\.(r|py|rmd|md|ipynb)$",n) and i.file_size<=1_500_000 and len(docs)<80:
                try:
                    text=z.read(i).decode("utf-8",errors="replace")
                    # Code and explanatory documentation only; do not print data rows.
                    lines=[l.strip()[:350] for l in text.splitlines() if re.search(r"read[._]?(csv|table|rds|rdata|parquet|netcdf|nc)|load\(|fread|read_file|readRDS|\.gpkg|\.shp|effort|predator|krill|echogram|swarm|depth",l,re.I)]
                    docs.append({"path":i.filename,"relevant_lines":lines[:35]})
                except Exception as e:docs.append({"path":i.filename,"hold":str(e)[:200]})
        # Entire verified ZIP hash covers its members; selected headers are inventory only.
        result={"source":rec,"member_count":len(entries),"total_uncompressed_bytes":sum(x["bytes"] for x in entries),
            "members":entries,"table_headers":tables,"documentation":docs,
            "status":"INVENTORY_ONLY","prey_predator_common_support_verified":False,"outcome_fitted":False}
        (out/"inventory.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
        log("FISHERY_INVENTORY",{"member_count":len(entries),"total_uncompressed_bytes":result["total_uncompressed_bytes"],
              "tables":tables[:50],"candidate_members":[x for x in entries if re.search(r"\.(rds|rdata|csv|parquet|gpkg|shp|nc|feather|pkl|npz|mat|h5|zip|tif|xlsx)$",x["path"],re.I)][:100],
              "code_files":[x["path"] for x in docs],"status":"INVENTORY_ONLY"})
        for d in docs[:12]:log("FISHERY_DOC",{"path":d["path"],"lines":d.get("relevant_lines",[])[:18]})
except Exception as ex:
    rec.update(status="SOURCE_ACCESS_OR_SCHEMA_HOLD",error=str(ex)[:500])
    log("FISHERY_HOLD",rec)
    (out/"hold.json").write_text(json.dumps(rec,indent=2)+"\n")
finally:
    if path.exists():path.unlink()
