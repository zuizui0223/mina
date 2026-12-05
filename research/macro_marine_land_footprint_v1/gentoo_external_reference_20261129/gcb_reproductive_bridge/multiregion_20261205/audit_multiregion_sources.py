"""Outcome-blind first-stage acquisition. No outcomes, effects, or raw files written."""
import hashlib,io,json,re,sys,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin,urlparse
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from audit_reproductive_sources import get,archive,inspect,present,year
NEW=set(range(2005,2019))
OLD=set(range(2004,2011))|set(range(2013,2019))
def metadata(url):
    b,r=get(url)
    if b is None:return {"receipt":r,"status":"METADATA_UNAVAILABLE"}
    soup=BeautifulSoup(b,"html.parser");t=" ".join(soup.stripped_strings)
    return {"receipt":r,"status":"METADATA_RETRIEVED",
      "catalog_public_phrase":bool(re.search(r"publicly available for download",t,re.I)),
      "catalog_restricted_phrase":bool(re.search(r"not yet publicly available for download|not publicly available|reasonable request",t,re.I)),
      "policy_mentioned":"Seabird Conservation Team Data Sharing Policy" in t,
      "captcha_mentioned":bool(re.search(r"recaptcha|captcha",str(soup),re.I))}
def years_summary(ys):
    ys=sorted(set(ys));return dict(year_labels=ys,new_calendar_overlap=sorted(set(ys)&NEW),old_calendar_overlap=sorted(set(ys)&OLD),new_adjacent_candidate_pairs=sum(y-1 in ys and y-1 in NEW for y in ys if y in NEW))
def palmer():
    u="https://pallter-data.marine.rutgers.edu/erddap/tabledap/AdeliePenguinReproductionSuccess.csv?study_name,island_name,colony_code,site_number,nest_number"
    b,r=get(u)
    if b is None:return dict(status="ACCESS_HOLD",receipt=r)
    d=pd.read_csv(io.BytesIO(b),skiprows=[1],dtype=str)
    assert list(d)==["study_name","island_name","colony_code","site_number","nest_number"]
    yr=d.study_name.str.extract(r"^PAL(\d{2})(\d{2})$").astype(float)
    assert yr.notna().all().all()
    assert ((yr[0]+1)%100==yr[1]).all()
    start=yr[0].astype(int).map(lambda y:1900+y if y>=90 else 2000+y)
    d["season_start"]=start
    summary=years_summary(start)
    return dict(status="KEYS_ONLY_NOT_ELIGIBLE_YET",receipt=r,rows=len(d),duplicate_literal_keys=int(d.duplicated().sum()),islands=sorted(d.island_name.dropna().unique()),**summary,
      year_site_row_counts=d.groupby(["season_start","island_name"]).size().reset_index(name="rows").to_dict("records"))
def signy():
    u="https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=daf2c4fd-c1e3-4e65-851f-d11f02c5b69d&output=zip.tree"
    b,r=get(u)
    if b is None:return dict(status="ACCESS_HOLD",receipt=r)
    members=archive(b)
    if members is None:return dict(status="NOT_ARCHIVE",receipt=r)
    inv,table,keys=inspect(members)
    # Existing inspected records contain only metadata and field missingness.
    ys=[k["season_start"] for k in keys]
    return dict(status="SOURCE_SCHEMA_INSPECTED_NOT_ELIGIBLE_YET",receipt=r,members=inv,tables=table,metadata_keys=keys,**years_summary(ys))
