"""Audit the timestamp semantics of the pinned public Palmer CSV.
Aggregate metadata only; never shift source times or estimate biological effects.
"""
import collections
import hashlib
import io
import json
import sys
from pathlib import Path
import pandas as pd
import numpy as np
import requests

url="http://modata.ceoe.udel.edu/public/Antarctica_2020/SWARM_Penguin_CSVs/2019-20_Palmer_penguins.csv"
pin="31b39cb00e1ecf5b1299bf883bc3db8bf57ab0b38f7c3af5497adbe59ddfc031"
r=requests.get(url,timeout=(20,80),headers={"User-Agent":"Academic ecological source audit/1.0"})
if r.status_code!=200:
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    result={"status":"SOURCE_ACCESS_HOLD","http_status":r.status_code,"outcome_fitted":False,"time_modified":False}
    (out/"time_diagnosis.json").write_text(json.dumps(result,indent=2)+"\n")
    print("TIME_DIAGNOSIS "+json.dumps(result),flush=True)
    sys.exit(0)
raw=r.content
assert hashlib.sha256(raw).hexdigest()==pin, "source edition changed"
d=pd.read_csv(io.BytesIO(raw),dtype=str)
assert len(d)==164214
epoch=pd.to_datetime(pd.to_numeric(d["Seconds since 01-01-1970"],errors="coerce"),unit="s",utc=True,errors="coerce")
dep=pd.to_numeric(d["Dive Depth (m)"],errors="coerce")
valid=np.isfinite(dep)&(dep>=0)
printed=pd.to_datetime(d["Date"],format="mixed",utc=True,errors="coerce")
dd=(printed.dt.normalize()-epoch.dt.normalize()).dt.days
diff=(printed-epoch).dt.total_seconds()
def counts(s):
    return {str(k):int(v) for k,v in s.value_counts(dropna=False).items()}
result=dict(status="METADATA_ONLY",source_sha256=pin,rows=len(d),valid_depth_rows=int(valid.sum()),
            date_shapes=counts(d["Date"].fillna("").str.replace(r"\d","d",regex=True)),
            parsed=int(printed.notna().sum()),day_difference=counts(dd),
            depth_valid_day_difference=counts(dd[valid]),
            elapsed_seconds_top12=counts(diff.round(3)).copy(),
            outcome_fitted=False,time_modified=False)
result["elapsed_seconds_top12"]=dict(list(result["elapsed_seconds_top12"].items())[:12])
result["date_agreement_by_hour_offset"]={}
for h in range(-12,13):
    agree=(epoch+pd.Timedelta(hours=h)).dt.normalize()==printed.dt.normalize()
    result["date_agreement_by_hour_offset"][str(h)]=[int(agree.sum()),int((agree&valid).sum())]
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
(out/"time_diagnosis.json").write_text(json.dumps(result,indent=2)+"\n")
print("TIME_DIAGNOSIS "+json.dumps(result,separators=(",",":")),flush=True)
