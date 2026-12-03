# Exact derivative of support reader blob 932d6d9a2266494e1bbdfad5cb9654dd931af51f.
# Only additions: calculate in-memory monthly distance summaries and return roster/records.
"""Petrel GPS support-only ingestion, frozen after structural probe, before radial
outcomes. Source readme and provider original checksums pinned. Return endpoint
and offshore gates mirror old pilot; recorded clock timezone not documented,
no UTC conversion. Headerless AxyTrek layouts structurally verified; geographic
column assignment requires lat/lon ranges and colony endpoint agreement.
Track files are candidate deployments, not verified independent bird identities.
Exclude conflicting exact-content copies unless the correct 17_18/M1 record is
documented by actual timestamps and filename. No raw coordinates exported.
"""
import csv,io,json,re,hashlib,collections,concurrent.futures,zipfile,urllib.parse,sys
from pathlib import Path
import numpy as np
import pandas as pd
from pyproj import Geod
import petrel_gps_manifest_qc as qc
import longterm_tracking_source_audit as source
G=Geod(ellps="WGS84")
ANCHOR=(-66-40/60,140+1/60)
MANIFEST="e0f8ac52cc27e325f3fe30ce45d9079b7ef1bd82f059d19a1d35a632d5b5f368"
CATEGORIES={"F1","M1","CR"}
DATE_FORMATS=("%Y/%m/%d","%Y-%m-%d","%Y.%m.%d","%d/%m/%Y","%d-%m-%Y","%d.%m.%Y","%m/%d/%Y","%m-%d-%Y","%m.%d.%Y")
def dist(a,b):
    return G.inv(np.full(len(a),ANCHOR[1]),np.full(len(a),ANCHOR[0]),b,a)[2]/1000
def yearcat(path):
    parts=path.split("/")
    y=[x for x in parts[:-1] if re.fullmatch(r"\d\d_\d\d",x)]
    c=[x.upper() for x in parts[:-1] if x.upper() in CATEGORIES]
    if len(y)!=1 or len(c)!=1 or int(y[0][3:])!=int(y[0][:2])+1:return None
    return 2000+int(y[0][:2]),c[0]
def decode(b):
    for enc in ("utf-8-sig","cp1252"):
        try:return b.decode(enc)
        except UnicodeDecodeError:pass
    raise ValueError("encoding")
def norm(s):return re.sub(r"[^a-z]","",s.strip().lower())
def readrows(b,ext):
    text=decode(b);lines=[l for l in text.splitlines() if l.strip()]
    if not lines:raise ValueError("empty")
    idx=None
    for i,l in enumerate(lines[:40]):
        for delim in (";","\t",","):
            a=next(csv.reader([l],delimiter=delim));h=[norm(s) for s in a]
            if "latitude" in h and "longitude" in h:
                t=[j for j,x in enumerate(h) if x in ("datetime","datetoime","dateandtime")]
                if len(t)==1:idx=(i+1,delim,t[0],None,h.index("latitude"),h.index("longitude"))
                elif "date" in h and "time" in h:idx=(i+1,delim,h.index("date"),h.index("time"),h.index("latitude"),h.index("longitude"))
                break
        if idx:break
    if idx is None:
        if ext!=".txt":raise ValueError("unlabelled non-AxyTrek layout")
        for i,l in enumerate(lines[:40]):
            a=l.split("\t")
            if len(a)!=9:continue
            if re.fullmatch(r"\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4} \d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?",a[0].strip()):
                idx=(i,"\t",0,None,1,2);break
            if re.fullmatch(r"\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}",a[0].strip()) and re.fullmatch(r"\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?",a[1].strip()):
                idx=(i,"\t",0,1,2,3);break
    if idx is None:raise ValueError("unknown layout")
    i,delim,di,ti,ai,bi=idx;data=[]
    for a in csv.reader(lines[i:],delimiter=delim):
        if len(a)<=max(di,ai,bi,ti or 0):continue
        d=a[di].strip()+(" "+a[ti].strip() if ti is not None else "")
        data.append((d,a[ai].strip().replace(",","."),a[bi].strip().replace(",",".")))
    return pd.DataFrame(data,columns=["dt","lat","lon"])
def parse(b,ext,yr):
    d=readrows(b,ext);n0=len(d)
    if n0==0:raise ValueError("no data")
    d["lat"]=pd.to_numeric(d.lat,errors="coerce")
    d["lon"]=pd.to_numeric(d.lon,errors="coerce")
    d=d[d.lat.between(-90,-50,inclusive="left")&d.lon.between(-180,180)].copy()
    if len(d)<12:raise ValueError("few GPS positions")
    dt=d.dt.str.strip().str.replace("T"," ",regex=False).str.replace(r"\s+"," ",regex=True)
    parts=dt.str.extract(r"^(\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}) (\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?)$")
    times=pd.to_timedelta(parts[1].where(parts[1].str.count(":")==2,parts[1]+":00"),errors="coerce")
    choices=[]
    for fmt in DATE_FORMATS:
        t=pd.to_datetime(parts[0],format=fmt,errors="coerce")+times
        good=t.notna()
        season=(t.dt.year-(t.dt.month<7).astype(int))==yr
        if good.mean()<.95 or not season[good].all():continue
        if not t[good].is_monotonic_increasing:continue
        if not any(t.equals(x) for x in choices):choices.append(t)
    if len(choices)!=1:raise ValueError("ambiguous or mismatched calendar")
    d["t"]=choices[0];d=d.dropna(subset=["t"]).sort_values("t")
    d=d.drop_duplicates(["t","lat","lon"])
    d=d[~d.t.duplicated(keep=False)].copy()
    if len(d)<12:raise ValueError("few unique positions")
    a=d.lat.to_numpy();o=d.lon.to_numpy()
    dtsec=d.t.diff().dt.total_seconds().to_numpy()[1:]
    speed=G.inv(o[:-1],a[:-1],o[1:],a[1:])[2]/dtsec
    bad=np.r_[False,(speed[:-1]>10)&(speed[1:]>10),False]
    d=d.loc[~bad].copy();d["r"]=dist(d.lat.to_numpy(),d.lon.to_numpy())
    if len(d)<12 or max(d.r.iloc[0],d.r.iloc[-1])>10:raise ValueError("endpoint gate")
    canonical=hashlib.sha256(pd.util.hash_pandas_object(d[["t","lat","lon"]],index=False).values.tobytes()).hexdigest()
    d["hour"]=d.t.dt.floor("h")
    d=d.drop_duplicates("hour",keep="first")
    d=d[(d.r>2)&d.t.dt.month.isin([12,1,2])].copy()
    counts={int(k):int(n) for k,n in d.groupby(d.t.dt.month).size().items()}
    return dict(canonical=canonical,months=counts,rows=n0,behavior={int(m):dict(q90=float(np.quantile(z.r,.9)),q50=float(np.median(z.r)),n=int(len(z)),fixed12_q90=float(np.quantile(z.r.to_numpy()[np.linspace(0,len(z)-1,12).round().astype(int)],.9))) for m,z in d.groupby(d.t.dt.month) if len(z)>=12})
