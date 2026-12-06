"""Outcome-blind recovery of paired Pointe Geologie count support.
Only keys, field-presence flags and source metadata. No count magnitudes or ratios.
"""
import hashlib,io,json,re,sys,zipfile
from pathlib import Path
import pandas as pd
import requests
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
PIN="9f7fbed09b8c47e5c1b16ac9b31b735ba97f88c37c5ffe3c058583501236d4cd"
RAW="8cfbdc73f8287be9081645a058f0560123a715927fdcd3e99f2fad787ad08e4d"
GPS="07848a874ad677e7552b304edaa7b253540aa92cd97a356a4d3e0681ce303065"
YEARS=set(range(2005,2019))
def sha(b):return hashlib.sha256(b).hexdigest()
def present(x):return str(x).strip().casefold() not in ("","na","nan","none","null","n/a","-",".")
def adjacent(ys):return sorted(y for y in ys if y-1 in ys)
def frame(b):
    return pd.read_csv(io.BytesIO(b),sep=";",dtype=str,keep_default_na=False)
def pointe(p):
    assert sha(p.read_bytes())==PIN
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        raw=z.read("raw_109_demo.csv");gps=z.read("coordinates.csv");meta=json.loads(z.read("metadata.json"));readme=z.read("README.md").decode()
        assert sha(raw)==RAW and sha(gps)==GPS
    assert meta["doi"]=="10.6084/m9.figshare.22341229.v1"
    assert meta["license"]["name"]=="CC BY 4.0"
    assert "number of chicks creched" in readme
    d=frame(raw); assert len(d)==3068
    assert set(d)=={"colony","colony_code","code","year","adults","chicks","island","disturbance"}
    # Mask the count fields immediately. Do not convert or inspect their magnitudes.
    a=d[["colony","colony_code","code","year","island"]].copy()
    a["a_present"]=d.adults.map(present)
    a["c_present"]=d.chicks.map(present)
    del d
    for k in ["colony","colony_code","code","island"]:a[k]=a[k].str.strip()
    assert a.year.str.fullmatch(r"\d{4}").all()
    a.year=a.year.astype(int)
    assert a.colony_code.nunique()==83
    assert not (a.groupby("code")[["colony_code","year"]].nunique()>1).any().any()
    assert not (a.groupby(["colony_code","year"]).code.nunique()>1).any()
    c=pd.read_csv(io.BytesIO(gps),dtype=str,keep_default_na=False)
    assert set(c)=={"colony_code","x","y"}
    assert c.colony_code.nunique()==len(c)==83
    coords=set(c.colony_code[c.x.map(present)&c.y.map(present)])
    x=a[a.year.isin(YEARS)].copy()
    x["dup"]=x.duplicated(["colony","year"],keep=False)
    x["pair_present"]=x.a_present&x.c_present
    roster={k:set(g.colony) for k,g in x.groupby("colony_code")}
    rows=[]
    for (k,yr),g in x.groupby(["colony_code","year"],sort=True):
        unique_rows=not bool(g.dup.any())
        fields=bool(g.pair_present.all())
        same=set(g.colony)==roster[k]
        coordinate=k in coords
        island=g.island.nunique()==1 and bool(g.island.map(present).all())
        rows.append(dict(colony_code=k,year=int(yr),n_listed_components=len(g),n_expected_components=len(roster[k]),
          paired_component_rows=int(g.pair_present.sum()),any_adult=bool(g.a_present.any()),any_chick=bool(g.c_present.any()),
          all_listed_paired=fields,unique_raw_keys=unique_rows,full_listed_roster=same,coordinate=coordinate,
          one_island=island,structural_candidate=bool(fields and unique_rows and same and coordinate and island)))
    q=pd.DataFrame(rows)
    good=q[q.structural_candidate]
    series=[]
    for k,g in good.groupby("colony_code"):
        ys=set(g.year);adj=adjacent(ys)
        series.append(dict(colony_code=k,n_expected_components=len(roster[k]),years=sorted(ys),adjacent=adj,n_adjacent=len(adj)))
    union=set(good.year)
    # Predefined availability-only calendar, not a response-based deletion: all years with any conservative candidate.
    # This common-year diagnostic does not relax the 2005-2018 scientific window.
    fixed=[s for s in series if set(s["years"])==union]
    fixed_single=[s for s in fixed if s["n_expected_components"]==1]
    annual=[]
    for yr in sorted(YEARS):
        g=q[q.year==yr];h=x[x.year==yr]
        annual.append(dict(year=yr,raw_rows=len(h),paired_raw_rows=int(h.pair_present.sum()),
            merged_keys=len(g),any_both_fields=int((g.any_adult&g.any_chick).sum()),
            all_listed_paired_unique=int((g.all_listed_paired&g.unique_raw_keys).sum()),
            conservative_candidates=int(g.structural_candidate.sum())))
    result=dict(status="PAIRED_COUNT_STRUCTURAL_SUPPORT_ONLY",source_sha256=PIN,raw_member_sha256=RAW,gps_member_sha256=GPS,
       doi=meta["doi"],license=meta["license"]["name"],source_rows=len(a),all_raw_labels=int(a.colony.nunique()),
       all_merged_labels=int(a.colony_code.nunique()),coordinate_labels=len(coords),
       window_rows=len(x),duplicate_literal_rows=int(x.dup.sum()),paired_raw_rows=int(x.pair_present.sum()),merged_keys=len(q),
       any_both_keys=int((q.any_adult&q.any_chick).sum()),
       all_listed_paired_unique_keys=int((q.all_listed_paired&q.unique_raw_keys).sum()),
       conservative_keys=len(good),series_with_any_candidate=len(series),
       series_with_six_adjacent=sum(s["n_adjacent"]>=6 for s in series),
       single_component_series_with_six_adjacent=sum(s["n_adjacent"]>=6 and s["n_expected_components"]==1 for s in series),
       distinct_adjacent_union=sorted({y for s in series for y in s["adjacent"]}),
       candidate_year_union=sorted(union),fixed_all14_series=sum(set(s["years"])==YEARS for s in series),
       fixed_available_calendar_series=len(fixed),fixed_available_calendar_single_component_series=len(fixed_single),
       fixed_available_calendar_years=sorted(union),fixed_available_calendar_adjacent=adjacent(union),
       annual_support=annual,series=series,fixed_available_calendar_ids=[s["colony_code"] for s in fixed],
       limits="Structural presence only. Published mid-November/mid-February timing and count method, zero vs missing, positive denominator, footprint stability and actual environmental support require adjudication. No outcome fitting or region promotion.")
    return result,q
