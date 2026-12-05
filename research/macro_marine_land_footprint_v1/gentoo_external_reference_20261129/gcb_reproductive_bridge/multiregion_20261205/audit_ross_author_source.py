"""Inspect only published Ross source schema, date keys and nonmissingness."""
import csv,hashlib,io,json,re,sys
from pathlib import Path,PurePosixPath
from urllib.parse import quote
import xml.etree.ElementTree as ET
import requests
import pandas as pd

BASE="https://deju-penguinscience.s3-us-east-2.amazonaws.com"
PREFIX="AllData/Schmidt_etal_2021_SciRep/"
NAMES=("croz_selected_meas_ct_all_v19.csv","royds_selected_meas_ct_all_v12.csv","royds_all_ct_clean_thru1718.csv")
WINDOW=set(range(2005,2019))
def retrieve(url,params=None,cap=8000000):
    with requests.get(url,params=params,stream=True,timeout=(10,25),headers={"User-Agent":"academic-reproducibility-source-audit/1.0"}) as r:
        receipt=dict(url=r.url,http=r.status_code,content_type=r.headers.get("Content-Type"))
        if r.status_code!=200:return None,receipt
        data=bytearray()
        for c in r.iter_content(65536):
            data.extend(c)
            if len(data)>cap:raise ValueError("source byte cap")
        b=bytes(data)
        return b,{**receipt,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def yr(s):
    s=str(s).strip()
    if re.fullmatch(r"\d{4}",s):
        y,z=int(s[:2]),int(s[2:])
        if (y+1)%100==z:return 2000+y if y<50 else 1900+y
    return None
def present(x):
    return str(x).strip().casefold() not in ("","na","nan","none","null","n/a","-")
def adjacent(ys):
    return sorted(y for y in ys if y-1 in ys)
def audit(raw,name):
    text=raw.decode("utf-8-sig",errors="strict")
    d=pd.read_csv(io.StringIO(text),dtype=str,keep_default_na=False)
    d.columns=[c.strip().lower() for c in d.columns]
    required={"season","subcol","col"}
    roles=["active_ct","ch_ct","prod"]
    result=dict(rows=len(d),columns=list(d),count_roles_present=[k for k in roles if k in d])
    if not required<=set(d) or not set(roles)<=set(d):
        return {**result,"status":"SCHEMA_HOLD","missing_roles":sorted((required|set(roles))-set(d))}
    # Only presence, never magnitudes, before deleting count columns.
    a=d[["season","subcol","col"]+(["area_name"] if "area_name" in d else [])].copy()
    for k in roles:a[k+"_present"]=d[k].map(present)
    a["year"]=a.season.map(yr)
    result["season_labels"]=sorted(a.season.unique().tolist())
    result["unparsed_year_rows"]=int(a.year.isna().sum())
    a=a[a.year.isin(WINDOW)].copy()
    a["valid_key"]=a.subcol.map(present)&a.col.map(present)
    a["dup"]=a.duplicated(["col","subcol","year"],keep=False)
    a["candidate"]=a.valid_key&~a.dup&a[[k+"_present" for k in roles]].all(axis=1)
    c=a[a.candidate]
    series=[]
    for (col,subcol),g in c.groupby(["col","subcol"]):
        ys=set(g.year.astype(int));adj=adjacent(ys)
        series.append(dict(col=col,subcol=subcol,years=sorted(ys),adjacent_years=adj,n_adjacent=len(adj),
              area_labels=sorted(g.area_name.unique().tolist()) if "area_name" in g else []))
    result.update(status="STRUCTURAL_SUPPORT_ONLY_STAGE_HOLD",calendar_rows=len(a),duplicate_key_rows=int(a.dup.sum()),
       missing_role_counts={k:int((~a[k+"_present"]).sum()) for k in roles},candidate_rows=len(c),
       candidate_years=sorted(c.year.astype(int).unique().tolist()),literal_series=len(series),
       six_adjacent_series=sum(s["n_adjacent"]>=6 for s in series),series=series)
    for col in sorted(a.col.unique()):
        local=[s for s in series if s["col"]==col]
        result.setdefault("colony_support",[]).append(dict(col=col,
            adjacent_year_union=sorted({y for s in local for y in s["adjacent_years"]}),
            complete_2005_2017=sum(set(range(2005,2018))<=set(s["years"]) for s in local),
            six_adjacent_series=sum(s["n_adjacent"]>=6 for s in local)))
    return result
def main():
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
    receipts={};files={}
    index,ir=retrieve(BASE+"/AllData/index.html",{"prefix":PREFIX});receipts["index"]=ir
    listing,lr=retrieve(BASE+"/",{"list-type":"2","prefix":PREFIX});receipts["listing"]=lr
    keys=[];list_status="UNAVAILABLE"
    if listing:
        try:
            root=ET.fromstring(listing)
            if root.tag.rsplit("}",1)[-1]=="ListBucketResult":
                assert root.findtext("{*}IsTruncated")=="false","truncated listing; no pagination assumed"
                keys=[x.text for x in root.findall(".//{*}Contents/{*}Key")];list_status="PUBLIC_PREFIX_LISTED"
        except Exception as e:list_status="LIST_PARSE_HOLD_"+type(e).__name__
    for name in NAMES:
        matching=[k for k in keys if k.startswith(PREFIX) and PurePosixPath(k).name==name]
        # The exact names and parent prefix are publicly linked by the authors.
        if not matching and list_status!="PUBLIC_PREFIX_LISTED":matching=[PREFIX+name]
        if len(matching)!=1:
            files[name]=dict(status="NOT_UNIQUELY_LISTED",matching=matching);continue
        try:
            b,r=retrieve(BASE+"/"+quote(matching[0],safe="/"))
            if b is None:files[name]=dict(status="ACCESS_HOLD",receipt=r);continue
            if b.lstrip().startswith(b"<"):files[name]=dict(status="NON_CSV_HOLD",receipt=r);continue
            files[name]={"receipt":r,**audit(b,name)}
        except Exception as e:files[name]=dict(status="ACCESS_OR_SCHEMA_HOLD",error_type=type(e).__name__)
    result=dict(status="OUTCOME_BLIND_AUTHOR_SOURCE_AUDIT",receipts=receipts,list_status=list_status,public_object_inventory=keys,
      files=files,eligible_matched_regions_verified=0,biological_values_reported=False,models_fitted=False,
      limits="Structural count availability only. Guarded or creched chick census not verified equivalent to all-creche endpoint. Same Ross region; no proxy substitution or source count redistribution.")
    (out/"ross_source_support.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("ROSS_SOURCE_INDEX",json.dumps(dict(receipts=receipts,list_status=list_status,inventory_count=len(keys))),flush=True)
    for name,v in files.items():print("ROSS_SOURCE_FILE",name,json.dumps({k:x for k,x in v.items() if k!="series"}),flush=True)
if __name__=="__main__":main()
