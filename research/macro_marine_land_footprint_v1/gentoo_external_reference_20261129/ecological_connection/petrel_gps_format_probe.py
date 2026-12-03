"""Verified sample format fingerprints. No raw coordinates, actual dates, depths,
distances or ecological outcomes printed. Header labels are limited to a safe
allowlist, data cells emit only format/shape. Documentation and duplicate
decisions remain independent of behavior."""
import csv,io,json,re,collections,concurrent.futures,zipfile,urllib.parse
from pathlib import Path
import petrel_gps_manifest_qc as qc
import longterm_tracking_source_audit as source
def atom(s):
    s=s.strip().strip('"')
    if not s:return "_"
    if re.fullmatch(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?",s):
        if "." in s:return "decimal"
        return "int"
    if re.fullmatch(r"\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}",s):return re.sub(r"\d","D",s)
    if re.fullmatch(r"\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?",s):return re.sub(r"\d","D",s)
    if re.fullmatch(r"\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}[ T]\d{1,2}:\d{2}.*",s):return "datetime:"+re.sub(r"\d","D",s)[:30]
    t=s.lower()
    # Only known column-label strings, never arbitrary data text.
    if len(t)<80 and re.search(r"\b(?:date|time|latitude|longitude|lat|lon|long|altitude|depth|pressure|temperature|speed|hdop|pdop|satellites|acceleration|utc|fix|gps|valid|year|month|day|hour|minute|second|status|battery|voltage|magnetometer|wet|dry|activity|sensor|unknown\d*)\b",t) and not re.search(r"\d{3,}",t):
        return "header:"+t
    if re.fullmatch(r"[NSEWnsew]",s):return "hemisphere"
    if re.fullmatch(r"[+-]?\d+\.\d+[NSEWnsew]",s):return "decimal+hemisphere"
    return "text"
def shape(b):
    t=b[:131072].decode("utf-8-sig",errors="replace")
    lines=[x for x in t.splitlines() if x.strip()][:30]
    out=[]
    for l in lines:
        if "\t" in l: sep="tab";a=l.split("\t")
        elif ";" in l: sep="semicolon";a=l.split(";")
        elif "," in l: sep="comma";a=next(csv.reader([l]))
        else:sep="whitespace";a=l.split()
        out.append([sep,len(a),[atom(x) for x in a[:45]]])
    groups=[]
    for a in out:
        if groups and a==groups[-1]["pattern"]:groups[-1]["n"]+=1
        else:groups.append(dict(pattern=a,n=1))
    return groups
def inspect(f):
    b,attempts=qc.read_checked(f);d=f["dataFile"];n=f.get("label") or d["filename"]
    if b is None:return dict(name=n,verified=False,attempts=attempts)
    row=dict(name=n,directory=f.get("directoryLabel"),verified=True,shapes=[])
    if n.lower().endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            sel={}
            for m in sorted(z.infolist(),key=lambda m:m.filename):
                if m.is_dir() or "__MACOSX" in m.filename or Path(m.filename).suffix.lower() not in {".txt",".csv",".tab"}:continue
                k=(Path(m.filename).suffix.lower(),str(Path(m.filename).parent))
                sel.setdefault(k,m)
            for k,m in sel.items():
                with z.open(m) as f0:row["shapes"].append(dict(ext=k[0],category=k[1],shape=shape(f0.read(131072))))
    else:row["shapes"].append(dict(ext=Path(n).suffix.lower(),shape=shape(b)))
    return row
def main():
    u="https://data.indores.fr/api/datasets/:persistentId/?"+urllib.parse.urlencode({"persistentId":"doi:"+qc.DOI})
    d,r=source.get(u);assert r["sha256"]=="e0f8ac52cc27e325f3fe30ce45d9079b7ef1bd82f059d19a1d35a632d5b5f368"
    fs=d["data"]["latestVersion"]["files"];sel={}
    for f in fs:
        n=f.get("label") or f["dataFile"]["filename"];ext=Path(n).suffix.lower();dr=f.get("directoryLabel") or "ROOT"
        if n.lower()=="readme.txt" or ext not in {".txt",".csv",".tab",".zip"}:continue
        # Skip obvious wrong duplicate copy; retain one deterministic file per season/device/stage.
        if dr=="16_17/F1" and "_M1_" in n:continue
        k=(dr,ext,n if ext==".zip" else "")
        if k not in sel or n<(sel[k].get("label") or sel[k]["dataFile"]["filename"]):sel[k]=f
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:rows=list(ex.map(inspect,sel.values()))
    out=Path("out_probe");out.mkdir(exist_ok=True)
    (out/"petrel_format_probe.json").write_text(json.dumps(rows,indent=2))
    for row in rows:print("PETREL_FORMAT",json.dumps(row),flush=True)
if __name__=="__main__":main()