def palmer():
    # Exact URL advertised by DataCite, previously the constructed /metadata/eml path failed.
    urls=["https://pasta.lternet.edu/package/eml/knb-lter-pal/93/7",
          "https://portal.edirepository.org/nis/mapbrowse?packageid=knb-lter-pal.93.7"]
    attempts=[];status="EXACT_METADATA_HOLD"
    for u in urls:
        try:
            with requests.get(u,timeout=(10,20),stream=True,headers={"User-Agent":"academic-source-metadata-audit/1.0"}) as r:
                a=dict(url=u,http=r.status_code,final_url=r.url,content_type=r.headers.get("Content-Type"))
                if r.status_code==200:
                    b=bytearray()
                    for block in r.iter_content(65536):
                        b.extend(block)
                        if len(b)>3000000:raise ValueError("metadata byte cap")
                    a.update(bytes=len(b),sha256=sha(bytes(b)))
                    try:
                        root=ET.fromstring(bytes(b))
                        pid=root.attrib.get("packageId");a["package_id"]=pid
                        if pid=="knb-lter-pal.93.7":
                            fields=[]
                            for n in root.iter():
                                if n.tag.rsplit("}",1)[-1]!="attribute":continue
                                names=[k.text or "" for k in n if k.tag.rsplit("}",1)[-1]=="attributeName"]
                                if len(names)==1 and re.fullmatch(r"egg[12]_(lay|loss)_date|chick[12]_(hatch|loss|creche)_date|notes",names[0].replace(" ","_"),re.I):
                                    fields.append(dict(name=names[0],definitions=[" ".join(" ".join(k.itertext()).split()) for k in n if k.tag.rsplit("}",1)[-1]=="attributeDefinition"],missing_codes=[" ".join(" ".join(k.itertext()).split()) for k in n.iter() if k.tag.rsplit("}",1)[-1]=="missingValueCode"]))
                            a["event_fields"]=fields
                            status="EXACT_EML_RETRIEVED_NEEDS_ADJUDICATION"
                    except ET.ParseError:pass
                attempts.append(a)
        except Exception as e:attempts.append(dict(url=u,error_type=type(e).__name__))
    return dict(status=status,attempts=attempts,endpoint_eligible=False,limits="No original data table read. Do not infer fate or zero semantics from the DOI.")
def main():
    p,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
    r,q=pointe(p)
    q.to_csv(out/"pointe_merged_key_support.csv",index=False)
    print("POINTE_SUPPORT",json.dumps({k:v for k,v in r.items() if k not in ("series","fixed_available_calendar_ids")}),flush=True)
    pmeta=palmer()
    print("PALMER_METADATA",json.dumps(pmeta),flush=True)
    result=dict(status="STAGE8_STRUCTURAL_SOURCE_AUDIT",pointe=r,palmer=pmeta,
        eligible_matched_regions_verified=0,models_fitted=False,outcome_magnitudes_exported=False)
    (out/"receipt.json").write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
if __name__=="__main__":main()
