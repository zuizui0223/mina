"""Audit four published files from a fixed public record, not classifier code execution."""
import csv,hashlib,io,json,re,sys
from pathlib import Path
from urllib.parse import urlsplit
import requests
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
api="https://api.figshare.com/v2/articles/25231640/versions/1"
pins={"pred_df_cnn.csv":(45033709,3264506,"c02c23769b16e7ec1fff9c9465c44967"),
"pred_df_vnet.csv":(45033715,2943852,"3799f4f11c10c774b32faee68e982d91"),
"PenguinML_Functions_PAPER.py":(45033736,21808,"0b87adc9809f5b9df65b0c086a3bbf09"),
"PenguinML_Workflow_PAPER.py":(45033739,10577,"e6337e1ebd894d2cce3f7c662a2e623f")}
res={"source":api,"files":[],"effects_computed":False}
def fetch(url,cap):
    with requests.get(url,timeout=(20,60),stream=True,headers={"User-Agent":"Academic ecological source audit/1.0"}) as r:
        r.raise_for_status()
        b=bytearray()
        for c in r.iter_content(262144):
            b.extend(c)
            if len(b)>cap:raise ValueError("fixed byte cap exceeded")
        return bytes(b),r.status_code
try:
    raw,code=fetch(api,3_000_000);j=json.loads(raw)
    assert j["doi"]=="10.25375/uct.25231640.v1"
    res["license"]=j.get("license")
    files={f["name"]:f for f in j["files"]}
    for name,(fid,n,md5) in pins.items():
        r={"name":name,"file_id":fid}
        try:
            f=files[name];assert f["id"]==fid and f["size"]==n and f["computed_md5"]==md5
            u=f.get("downloadUrl") or f.get("download_url")
            if not u:raise ValueError("No advertised public download URL")
            if urlsplit(u).scheme!="https":raise ValueError("Not an HTTPS source URL")
            r["url"]=u
            b,status=fetch(u,n+1024)
            r.update(http_status=status,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
            assert len(b)==n and hashlib.md5(b).hexdigest()==md5,"published file hash mismatch"
            t=b.decode("utf-8-sig")
            if name.endswith(".csv"):
                reader=csv.reader(io.StringIO(t));header=next(reader)
                counts=[0]*len(header);nrows=0;bad=0
                id_fields=[i for i,h in enumerate(header) if re.search(r"^(id|bird|birdid|bird_id|animal|animalid|animal_id|deployment|deployment_id|penguin|penguin_id|file|filename|name|tag|tag_id|trip|individual|individual_id)$",h,re.I)]
                idsets={i:set() for i in id_fields}
                for row in reader:
                    if not row:continue
                    nrows+=1
                    if len(row)!=len(header):bad+=1;continue
                    for i,v in enumerate(row):
                        if v.strip().lower() not in ("","na","nan","null"):
                            counts[i]+=1
                            if i in idsets:idsets[i].add(v)
                r.update(rows=nrows,header=header,badwidth=bad,nonmissing=dict(zip(header,counts)),identity_distinct={header[i]:len(s) for i,s in idsets.items()})
                r["sequence_candidates"]=[h for h in header if re.search(r"date|time|dive|start|index|row|seq",h,re.I)]
            else:
                # Source code as text only; no executing it, no model access.
                ls=t.splitlines()
                matches=[{"line":i+1,"text":line.strip()[:400]} for i,line in enumerate(ls) if re.search(r"pred_df|read_csv|to_csv|PCE|dive.?num|dive.?id|time.?stamp|datetime|labelled|observed|annotat|video",line,re.I)]
                r["code_excerpts"]=matches[:90]
            r["status"]="VERIFIED_SOURCE"
        except Exception as e:r.update(status="HOLD",error=str(e)[:350])
        res["files"].append(r)
        print("SCHOOMBIE_FILE "+json.dumps(r,ensure_ascii=False,separators=(",",":")),flush=True)
    res["status"]="SOURCE_METADATA_ONLY"
except Exception as e:res.update(status="HOLD",error=str(e)[:350])
res["all_verified"]=len(res["files"])==4 and all(f["status"]=="VERIFIED_SOURCE" for f in res["files"])
(out/"receipt.json").write_text(json.dumps(res,indent=2,ensure_ascii=False)+"\n")
print("SCHOOMBIE_GATE "+json.dumps({k:v for k,v in res.items() if k!="files"},separators=(",",":")),flush=True)
