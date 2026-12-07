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
def inspect(d):
    cols=["TagID","vid","dset","dive_id","PCE_exp","dive_dur","dive_max_depth"]
    assert set(cols)<=set(d)
    d=d[cols].copy()
    assert not d.isna().any().any()
    for c in ["PCE_exp","dive_dur","dive_max_depth"]:d[c]=pd.to_numeric(d[c],errors="raise")
    assert np.isfinite(d[["PCE_exp","dive_dur","dive_max_depth"]]).all().all()
    ids=d.dive_id.astype(str);tags=d.TagID.astype(str)
    prefix=ids.str.rsplit("_",n=1).str[0]
    suffix=ids.str.rsplit("_",n=1).str[-1]
    matched=(prefix==tags)&suffix.str.fullmatch(r"\d+")
    d["suffix"]=pd.to_numeric(suffix.where(matched),errors="coerce")
    key=["TagID","dive_id"]
    z=d.groupby(key,dropna=False).agg(n=("vid","size"),vids=("vid","nunique"),dsets=("dset","nunique"),
        labels=("PCE_exp","nunique"),duration=("dive_dur","nunique"),depth=("dive_max_depth","nunique"))
    unique_keys=d[key].drop_duplicates()
    v=d.groupby(["TagID","vid"],dropna=False)
    md=[]
    for (tag,vid),g in v:
        num=np.sort(g.suffix.dropna().unique())
        md.append({"n_unique_dive":int(len(num)),"n_adjacent":int((np.diff(num)==1).sum()) if len(num)>1 else 0})
    bytag=[]
    for tag,g in d.groupby("TagID",dropna=False):
        nums=np.sort(g.suffix.dropna().unique())
        bytag.append({"n_dive":int(len(nums)),"n_adjacent":int((np.diff(nums)==1).sum()) if len(nums)>1 else 0})
    report={"rows":len(d),"n_tags":int(d.TagID.nunique()),"n_vid":int(d.vid.nunique()),"vid_row_counts":counts(d.vid),
       "dset_row_counts":counts(d.dset),"n_unique_tag_dive":len(unique_keys),"n_unique_tag_vid_dive":int(d[["TagID","vid","dive_id"]].drop_duplicates().shape[0]),
       "n_unique_tag_vid_dset_dive":int(d[["TagID","vid","dset","dive_id"]].drop_duplicates().shape[0]),
       "n_duplicate_extra_tag_vid_dset_dive":int(d[["TagID","vid","dset","dive_id"]].duplicated().sum()),
       "n_source_keys_multiple_vid":int((z.vids>1).sum()),"n_source_keys_multiple_dset":int((z.dsets>1).sum()),
       "n_source_keys_label_conflict":int((z.labels>1).sum()),"n_source_keys_duration_conflict":int((z.duration>1).sum()),"n_source_keys_depth_conflict":int((z.depth>1).sum()),
       "source_key_multiplicity_histogram":counts(z.n),"n_rows_exact_tag_prefix_integer_suffix":int(matched.sum()),
       "invalid_label_rows":int((d.PCE_exp<0).sum()),"nonpositive_duration_rows":int((d.dive_dur<=0).sum()),"negative_depth_rows":int((d.dive_max_depth<0).sum()),
       "candidate_suffix_pairs_within_tag_vid":sum(x["n_adjacent"] for x in md),"candidate_tag_vid_groups_ge20":sum(x["n_adjacent"]>=20 for x in md),
       "candidate_suffix_pairs_within_tag":sum(x["n_adjacent"] for x in bytag),"candidate_tags_ge20":sum(x["n_adjacent"]>=20 for x in bytag),
       "per_tag_unique_dive_range":[min(x["n_dive"] for x in bytag),max(x["n_dive"] for x in bytag)],
       "dset_support":{str(k):{"tags":int(g.TagID.nunique()),"unique_tag_dive":int(g[key].drop_duplicates().shape[0]),"unique_tag_vid_dive":int(g[["TagID","vid","dive_id"]].drop_duplicates().shape[0])} for k,g in d.groupby("dset")}}
    return report,d
def overlap(a,b):
    key=["TagID","vid","dset","dive_id"]
    k0=a[key].drop_duplicates();k1=b[key].drop_duplicates()
    kk=k0.merge(k1,on=key,how="outer",indicator=True)
    def collapsed(d):
        cols=["PCE_exp","dive_dur","dive_max_depth"]
        g=d.groupby(key)[cols].nunique()
        valid=g[(g==1).all(axis=1)].reset_index()[key]
        return d.merge(valid,on=key,how="inner").drop_duplicates(key)[key+cols]
    x=collapsed(a).merge(collapsed(b),on=key,suffixes=("_cnn","_vnet"))
    return {"key_overlap":counts(kk._merge),"common_keys_consistent_within_each":len(x),
     "common_keys_label_disagreement":int((~np.isclose(x.PCE_exp_cnn,x.PCE_exp_vnet,rtol=0,atol=1e-10)).sum()),
     "common_keys_duration_disagreement":int((~np.isclose(x.dive_dur_cnn,x.dive_dur_vnet,rtol=0,atol=1e-10)).sum()),
     "common_keys_depth_disagreement":int((~np.isclose(x.dive_max_depth_cnn,x.dive_max_depth_vnet,rtol=0,atol=1e-10)).sum())}
try:
    tables={};receipt={}
    for k in ("cnn","vnet"):
        raw=fetch(k);receipt[k],tables[k]=inspect(pd.read_csv(io.BytesIO(raw),dtype={"TagID":str,"vid":str,"dset":str,"dive_id":str}))
        emit("SCHOOMBIE_IDENTITY",{"architecture":k,**receipt[k]})
    both=overlap(tables["cnn"],tables["vnet"])
    emit("SCHOOMBIE_OVERLAP",both)
    snippets={}
    for k,ranges in [("functions",[(80,110),(130,211),(270,312)]),("workflow",[(18,55),(140,175),(235,253)])]:
        ls=fetch(k).decode("utf-8-sig").splitlines()
        snippets[k]=[{"line":i+1,"text":ls[i]} for a,b in ranges for i in range(a-1,min(b,len(ls)))]
        emit("SCHOOMBIE_CODE",{"file":k,"lines":snippets[k]})
    result={"status":"IDENTITY_METADATA_ONLY","tables":receipt,"overlap":both,"code_context":snippets,"original_full_video_coverage_verified":False,"effects_computed":False}
except Exception as e:
    result={"status":"HOLD","error":str(e)[:350],"effects_computed":False}
(out/"receipt.json").write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
emit("SCHOOMBIE_IDENTITY_GATE",{k:v for k,v in result.items() if k not in ("tables","code_context")})