def mawson_legacy():
    b,r=get("https://data.aad.gov.au/eds/1356/download")
    if b is None:return dict(status="ACCESS_HOLD",receipt=r)
    members=archive(b)
    if members is None or any(n=="[Content_Types].xml" for n,_ in members):
        members=[("legacy_payload",b)]
    summaries=[]
    for n,raw in members:
        # Only inspect spreadsheets (or CSV), never extract or print response magnitudes.
        if not (n.lower().endswith((".xls",".xlsx",".csv")) or n=="legacy_payload"):continue
        try:
            if n.lower().endswith(".csv"):
                sheets={"csv":pd.read_csv(io.BytesIO(raw),header=None,dtype=object)}
            else:sheets=pd.read_excel(io.BytesIO(raw),sheet_name=None,header=None,dtype=object)
        except Exception as e:
            summaries.append(dict(file=n,status="SCHEMA_HOLD",error_type=type(e).__name__));continue
        for name,d in sheets.items():
            for ix in range(min(20,len(d))):
                h=[str(x).strip().lower() for x in d.iloc[ix]]
                pos=[i for i,v in enumerate(h) if v in ("year","season","breeding season","breeding_season")]
                if len(pos)!=1:continue
                j=pos[0];v=d.iloc[ix+1:,j]
                ys=[year(x) for x in v if present(x)]
                # For annual numeric labels, start/end-year semantics still need source adjudication.
                summaries.append(dict(file=n,sheet=str(name),header_row=int(ix),headers=h,**years_summary([y for y in ys if y is not None]),unresolved_year_labels=sum(y is None for y in ys)))
                break
    return dict(status="HEADER_YEAR_AUDIT_NOT_ELIGIBLE_YET" if summaries else "SCHEMA_HOLD",receipt=r,tables=summaries)
CATALOGS={
"mawson_new":("https://researchdata.edu.au/population-counts-resights-1991-2019/3651220","HOLD_UNSMOOTHED_AND_POLICY"),
"windmill":("https://researchdata.edu.au/reproductive-success-adelie-201112-202021/3651217","HOLD_PROVIDER_PUBLIC_RELEASE"),
"ross_binary":("https://datadryad.org/dataset/doi:10.5061/dryad.s7h44j15w","NONPRIMARY_BINARY_CONTACT_REQUEST"),
"ross_counts":("https://www.usap-dc.org/view/dataset/600007","HOLD_PRIOR_CAPTCHA_AND_DENOMINATORS"),
"pointe":("https://datadryad.org/dataset/doi:10.5068/D1KT10","HOLD_CONTACT_STAGE_YEAR_EPOCH"),
"noaa_census":("https://www.fisheries.noaa.gov/inport/item/55436","EXCLUDED_CENSUS_NOT_PRODUCTIVITY"),
"glorys":("https://data.marine.copernicus.eu/product/GLOBAL_MULTIYEAR_PHY_001_030/services","METADATA_ONLY_ACTUAL_FIELDS_AND_OBSERVATION_SUPPORT_UNVERIFIED")
}
def cat(key):
    u,decision=CATALOGS[key];return {**metadata(u),"eligibility_decision":decision}
def safe(fn):
    try:return fn()
    except Exception as e:return {"status":"ACCESS_OR_SCHEMA_HOLD","error_type":type(e).__name__}
def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    jobs={"palmer":palmer,"signy":signy,"mawson_legacy":mawson_legacy,**{k:(lambda k=k:cat(k)) for k in CATALOGS}}
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures={k:pool.submit(safe,fn) for k,fn in jobs.items()}
        result={k:f.result() for k,f in futures.items()}
    receipt={"status":"SOURCE_AUDIT_ONLY","focal_outcome_values_reported":False,"models_fitted":False,"eligible_matched_regions_verified":0,"reason":"This stage does not verify endpoints, geography and common environmental support jointly. Do not interpret candidate years as eligible cases.","sources":result}
    (out/"source_audit.json").write_text(json.dumps(receipt,indent=2,ensure_ascii=False,default=str)+"\n")
    for k,v in result.items():
        print("SOURCE_AUDIT",k,json.dumps({j:v[j] for j in ("status","eligibility_decision","receipt","rows","islands","year_labels","new_calendar_overlap","old_calendar_overlap","new_adjacent_candidate_pairs","tables","catalog_restricted_phrase","policy_mentioned","captcha_mentioned") if j in v},ensure_ascii=False,default=str)[:10000],flush=True)
    print("SOURCE_AUDIT_GATE",json.dumps({k:receipt[k] for k in ("status","focal_outcome_values_reported","models_fitted","eligible_matched_regions_verified","reason")}),flush=True)
if __name__=="__main__":main()