def acquire(f):
    n=f.get("label") or f["dataFile"]["filename"];dr=f.get("directoryLabel") or "";i=f["dataFile"]["id"]
    b,receipt=qc.read_checked(f)
    if b is None:return [],dict(id=i,status="CHECKSUM_HOLD")
    items=[]
    if n.lower().endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            for m in z.infolist():
                if m.is_dir() or "__MACOSX" in m.filename or Path(m.filename).name.startswith("."):continue
                if Path(m.filename).suffix.lower() not in (".csv",".tab",".txt"):continue
                if m.file_size>qc.CAP:return [],dict(id=i,status="ARCHIVE_MEMBER_CAP")
                items.append((m.filename,z.read(m),i))
    elif n.lower()!="readme.txt":
        items.append((dr+"/"+n,b,i))
    return items,dict(id=i,status="VERIFIED",n_members=len(items))
def main():
    u="https://data.indores.fr/api/datasets/:persistentId/?"+urllib.parse.urlencode({"persistentId":"doi:"+qc.DOI})
    d,r=source.get(u);assert r["sha256"]==MANIFEST
    fs=d["data"]["latestVersion"]["files"];assert len(fs)==307
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:acq=list(ex.map(acquire,fs))
    records=[];receipts=[];rejected=collections.Counter()
    for items,rec in acq:
        receipts.append(rec)
        for path,b,i in items:
            c=yearcat(path)
            records.append(dict(path=path,b=b,id=i,content_hash=hashlib.sha256(b).hexdigest(),cat=c))
    by=collections.defaultdict(list)
    for x in records:by[x["content_hash"]].append(x)
    selected=[]
    for rr in by.values():
        if len(rr)==1:selected+=rr;continue
        names={Path(x["path"]).name.lower() for x in rr}
        cats={x["cat"] for x in rr}
        if len(rr)==2 and len(names)==1 and cats=={(2016,"F1"),(2017,"M1")} and "_m1_2017" in next(iter(names)):
            selected+=[x for x in rr if x["cat"]==(2017,"M1")]
            rejected["known_wrong_folder_copy"]+=1
        else:rejected["ambiguous_exact_bytes"]+=len(rr)
    parsed=[]
    for x in selected:
        if x["cat"] is None:rejected["no_category"]+=1;continue
        yr,stage=x["cat"];tokens=qc.stage_tokens(Path(x["path"]).name)
        if tokens and set(tokens)!={stage}:rejected["stage_conflict"]+=1;continue
        try:
            s=parse(x["b"],Path(x["path"]).suffix.lower(),yr)
            parsed.append(dict(year=yr,stage=stage,source_id=x["id"],name=Path(x["path"]).name,**s))
        except Exception as e:rejected[str(e) if isinstance(e,ValueError) else type(e).__name__]+=1
    canonical=collections.Counter(x["canonical"] for x in parsed)
    good=[x for x in parsed if canonical[x["canonical"]]==1]
    rejected["canonical_duplicate"]+=len(parsed)-len(good)
    count=collections.Counter((x["year"],x["stage"],m) for x in good for m,n in x["months"].items() if n>=12)
    panels=collections.defaultdict(list)
    for (y,s,m),n in sorted(count.items()):
        if n>=5:panels[(s,m)].append(y)
    result=dict(n_source_files=len(fs),n_verified=sum(r["status"]=="VERIFIED" for r in receipts),
                n_raw_members=len(records),n_selected=len(selected),n_parsed=len(parsed),n_unique_endpoint_qualified=len(good),
                rejections=dict(rejected),acquisition_holds=[r for r in receipts if r["status"]!="VERIFIED"],
                monthly_support=[dict(year=y,stage=s,month=m,n_candidate_tracks=n) for (y,s,m),n in sorted(count.items())],
                panel_years=[dict(stage=s,month=m,years=ys,n_seasons=len(ys),exploratory_gate=len(ys)>=5,holdout_gate=len(ys)>=8) for (s,m),ys in sorted(panels.items())],
                limits="Candidate tracks, not verified individual IDs. Source clock timezone unspecified. No coordinates or radial outcome values exported. Complete endpoint subset; attrition documented. No climate loaded.")
    return result,good
if __name__=="__main__":
    raise SystemExit("Import via petrel_longterm_response; no individual results exported.")
