"""Count QC and number-redacted annotations at the fixed Signy source roster.
Do not export counts, ratios, zero frequencies, or fit any response model.
"""
import csv,io,json,re,sys,zipfile,hashlib
from decimal import Decimal,InvalidOperation
from pathlib import Path
from collections import Counter,defaultdict
from audit_stage2_endpoint_support import get,present,split_season,date,transitions,WINDOW

ROSTER=("A2","A3","A4","A64")
SIG="https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=daf2c4fd-c1e3-4e65-851f-d11f02c5b69d&output=zip.tree"
RAW="585f87928ed64d8982ef5bd86d8a785c38df65c39223d88ec17425854c786d62"
GPS="8749ac44b1f9e75d1a889c876afde01574e57a9303588dcd426119dbcad02c92"
def sha(b):return hashlib.sha256(b).hexdigest()
def number(v):
    try:
        a=Decimal(str(v).strip())
        return a if a.is_finite() else None
    except (InvalidOperation,ValueError):return None
def redact(note):
    # Remove numerical annotations before any output. Also remove spelled-out
    # numbers and outcome phrases that would disclose actual reproductive output.
    s=re.sub(r"\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|hundred|thousand)\b","[number]",note,flags=re.I)
    s=re.sub(r"\b(?:no|none|all)\s+(?:chicks?|fledglings?|eggs?|nests?|pairs?)\b","[outcome phrase redacted]",s,flags=re.I)
    s=re.sub(r"\d+(?:[.,]\d+)?","[number]",s)
    return " ".join(s.split())
def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    b,receipt=get(SIG);assert b is not None
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        assert z.testzip() is None
        names={Path(n).name.casefold():n for n in z.namelist() if not n.endswith("/")}
        raw=z.read(names["signy_adelie_breeding_success.csv"]);gps=z.read(names["gps adelie colony.csv"])
    assert sha(raw)==RAW and sha(gps)==GPS
    rr=csv.reader(io.StringIO(raw.decode("utf-8-sig")));h=[x.strip().lower() for x in next(rr)]
    assert h[-1]=="comments"
    data=[];overflow=0
    for r in rr:
        if not any(str(x).strip() for x in r):continue
        if len(r)>len(h):r=r[:len(h)-1]+[",".join(r[len(h)-1:])];overflow+=1
        assert len(r)==len(h)
        d=dict(zip(h,r));y=split_season(d["season"]);site=d["colony"].strip()
        if y not in WINDOW or site not in ROSTER:continue
        pa=date(d["date_pair_count"]);fl=date(d["date_fledgling_count"])
        structural=present(d["total_number_pairs_with_eggs"]) and present(d["total_number_of_fledglings"]) and pa is not None and pa.year==y and pa.month in (11,12) and fl is not None and fl.year==y+1 and fl.month in (1,2)
        if not structural:continue
        den=number(d["total_number_pairs_with_eggs"]);num=number(d["total_number_of_fledglings"])
        flags=[]
        if den is None:flags.append("denominator_non_numeric")
        elif den<=0:flags.append("denominator_not_positive")
        if num is None:flags.append("numerator_non_numeric")
        elif num<0:flags.append("numerator_negative")
        if den is not None and den>0 and num is not None and num>2*den:flags.append("count_exceeds_two_per_attempt")
        note=d["comments"];comment=present(note)
        # No classification by magnitude or success/failure of birds.
        data.append(dict(site=site,year=y,qc_failures=flags,
            noninteger_diagnostic=any(v is not None and v!=v.to_integral_value() for v in (den,num)),
            comment_present=comment,annotation_pattern=redact(note) if comment else None))
    assert len(data)==52 and len({(v["site"],v["year"]) for v in data})==52
    common=set.intersection(*[{v["year"] for v in data if v["site"]==s} for s in ROSTER])
    assert common==set(range(2005,2010))|set(range(2011,2019))
    assert len(transitions(common))==11
    notes=defaultdict(list)
    for v in data:
        if v["comment_present"]:notes[v["annotation_pattern"]].append(dict(site=v["site"],year=v["year"]))
    assert sum(len(v) for v in notes.values())==25
    result=dict(status="COUNT_QC_READBACK_REQUIRES_ANNOTATION_ADJUDICATION",source_receipt=receipt,raw_member_sha256=RAW,gps_member_sha256=GPS,
       roster=list(ROSTER),structural_rows=len(data),common_years=sorted(common),adjacent_years=transitions(common),
       qc_failures=dict(Counter(f for v in data for f in v["qc_failures"])),qc_pass_rows=sum(not v["qc_failures"] for v in data),
       noninteger_diagnostic_rows=sum(v["noninteger_diagnostic"] for v in data),
       comment_bearing_rows=25,annotation_patterns=[dict(pattern=k,keys=v) for k,v in sorted(notes.items())],
       row_qc=[{k:v[k] for k in ("site","year","qc_failures","comment_present")} for v in data],
       models_fitted=False,outcome_magnitudes_exported=False,eligible_matched_regions_verified=0)
    (out/"receipt.json").write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("SIGNY_COUNT_QC",json.dumps({k:v for k,v in result.items() if k!="row_qc"},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
