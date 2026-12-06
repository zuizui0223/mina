"""Stage 7 source metadata: GPS crosswalk, exact EML, AADC policy. No response values exported."""
import csv,io,json,re,hashlib,sys,zipfile
from pathlib import Path
from urllib.parse import quote,urljoin,urlparse,unquote
from concurrent.futures import ThreadPoolExecutor
import xml.etree.ElementTree as ET
import pandas as pd
from bs4 import BeautifulSoup
from audit_stage2_endpoint_support import get,present,split_season,date,transitions,WINDOW

ROSTER=("A2","A3","A4","A64")
SIG="https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=daf2c4fd-c1e3-4e65-851f-d11f02c5b69d&output=zip.tree"
PAL="10.6073/pasta/f9cb36ca8e097389b8525286b0e7cff7"
def coordinate(s,axis):
    s=str(s).strip()
    # Numeric decimal degrees are accepted only in the provider's latitude/longitude fields.
    if re.fullmatch(r"[+-]?\d+(?:\.\d+)?",s):
        v=float(s)
    else:
        h=re.findall(r"(?<![A-Za-z])[NSEW](?![A-Za-z])",s,re.I)
        if len(h)!=1:return None
        h=h[0].upper()
        if h not in ("NS" if axis=="lat" else "EW"):return None
        a=re.findall(r"\d+(?:\.\d+)?",s)
        if not 1<=len(a)<=3:return None
        a=list(map(float,a))
        if len(a)>1 and a[1]>=60:return None
        if len(a)>2 and a[2]>=60:return None
        v=sum(x/(60**i) for i,x in enumerate(a))*(-1 if h in "SW" else 1)
    # Guard against swapped columns and misinterpreted formatting; never infer sign.
    if axis=="lat" and not -61.5<v<-60:return None
    if axis=="lon" and not -47<v<-44:return None
    return v
