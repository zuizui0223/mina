"""Read public file entries embedded in the original official catalogue.
Use the provider's ordinary RAMADDA entry/get path. No authentication.
"""
import hashlib,io,json,re,sys,zipfile
from pathlib import Path
from urllib.parse import quote,urlsplit
import requests,csv
archive=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
assert hashlib.sha256(archive.read_bytes()).hexdigest()=="a9b6a91e7889140c9fe8472119152223c1713bc9b49542503dd4b6457be9d14e"
sources={"wcb":{"id":"e85a9312-8531-4261-a2f6-1c58f40cfc71","files":{"cruises_data.csv":4792,"density_data.csv":2001363,"readme_fields.csv":2388}},
 "macaroni_mass":{"id":"694d1d07-da51-42b7-94b0-4404e50bdf99","files":{"bi_mac_fledging_weight.csv":125828}},
 "gentoo_mass":{"id":"41c6b474-241a-494d-83a0-e4e6c4a846da","files":{"gentoo_fledging_weights_2025.csv":103783}}}
receipt=[]
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for label,source in sources.items():
        html=z.read(label+"/catalogue.html").decode("utf-8")
        # The public entries array is JSON, not executable script.
        all_entries=[]
        for m in re.finditer(r"\bentries_[a-zA-Z0-9_]+\s*=\s*(\[)",html):
            arr,_=json.JSONDecoder().raw_decode(html[m.start(1):])
            all_entries.extend(arr)
        entries={e.get("filename"):e for e in all_entries if isinstance(e,dict) and e.get("isfile") is True and e.get("parent")==source["id"]}
        assert set(source["files"])<=set(entries),"public file metadata changed"
        for name,n in source["files"].items():
            e=entries[name];assert e["filesize"]==n and e["id"].startswith("synth:"+source["id"]+":")
            u="https://ramadda.data.bas.ac.uk/repository/entry/get/"+quote(name,safe="")+"?entryid="+quote(e["id"],safe="")
            rec={"source":label,"file":name,"catalogue_entry_id":e["id"],"catalogue_bytes":n,"url":u}
            try:
                with requests.get(u,timeout=(20,80),stream=True,headers={"User-Agent":"Academic ecological source audit/1.0"}) as r:
                    rec["http_status"]=r.status_code;rec["content_type"]=r.headers.get("Content-Type");r.raise_for_status()
                    raw=bytearray()
                    for b in r.iter_content(262144):
                        raw.extend(b)
                        if len(raw)>max(n+1000,2*n):raise ValueError("unexpected file length")
                rec["bytes"]=len(raw);rec["sha256"]=hashlib.sha256(raw).hexdigest()
                assert len(raw)==n,"provider-advertised size mismatch"
                text=raw.decode("utf-8-sig")
                assert not text.lstrip().lower().startswith(("<html","<!doctype"))
                d=csv.reader(io.StringIO(text));header=next(d);nr=sum(1 for row in d)
                (out/label).mkdir(exist_ok=True);(out/label/name).write_bytes(raw)
                rec.update(status="VERIFIED_LENGTH_AND_SCHEMA",header=header,rows=nr)
                if name=="readme_fields.csv":
                    # field definitions only, not biological observations
                    rec["field_documentation"]=text
            except Exception as ex:rec.update(status="HOLD",error=str(ex)[:300])
            receipt.append(rec)
            print("SG_PUBLIC_FILE "+json.dumps(rec,ensure_ascii=False,separators=(",",":")),flush=True)
result={"status":"SOURCE_ONLY","all_five_files_acquired":len(receipt)==5 and all(x["status"]=="VERIFIED_LENGTH_AND_SCHEMA" for x in receipt),"files":receipt,"response_effects_computed":False}
(out/"receipt.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
print("SG_PUBLIC_GATE "+json.dumps({k:v for k,v in result.items() if k!="files"},separators=(",",":")),flush=True)
