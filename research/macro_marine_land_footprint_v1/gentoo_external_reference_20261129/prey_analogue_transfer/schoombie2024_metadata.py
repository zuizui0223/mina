"""Inventory alternative published annotated-capture metadata, not a fit."""
import json,sys,hashlib
from pathlib import Path
import requests
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
url="https://api.figshare.com/v2/articles/25231640"
r={"url":url,"effects_computed":False,"raw_dive_series_acquired":False}
try:
    with requests.get(url,timeout=(15,30),stream=True) as h:
        r["http_status"]=h.status_code;h.raise_for_status()
        b=bytearray()
        for chunk in h.iter_content(65536):
            b.extend(chunk)
            if len(b)>2_000_000:raise ValueError("metadata exceeds cap")
    obj=json.loads(b);assert str(obj.get("id"))=="25231640" and "10.25375/uct.25231640" in str(obj.get("doi"))
    r.update(status="PUBLIC_METADATA",sha256=hashlib.sha256(b).hexdigest(),title=obj.get("title"),doi=obj.get("doi"),description=obj.get("description"),license=obj.get("license"),files=[{k:f.get(k) for k in ("id","name","size","downloadUrl","computed_md5")} for f in obj.get("files",[])])
except Exception as ex:r.update(status="SOURCE_METADATA_HOLD",error=str(ex)[:350])
(out/"inventory.json").write_text(json.dumps(r,indent=2,ensure_ascii=False)+"\n")
print("SCHOOMBIE_METADATA "+json.dumps(r,ensure_ascii=False,separators=(",",":")),flush=True)