def signy():
    b,r=get(SIG)
    if b is None:return dict(status="ACCESS_HOLD",receipt=r)
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        assert z.testzip() is None
        g=[n for n in z.namelist() if Path(n).name.casefold()=="gps adelie colony.csv"]
        f=[n for n in z.namelist() if Path(n).name.casefold()=="signy_adelie_breeding_success.csv"]
        assert len(g)==len(f)==1
        gps=z.read(g[0]);raw=z.read(f[0])
    pin=hashlib.sha256(raw).hexdigest()
    assert pin=="585f87928ed64d8982ef5bd86d8a785c38df65c39223d88ec17425854c786d62"
    gg=pd.read_csv(io.BytesIO(gps),encoding="utf-8-sig",dtype=str,keep_default_na=False)
    gg.columns=[s.strip() for s in gg.columns]
    col=[c for c in gg if c.lower()=="colony"];la=[c for c in gg if "latitude" in c.lower()];lo=[c for c in gg if "longitude" in c.lower()]
    assert len(col)==len(la)==len(lo)==1
    coords=[]
    for a,b,c in gg[[col[0],la[0],lo[0]]].itertuples(index=False,name=None):
        coords.append(dict(site=a.strip(),source_lat=b,source_lon=c,lat=coordinate(b,"lat"),lon=coordinate(c,"lon")))
    mapped={s for s in ROSTER if len([a for a in coords if a["site"]==s and a["lat"] is not None and a["lon"] is not None])==1 and sum(a["site"]==s for a in coords)==1}
    reader=csv.reader(io.StringIO(raw.decode("utf-8-sig")));h=[x.strip().lower() for x in next(reader)]
    assert h[-1]=="comments"
    rows=[];overflow=0
    for row in reader:
        if not any(s.strip() for s in row):continue
        if len(row)>len(h):row=row[:len(h)-1]+[",".join(row[len(h)-1:])];overflow+=1
        assert len(row)==len(h)
        d=dict(zip(h,row));y=split_season(d["season"])
        if y not in WINDOW:continue
        site=d["colony"].strip()
        if not site:continue
        pa=date(d["date_pair_count"]);fl=date(d["date_fledgling_count"])
        ok=present(d["total_number_pairs_with_eggs"]) and present(d["total_number_of_fledglings"]) and pa is not None and pa.year==y and pa.month in (11,12) and fl is not None and fl.year==y+1 and fl.month in (1,2)
        comment=d["comments"]
        flags=[k for k,v in {
          "boundary_or_merge":r"\b(?:merg\w*|split|join\w*|combin\w*|boundar\w*|sub.?colon\w*)\b",
          "incomplete_or_estimated":r"\b(?:partial\w*|incomplete\w*|estimat\w*|miss\w*|not counted|unable|no count|not surveyed)\b",
          "method_or_timing":r"\b(?:method\w*|protocol\w*|late|early|creche|crèche|repeat\w*|photograph\w*)\b"
        }.items() if re.search(v,comment,re.I)]
        rows.append(dict(site=site,year=y,candidate=bool(ok),comment_present=present(comment),review_flags=flags))
    a=pd.DataFrame(rows)
    assert not a.duplicated(["site","year"]).any()
    assert len(a)==99 and int(a.candidate.sum())==91
    assert int((a.candidate&~a.site.str.contains("+",regex=False)).sum())==78
    q=a[a.site.isin(ROSTER)&a.candidate]
    sets=[set(q[q.site==s].year) for s in ROSTER]
    common=set.intersection(*sets);assert len(common)==13 and len(transitions(common))==11
    # Fixed roster cannot be declared georeferenced if any of its source coordinates are missing.
    mapped_common=sorted(common) if len(mapped)==len(ROSTER) else []
    summary=q[["site","year","comment_present","review_flags"]].to_dict("records")
    return dict(status="STRUCTURAL_COORDINATE_AUDIT_ONLY",receipt=r,breeding_csv_sha256=pin,gps_csv_sha256=hashlib.sha256(gps).hexdigest(),gps_headers=list(gg),gps_rows=len(coords),gps_coordinates=coords,roster=list(ROSTER),mapped_roster=sorted(mapped),unmapped_roster=sorted(set(ROSTER)-mapped),fixed_roster_years=sorted(common),fixed_roster_adjacent_years=transitions(common),all_four_have_unique_gps=len(mapped)==4,all_four_georeferenced_year_upper_bound=mapped_common,all_four_georeferenced_adjacent_upper_bound=transitions(set(mapped_common)),comment_rows=int(q.comment_present.sum()),flagged_rows=int(sum(bool(x) for x in q.review_flags)),comment_support=summary,overflow_rows=overflow,limits="Coordinates are site points, not historical boundaries. Comment flags require interpretation, not exclusion. No outcome magnitudes read out.")
