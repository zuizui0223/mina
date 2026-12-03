"""Bounded biological bridge source and event-semantics audit.
Do not fit reproductive outcomes or revise prior five-block gate.
Separate Humble island nest histories, older Bechervaise annual nest/chick
success and 2022 regional workbook (documented 3-year smoothed breeding
success). Retrieve official open endpoints only, no captcha/auth bypass.
Only schema, calendar and outcome completeness counts (not actual nest
outcomes or response associations) in public artifacts. Source policy and
attribution preserved; no raw reproductive data committed or uploaded.
Humble: positive dates are explicit events; zero/NA not silently treated as
no event. Flag exact duplicate versus conflicting nest keys; no merging
different nests. Strict explicit-fate support at egg/chick slots, with second
slot blank/zero separately counted and not presumed an absent egg.
"""
import io,json,hashlib,re,zipfile,urllib.request
from pathlib import Path
import pandas as pd
import numpy as np
OUT=Path("out")
PAL="https://pallter-data.marine.rutgers.edu/erddap/tabledap/AdeliePenguinReproductionSuccess"
BECH_OLD="https://data.aad.gov.au/eds/1356/download"
BECH_NEW="https://data.aad.gov.au/eds/5516/download"
KEYS=["study_name","island_name","colony_code","site_number","nest_number"]
EVENTS=[f"{s}{n}_{e}_date" for s,es in [("egg",["lay","loss"]),("chick",["hatch","loss","creche"])] for n in (1,2) for e in es]
def get(url,limit=40000000):
    rq=urllib.request.Request(url,headers={"User-Agent":"Antarctic research source audit/1.0","Accept":"*/*"})
    with urllib.request.urlopen(rq,timeout=60) as r:
        b=r.read(limit+1);assert len(b)<=limit,("size_limit",len(b))
        rc=dict(url=url,final_url=r.geturl(),status=r.status,content_type=r.headers.get("Content-Type"),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    return b,rc
def palmer():
    b,rc=get(PAL+".csv?"+",".join(KEYS+EVENTS))
    meta,mc=get(PAL+".das",2000000)
    assert b"10.6073/pasta/f9cb36ca8e097389b8525286b0e7cff7" in meta
    d=pd.read_csv(io.BytesIO(b),skiprows=[1],dtype=str,keep_default_na=False)
    assert list(d)==KEYS+EVENTS
    orig=len(d);assert d.island_name.eq("HUM").all()
    d["season"]=d.study_name.str.extract(r"^PAL(\d{2})\d{2}$")[0].astype(int)
    d["season"]=np.where(d.season>=90,d.season+1900,d.season+2000)
    suffix=d.study_name.str[-2:].astype(int)
    assert np.all((d.season+1)%100==suffix)
    assert d.season.between(1991,2025).all()
    # Exact duplicate rows may be redundant; conflict keys fully excluded.
    d=d.drop_duplicates().copy();exact=orig-len(d)
    bad=d.duplicated(KEYS,keep=False);conflict=int(bad.sum());d=d.loc[~bad].copy()
    missing_key=d[KEYS].apply(lambda x:x.str.strip().eq("")|x.str.lower().isin(["nan","na","null"])).any(axis=1)
    n_missing_key=int(missing_key.sum());d=d.loc[~missing_key].copy()
    pos={};zero={};missing={};invalid={}
    for k in EVENTS:
        x=pd.to_numeric(d[k],errors="coerce")
        pos[k]=x.between(1,366)&(x%1==0)
        zero[k]=x.eq(0)
        missing[k]=d[k].str.strip().str.lower().isin(["","nan","na","null","32767"])
        invalid[k]=~(pos[k]|zero[k]|missing[k])
    p=pd.DataFrame(pos);z=pd.DataFrame(zero);m=pd.DataFrame(missing);iv=pd.DataFrame(invalid)
    assert not iv.any().any(),("unexpected_event_codes",iv.sum().to_dict())
    slot=[]
    for n in (1,2):
        lay=f"egg{n}_lay_date";el=f"egg{n}_loss_date";ha=f"chick{n}_hatch_date";cl=f"chick{n}_loss_date";cr=f"chick{n}_creche_date"
        terminal=p[el].astype(int)+p[cl].astype(int)+p[cr].astype(int)
        cols=[lay,el,ha,cl,cr]
        no_positive=~p[cols].any(axis=1)
        all_zero=z[cols].all(axis=1)
        # Strictly explicit positive egg lay and a consistent known endpoint.
        # Creche/loss after observed hatch; egg loss incompatible with hatch.
        egg_loss=p[lay]&p[el]&~p[ha]&~p[cl]&~p[cr]
        chick_loss=p[lay]&p[ha]&p[cl]&~p[el]&~p[cr]
        creche=p[lay]&p[ha]&p[cr]&~p[el]&~p[cl]
        a=pd.to_numeric(d[lay],errors="coerce")
        h=pd.to_numeric(d[ha],errors="coerce")
        elv=pd.to_numeric(d[el],errors="coerce")
        clv=pd.to_numeric(d[cl],errors="coerce")
        crv=pd.to_numeric(d[cr],errors="coerce")
        order=(egg_loss&(elv>=a))|(chick_loss&(h>=a)&(clv>=h))|(creche&(h>=a)&(crv>=h))
        slot.append(dict(explicit_resolved=order,explicit_laid=p[lay],all_zero=all_zero,no_positive=no_positive,conflict=terminal>1,positive_without_lay=(~p[lay])&p[cols[1:]].any(axis=1)))
    # Audit only counts of eligible denominators; never classify ambiguous blank
    # second eggs as zero successful chicks without a provider codebook.
    audit=pd.DataFrame({"season":d.season,"slot1_laid":slot[0]["explicit_laid"],"slot1_resolved":slot[0]["explicit_resolved"],"slot2_laid":slot[1]["explicit_laid"],"slot2_resolved":slot[1]["explicit_resolved"],"two_explicit_resolved":slot[0]["explicit_resolved"]&slot[1]["explicit_resolved"],"first_resolved_second_all_zero":slot[0]["explicit_resolved"]&slot[1]["all_zero"],"first_resolved_second_no_positive":slot[0]["explicit_resolved"]&slot[1]["no_positive"],"slot1_terminal_conflict":slot[0]["conflict"],"slot2_terminal_conflict":slot[1]["conflict"],"slot1_without_lay":slot[0]["positive_without_lay"],"slot2_without_lay":slot[1]["positive_without_lay"]})
    tab=audit.groupby("season").sum().join(audit.groupby("season").size().rename("unique_nests"))
    tab.reset_index().to_csv(OUT/"palmer_event_support.csv",index=False)
    return dict(status="EXPLICIT_EVENT_SUPPORT_AUDITED",receipt=rc,metadata_receipt=mc,raw_rows=orig,exact_duplicate_rows=exact,conflicting_key_rows=conflict,missing_key_rows=n_missing_key,retained_unique_nests=len(d),seasons=int(d.season.nunique()),min_season=int(d.season.min()),max_season=int(d.season.max()),event_code_counts={k:dict(positive=int(p[k].sum()),zero=int(z[k].sum()),missing=int(m[k].sum())) for k in EVENTS},support=tab.reset_index().to_dict("records"),limits="Dates >0 explicit events; zeros and NA not assumed absent events. Require provider semantics before defining all-egg per-nest success; two resolved eggs is a selected subgroup. No outcome effect fitted. Source LTER data access policy and DOI retained.")
def workbooks(blob):
    if zipfile.is_zipfile(io.BytesIO(blob)):
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            assert z.testzip() is None
            return [(n,z.read(n)) for n in z.namelist() if re.search(r"\.xlsx?$",n,re.I) and "resight" not in n.lower()]
    if blob[:8]==b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":return [("provider.xls",blob)]
    return []
def workbook_audit(url,new):
    b,rc=get(url,100000000)
    files=workbooks(b)
    if not files:return dict(status="NO_SUPPORTED_WORKBOOK",receipt=rc)
    # No demographic rows copied to artifacts. Read sheets only to check headers,
    # year counts and explicit names; 3-year average NOT annual response.
    sheets=[]
    for name,raw in files:
        if new and not re.search(r"time.series|demograph|breed|success|chick|productiv|provider",name,re.I):continue
        book=pd.ExcelFile(io.BytesIO(raw))
        for sheet in book.sheet_names:
            d=pd.read_excel(book,sheet_name=sheet,header=None,nrows=100)
            header_rows=[]
            for i,row in d.head(12).iterrows():
                vals=[str(v).strip() for v in row if pd.notna(v)]
                if any(re.search(r"\byear\b|season|bs\.3\.yr|breeding success|occupied nests|crech|crèch|productiv",v,re.I) for v in vals):
                    # Only strings that look like column metadata, not observations.
                    header_rows.append(dict(row=int(i),labels=[v for v in vals if re.search(r"[A-Za-z]",v) and len(v)<=150][:50]))
            sheets.append(dict(file=name,sheet=sheet,sha256=hashlib.sha256(raw).hexdigest(),sample_shape=list(d.shape),candidate_header_rows=header_rows))
    return dict(status="WORKBOOK_SCHEMA_AUDITED",receipt=rc,workbook_names=[n for n,_ in files],sheets=sheets,limits="Header/schema audit only. 2022 source describes bs.3.yr.ave as centered 3-year mean; no annual equivalence, no outcome estimates. Follow AADC citation and seabird data policy before use.")
def main():
    OUT.mkdir(exist_ok=True,parents=True)
    result={}
    for key,fn in [("palmer",palmer),("bechervaise_older",lambda:workbook_audit(BECH_OLD,False)),("bechervaise_2022",lambda:workbook_audit(BECH_NEW,True))]:
        try:result[key]=fn()
        except Exception as e:result[key]=dict(status="SOURCE_OR_SCHEMA_HOLD",error=repr(e)[:400])
        print("BIO_SOURCE_AUDIT",key,json.dumps(result[key],allow_nan=False,default=str),flush=True)
    (OUT/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False,default=str))
if __name__=="__main__":main()
