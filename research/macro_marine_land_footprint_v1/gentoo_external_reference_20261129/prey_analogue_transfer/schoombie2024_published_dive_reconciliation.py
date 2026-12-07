"""Verify original archived observation key semantics; no capture rate or effect analysis."""
import hashlib,io,json,re,sys
from pathlib import Path
import numpy as np
import pandas as pd
import requests
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
files={
"cnn":(45033709,3264506,"c24cebc7a2ea85b5b95f8d4f6383b618a90b8f2e7fbc99677c4ee4c50b10af7f","c02c23769b16e7ec1fff9c9465c44967"),
"vnet":(45033715,2943852,"4351782e65bba444590816c5c5d5320c328bafa03af4e1d00ad0c38003b73562","3799f4f11c10c774b32faee68e982d91"),
"functions":(45033736,21808,"04743781d75c7158f1518d11ed15c7dfeb0b0b90aacd6038130d6fa636863831","0b87adc9809f5b9df65b0c086a3bbf09"),
"workflow":(45033739,10577,"384946cf0324207cad629b10befe290b6062f1de4cb2eadc69bfb3544822db6e","e6337e1ebd894d2cce3f7c662a2e623f")}
def emit(tag,d):print(tag+" "+json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":")),flush=True)
def fetch(k):
    fid,n,sha,md5=files[k]
    u="https://ndownloader.figshare.com/files/"+str(fid)
    with requests.get(u,timeout=(20,60),stream=True,headers={"User-Agent":"Academic ecological source audit/1.0"}) as r:
        r.raise_for_status();b=bytearray()
        for c in r.iter_content(262144):
            b.extend(c)
            if len(b)>n:raise ValueError("Source length changed")
    assert len(b)==n and hashlib.sha256(b).hexdigest()==sha and hashlib.md5(b).hexdigest()==md5
    return bytes(b)
def counts(s):return {str(k):int(v) for k,v in s.value_counts(dropna=False).items()}

try:
    result={}
    for name in ("cnn","vnet"):
        d=pd.read_csv(io.BytesIO(fetch(name)),dtype={"TagID":str,"vid":str,"dset":str,"dive_id":str})
        assert d[["TagID","dive_id"]].duplicated().sum()==0
        x=d.dive_id.str.rsplit("_",n=1)
        assert (x.str[0]==d.TagID).all() and x.str[-1].str.fullmatch(r"\d+").all()
        d["suffix"]=x.str[-1].astype(int)
        for k in ("dive_dur","dive_max_depth"):
            d[k]=pd.to_numeric(d[k],errors="raise");assert np.isfinite(d[k]).all()
        assert (d.dive_dur>0).all()
        full=np.ones(len(d),dtype=bool);deep=(d.dive_dur>10)&(d.dive_max_depth>2)
        def summarize(a):
            pairs=0;groups=0;eligible_tags=set();bytag={}
            for (tag,vid),g in a.groupby(["TagID","vid"]):
                nums=np.sort(g.suffix.unique());n=int((np.diff(nums)==1).sum())
                pairs+=n;groups+=int(n>=20);bytag[tag]=bytag.get(tag,0)+n
            return {"rows":len(a),"n_tags":int(a.TagID.nunique()),"summed_duration_hours":float(a.dive_dur.sum()/3600),
                "split_rows":counts(a.dset),"candidate_same_video_adjacent_ids":pairs,
                "n_tags_with_ge20_candidates":sum(v>=20 for v in bytag.values()),
                "duration_quantiles_s":{str(k):float(v) for k,v in a.dive_dur.quantile([0,.25,.5,.75,1]).items()} if len(a) else {},
                "depth_quantiles_m":{str(k):float(v) for k,v in a.dive_max_depth.quantile([0,.25,.5,.75,1]).items()} if len(a) else {}}
        result[name]={"full":summarize(d[full]),"surface_class":summarize(d[~deep]),"deeper_longer_class":summarize(d[deep])}
        assert result[name]["full"]["rows"]==result[name]["surface_class"]["rows"]+result[name]["deeper_longer_class"]["rows"]
    outdata={"status":"PUBLISHED_CLASS_GEOMETRY_ONLY","source_published_dives":3184,"source_published_approx_dive_hours":59,"tables":result,"observation_visibility_verified":False,"effect_estimates_computed":False}
except Exception as e:
    outdata={"status":"HOLD","error":str(e)[:300],"effect_estimates_computed":False}
(out/"receipt.json").write_text(json.dumps(outdata,indent=2,allow_nan=False)+"\n")
emit("SCHOOMBIE_PUBLISHED_DIVE_RECONCILIATION",outdata)
