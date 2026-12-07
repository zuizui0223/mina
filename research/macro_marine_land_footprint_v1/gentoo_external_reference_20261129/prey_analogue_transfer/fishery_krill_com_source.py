"""Immutable author-repository source audit; no effect or raw records exported."""
import hashlib, io, json, sys
from pathlib import Path
import pandas as pd
import numpy as np
import requests
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
base="https://raw.githubusercontent.com/dbahlburg/krillBehaviour/a3b104d6a9eafdf32b9bb55f85cfa5dc73f7b246/data/"
pins={"behaviourData.csv":("d7ce519c353c7462cb99cc508c7593d53f12b2fa",23859244),
"acousticsDepthInfo.csv":("a96f2a18c353486073c7df7a043ca070d6e9be62",1086137),
"cruiseLog.csv":("6cd5dcbe968212941329dd44706b27bfdab31a36",1429)}
res={}
for name,(sha,n) in pins.items():
    rec={"url":base+name,"expected_git_blob_sha1":sha,"expected_bytes":n}
    try:
        with requests.get(base+name,timeout=(20,90),stream=True,headers={"User-Agent":"Academic ecological source audit/1.0"}) as r:
            rec["http_status"]=r.status_code;r.raise_for_status()
            raw=bytearray()
            for b in r.iter_content(1048576):
                raw.extend(b)
                if len(raw)>n:raise ValueError("Source size changed")
        git=hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()
        assert git==sha and len(raw)==n,"Source git blob mismatch"
        rec.update(bytes=len(raw),git_blob_sha1=git,sha256=hashlib.sha256(raw).hexdigest())
        d=pd.read_csv(io.BytesIO(raw),dtype=str,sep=";" if name=="cruiseLog.csv" else ",",low_memory=False)
        rec.update(rows=len(d),columns=list(d.columns),nonmissing={str(k):int(v) for k,v in d.notna().sum().items()})
        if name=="behaviourData.csv":
            require={"localTime","date","lat","long","COM"}
            assert require<=set(d)
            t=pd.to_datetime(d.localTime,format="%Y-%m-%d %H:%M:%S",errors="coerce")
            # Source author script fixes UTC-3 (Etc/GMT+3).
            u=t.dt.tz_localize("Etc/GMT+3").dt.tz_convert("UTC")
            date=pd.to_datetime(d.date,errors="coerce")
            lat=pd.to_numeric(d.lat,errors="coerce");lon=pd.to_numeric(d.long,errors="coerce")
            valid=t.notna()&lat.between(-90,-45)&lon.between(-180,180)
            c=pd.to_numeric(d.COM,errors="coerce")
            rec["time_coordinate_audit"]={"parsed":int(t.notna().sum()),"valid":int(valid.sum()),
                "date_field_matches_local":int((date.dt.normalize()==t.dt.normalize()).sum()),
                "utc_min":str(u.min()),"utc_max":str(u.max()),"local_days":int(t.dt.date.nunique()),
                "distinct_time_position":int(pd.DataFrame({"t":t,"lat":lat,"lon":lon}).drop_duplicates().shape[0]),
                "finite_COM_on_valid_metadata":int((valid&np.isfinite(c)).sum()),
                "month_counts":{str(k):int(v) for k,v in u.dt.strftime("%Y-%m").value_counts().sort_index().items()},
                "time_zone_basis":"Original author force_tz(Etc/GMT+3), no overlap-optimized shift"}
        rec["status"]="VERIFIED_SOURCE_METADATA"
    except Exception as e:rec.update(status="HOLD",error=str(e)[:300])
    res[name]=rec
    print("COM_SOURCE "+json.dumps(rec,separators=(",",":")),flush=True)
report={"status":"METADATA_ONLY","files":res,"all_verified":all(v["status"]=="VERIFIED_SOURCE_METADATA" for v in res.values()),"effect_estimates_computed":False,"paired_support_verified":False}
(out/"source_receipt.json").write_text(json.dumps(report,indent=2)+"\n")
print("COM_GATE "+json.dumps(report,separators=(",",":")),flush=True)
