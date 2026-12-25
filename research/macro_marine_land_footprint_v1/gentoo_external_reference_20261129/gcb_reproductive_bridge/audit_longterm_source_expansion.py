"""Bounded source-support expansion. Do not retrieve reproductive outcome fields from ERDDAP."""
import csv,hashlib,io,json,re,sys
from pathlib import Path
from urllib.parse import urljoin,urlparse,quote
import pandas as pd
from bs4 import BeautifulSoup
from audit_reproductive_sources import get,archive,inspect,WINDOW

PAL="https://pallter-data.marine.rutgers.edu/erddap/tabledap/AdeliePenguinReproductionSuccess.csv?study_name,island_name,colony_code,site_number,nest_number"
ROSS="https://www.usap-dc.org/view/dataset/600007"
BECH="https://data.aad.gov.au/metadata/records/breeding_success_BI"
MD5={"B031_chickcount.tar.gz":"4228279d1e4ed05953db145f267d0f37","chickcount_CapeCrozier.zip":"d590d91fe51e66e3f7dc1206b346955c","chickcount_CapeRoyds.zip":"95251b2696761cb9f74243716d34a881"}

def fetch(url):
    try:return get(url)
    except Exception as e:return None,{"url":url,"error_type":type(e).__name__,"message":str(e)[:180]}

def palmer():
    raw,rec=fetch(PAL)
    res={"receipt":rec,"status":"BLOCKED"}
    if raw is None:return res
    d=pd.read_csv(io.BytesIO(raw),skiprows=[1],dtype=str)
    assert list(d)==["study_name","island_name","colony_code","site_number","nest_number"]
    counts=d.groupby(["study_name","island_name"],dropna=False).size().reset_index(name="rows")
    res.update(status="KEYS_ONLY",rows=len(d),studies=sorted(d.study_name.dropna().unique()),islands=sorted(d.island_name.dropna().unique()),study_island_rows=counts.to_dict("records"),duplicate_literal_keys=int(d.duplicated().sum()))
    return res

def ross():
    raw,rec=fetch(ROSS)
    res={"receipt":rec,"status":"BLOCKED","files":[]}
    if raw is None:return res
    soup=BeautifulSoup(raw,"html.parser")
    # Only use directly advertised, unauthenticated links. Do not emulate
    # a CAPTCHA, submit a download form, or guess hidden routes.
    advertised={}
    for a in soup.find_all("a",href=True):
        u=urljoin(ROSS,a["href"])
        if urlparse(u).scheme not in ("http","https"):continue
        for name in MD5:
            if name in u:advertised.setdefault(name,[]).append(u)
    res["advertised_direct_links"]=advertised
    res["captcha_mentioned"]=bool(re.search(r"recaptcha|captcha",str(soup),re.I))
    for name,pin in MD5.items():
        result={"file":name,"publisher_md5":pin,"status":"NO_DIRECT_LINK"}
        for u in dict.fromkeys(advertised.get(name,[])):
            b,rc=fetch(u);result.setdefault("attempts",[]).append(rc)
            if b is None:continue
            if hashlib.md5(b).hexdigest()!=pin:
                result["status"]="MD5_MISMATCH_OR_HTML";continue
            members=archive(b)
            if members is None:result["status"]="NOT_ARCHIVE";continue
            inv,summary,details=inspect(members)
            result.update(status="HASH_VERIFIED_SCHEMA_ONLY",members=inv,tables=summary,keys=details)
            break
        res["files"].append(result)
    res["status"]="AT_LEAST_ONE_VERIFIED" if any(x["status"]=="HASH_VERIFIED_SCHEMA_ONLY" for x in res["files"]) else "NO_VERIFIED_RAW"
    return res

def bech():
    raw,rec=fetch(BECH);res={"receipt":rec,"status":"METADATA_ONLY","maximum_start_years_in_advertised_period":sorted(WINDOW&set(range(1990,2005)))}
    if raw is None:return res
    soup=BeautifulSoup(raw,"html.parser")
    links=[]
    for a in soup.find_all("a",href=True):
        u=urljoin(BECH,a["href"]);label=a.get_text(" ",strip=True)
        if re.search(r"download|\.csv|\.xlsx?|\.zip|/eds/",u+" "+label,re.I) and urlparse(u).scheme in ("https","http"):links.append({"url":u,"label":label})
    res["advertised_download_candidates"]=links
    # No outcome acquisition: metadata covers at most one eligible start year.
    return res

def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    results={}
    for name,fn in [("palmer",palmer),("ross",ross),("bechervaise",bech)]:
        try:r=fn()
        except Exception as e:r={"status":"SCHEMA_OR_ACCESS_BLOCKED","error_type":type(e).__name__,"message":str(e)[:200]}
        results[name]=r
        print("SUPPORT",name,json.dumps(r,default=str)[:22000],flush=True)
    results["effects_computed"]=False
    (out/"longterm_support.json").write_text(json.dumps(results,indent=2,default=str))
if __name__=="__main__":main()