def local(s):return s.rsplit("}",1)[-1]
def node_text(e):return " ".join(" ".join(e.itertext()).split())
def palmer():
    url="https://api.datacite.org/dois/"+PAL
    raw,r=get(url)
    out={"datacite_receipt":r,"status":"EXACT_EML_UNRESOLVED"}
    if raw is None:return out
    d=json.loads(raw)["data"]["attributes"]
    assert d["doi"].casefold()==PAL
    out.update(doi=d["doi"],landing_url=d.get("url"),titles=d.get("titles"),rights=d.get("rightsList"),identifiers=d.get("identifiers"))
    ids=set()
    # Accept only source-advertised identifiers, not search guesses.
    for u in [d.get("url","")]+[str(x.get("identifier","")) for x in d.get("identifiers",[])]:
        ids.update(re.findall(r"\b(?:knb-lter-[a-z]+|edi)\.\d+\.\d+\b",unquote(str(u)),re.I))
    out["advertised_package_ids"]=sorted(ids)
    if len(ids)!=1:return out
    pid=next(iter(ids));scope,num,rev=pid.split(".")
    u=f"https://pasta.lternet.edu/package/metadata/eml/{scope}/{num}/{rev}"
    b,rc=get(u);out["eml_receipt"]=rc
    if b is None:return out
    root=ET.fromstring(b);out["package_id"]=root.attrib.get("packageId")
    assert out["package_id"]==pid
    wanted=re.compile(r"egg[12]_(?:lay|loss)_date|chick[12]_(?:hatch|loss|creche)_date|notes",re.I)
    fields=[]
    for n in root.iter():
        if local(n.tag)!="attribute":continue
        names=[node_text(a) for a in n if local(a.tag)=="attributeName"]
        if len(names)!=1 or not wanted.fullmatch(names[0].replace(" ","_")):continue
        fields.append(dict(name=names[0],definition=[node_text(a) for a in n if local(a.tag)=="attributeDefinition"],missing_codes=[node_text(a) for a in n.iter() if local(a.tag)=="missingValueCode"],unit_and_scale=[node_text(a) for a in n if local(a.tag)=="measurementScale"]))
    out["event_fields"]=fields
    out["methods_metadata"]=[node_text(a)[:5000] for a in root.iter() if local(a.tag)=="methods"][:2]
    out["intellectual_rights"]=[node_text(a)[:3000] for a in root.iter() if local(a.tag)=="intellectualRights"][:1]
    out["status"]="EXACT_EML_RETRIEVED_REQUIRES_SEMANTIC_ADJUDICATION"
    return out
CATALOGS={"mawson":"https://researchdata.edu.au/population-counts-resights-1991-2019/3651220",
          "mawson_aadc":"https://data.aad.gov.au/metadata/records/AAS_4518_MacRobertson_Land_Adelie_Penguins",
          "casey":"https://researchdata.edu.au/reproductive-success-adelie-201112-202021/3651217"}
def australian(key):
    b,r=get(CATALOGS[key]);out=dict(receipt=r,status="METADATA_HOLD")
    if b is None:return out
    soup=BeautifulSoup(b,"html.parser");t=" ".join(soup.stripped_strings)
    links=[]
    for a in soup.find_all("a",href=True):
        label=a.get_text(" ",strip=True);url=urljoin(CATALOGS[key],a["href"])
        if re.search(r"sharing.policy|data.sharing|seabird.*policy",label+" "+url,re.I) and urlparse(url).scheme in ("https","http"):
            links.append(dict(label=label,url=url))
    out.update(policy_mentions=bool(re.search(r"Seabird Conservation Team Data Sharing Policy",t,re.I)),policy_links=links,rolling_average_mentioned="bs.3.yr.ave" in t,release_restriction=bool(re.search(r"not yet publicly available for download|not publicly available|reasonable request",t,re.I)),status="METADATA_RETRIEVED_SOURCE_HOLD")
    return out
def safe(fn):
    try:return fn()
    except Exception as e:return dict(status="ACCESS_OR_SCHEMA_HOLD",error_type=type(e).__name__,error=str(e)[:180])
def main():
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
    tasks={"signy":signy,"palmer":palmer,**{k:lambda k=k:australian(k) for k in CATALOGS}}
    with ThreadPoolExecutor(max_workers=5) as pool:
        ff={k:pool.submit(safe,f) for k,f in tasks.items()}
        result={k:f.result() for k,f in ff.items()}
    receipt=dict(status="STAGE7_METADATA_ONLY",sources=result,eligible_matched_regions_verified=0,models_fitted=False,outcome_magnitudes_exported=False)
    (out/"source_semantics.json").write_text(json.dumps(receipt,indent=2,ensure_ascii=False,allow_nan=False,default=str)+"\n")
    for k,v in result.items():
        print("STAGE7",k,json.dumps({i:j for i,j in v.items() if i not in ("comment_support",)},ensure_ascii=False,default=str)[:22000],flush=True)
if __name__=="__main__":main()
