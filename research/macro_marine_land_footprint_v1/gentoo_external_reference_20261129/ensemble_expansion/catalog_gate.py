"""QC-only CMIP6 inventory, deterministic selection before values; original pins retained."""
import csv, io, re, json, hashlib, sys, urllib.request, zipfile
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

CATALOG="https://storage.googleapis.com/cmip6/cmip6-zarr-consolidated-stores.csv"
OLD={"ACCESS-CM2":"r1i1p1f1","BCC-CSM2-MR":"r1i1p1f1","CESM2":"r4i1p1f1"}
VARS={"siconc":"SImon","sos":"Omon","tos":"Omon"}
EXPS=["historical","ssp245","ssp585"]
KEYS={(v,e) for v in VARS for e in EXPS}
UNITS={"siconc":("%","percent","percentage","1","fraction"),"sos":("0.001","psu","1e-3","1.e-3","g kg-1","g/kg"),"tos":("K","kelvin","degC","degrees_C","degree_Celsius","degrees_Celsius")}
GATE_PIN="9b30ce7d9ed05c12d723b82a9b1951bf80ad4078d5de8636542425927afb23ee"

def get(url,cap):
    req=urllib.request.Request(url,headers={"User-Agent":"mina-source-audit/1.0"})
    with urllib.request.urlopen(req,timeout=60) as f:b=f.read(cap+1)
    assert 0<len(b)<=cap,(url,len(b))
    return b
def sha(b):return hashlib.sha256(b).hexdigest()
def member(z,n):
    a=[x for x in z.namelist() if Path(x).name==n]
    assert len(a)==1
    return z.read(a[0])
def rank(m):
    x=re.fullmatch(r"r(\d+)i(\d+)p(\d+)f(\d+)",m)
    return tuple(map(int,x.groups())) if x else (10**9,)*4
def inspect(r):
    ident={k:r[k] for k in ("source_id","institution_id","member_id","variable_id","experiment_id","grid_label","zstore","version","table_id")}
    try:
        url=r["zstore"].replace("gs://","https://storage.googleapis.com/").rstrip("/")
        assert url.startswith("https://storage.googleapis.com/cmip6/")
        raw=get(url+"/.zmetadata",10_000_000)
        z=json.loads(raw)["metadata"];v=r["variable_id"]
        attrs=z.get(".zattrs",{});a=z[v+"/.zattrs"];ar=z[v+"/.zarray"];ta=z["time/.zattrs"]
        for k,expect in [("source_id",r["source_id"]),("experiment_id",r["experiment_id"]),("variant_label",r["member_id"])]:
            if k in attrs:assert attrs[k]==expect,(k,attrs[k],expect)
        if r["experiment_id"]!="historical" and attrs.get("parent_variant_label"):assert attrs["parent_variant_label"]==r["member_id"]
        assert a["units"] in UNITS[v],("units",a["units"])
        dims=a["_ARRAY_DIMENSIONS"];assert len(dims)==3 and dims[0]=="time",dims
        assert ar["shape"][0]>= (240 if r["experiment_id"]=="historical" else 1032),ar["shape"]
        if r.get("original_metadata_sha256"):assert sha(raw)==r["original_metadata_sha256"],"original metadata changed"
        return ident|dict(status="verified_metadata",metadata_sha256=sha(raw),units=a["units"],shape=ar["shape"],chunks=ar["chunks"],dimensions=dims,calendar=ta.get("calendar"),time_units=ta.get("units"),tracking_id=attrs.get("tracking_id"),parent_variant_label=attrs.get("parent_variant_label"),original=r.get("original",False))
    except Exception as e:return ident|dict(status="failed",error=type(e).__name__+": "+str(e)[:400],original=r.get("original",False))
def main():
    citation,gate,out=map(Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True)
    old=list(csv.DictReader(citation.open()));assert len(old)==27 and {(r["source_id"],r["member_id"]) for r in old}==set(OLD.items())
    raw=gate.read_bytes();assert sha(raw)==GATE_PIN
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        pin=json.loads(member(z,"receipt.json"))
    prev={(r["source_id"],r["variable_id"],r["experiment_id"]):r for r in pin["stores"]}
    assert len(prev)==27
    for r in old:
        q=prev[r["source_id"],r["variable_id"],r["experiment_id"]]
        assert r["zstore"].rstrip("/")==q["zstore"].rstrip("/") and r["member_id"]==q["member_id"] and r["version"]==q["version"]
        r["original_metadata_sha256"]=q["metadata_sha256"];r["original"]=True
    catalog=get(CATALOG,150_000_000)
    # Build member/grid support from QC catalog, without opening climate values.
    by=defaultdict(list);all_sources=set()
    for r in csv.DictReader(io.StringIO(catalog.decode("utf-8-sig"))):
        if r["experiment_id"] in EXPS and VARS.get(r["variable_id"])==r["table_id"]:
            all_sources.add(r["source_id"])
            if rank(r["member_id"])[0]<10**9:by[r["source_id"],r["member_id"]].append(r)
    roster=[];selected=[]
    for source in sorted(all_sources|set(OLD)):
        native=[];other=[];availability=[];institution_candidates=[];split_institution=[]
        for (s,m),rows in by.items():
            if s!=source:continue
            def grids(rr):
                return {v:sorted({r["grid_label"] for r in rr if r["variable_id"]==v and {x["experiment_id"] for x in rr if x["variable_id"]==v and x["grid_label"]==r["grid_label"]}==set(EXPS)}) for v in VARS}
            gridsets=grids(rows)
            if all(gridsets[v] for v in VARS):
                other.append(m);availability.append({"member":m,"common_grids_by_variable":gridsets})
            if all("gn" in gridsets[v] for v in VARS):
                native.append(m)
                institutions=sorted({r["institution_id"] for r in rows})
                eligible_inst=[i for i in institutions if all("gn" in g for g in grids([r for r in rows if r["institution_id"]==i]).values())]
                if not eligible_inst:split_institution.append({"member":m,"institutions":institutions})
                institution_candidates.extend((m,i) for i in eligible_inst)
        native=sorted(native,key=rank);other=sorted(other,key=rank)
        institution_candidates=sorted(institution_candidates,key=lambda x:(rank(x[0]),x[1]))
        chosen=OLD.get(source,institution_candidates[0][0] if institution_candidates else None)
        if source in OLD:
            choice=[r for r in old if r["source_id"]==source]
            insts=sorted({r["institution_id"] for r in choice})
            inst=insts[0] if len(insts)==1 else None
        elif chosen:
            inst=institution_candidates[0][1]
            rows=[r for r in by[source,chosen] if r["institution_id"]==inst]
            choice=[max((r for r in rows if r["variable_id"]==v and r["experiment_id"]==e and r["grid_label"]=="gn"),key=lambda r:(r["version"],r["zstore"])) for v in VARS for e in EXPS]
        else:choice=[];inst=None
        if choice:
            assert len(choice)==9 and {(r["variable_id"],r["experiment_id"]) for r in choice}==KEYS,(source,choice)
            assert len({r["institution_id"] for r in choice})==1,(source,choice)
            selected.extend(choice)
        eligible_members=sorted({m for m,i in institution_candidates},key=rank)
        roster.append(dict(source_id=source,selected_member=chosen,selected_institution=inst,native_complete_members=native,any_grid_complete_members=other,same_institution_native_members=eligible_members,split_institution_native=split_institution,additional_native_members=[x for x in eligible_members if x!=chosen][:2],grid_availability=availability,status="selected" if choice else ("split_institution_hold" if native else "no_native_complete_member")))
    with (out/"catalog_roster.json").open("w") as f:json.dump(roster,f,indent=2)
    with (out/"selected_stores.csv").open("w",newline="") as f:
        fields=["source_id","institution_id","activity_id","experiment_id","member_id","table_id","variable_id","grid_label","version","zstore","original","original_metadata_sha256"]
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(selected)
    print("CATALOG_ROSTER",json.dumps([dict(source_id=r["source_id"],member=r["selected_member"],native_members=len(r["native_complete_members"]),same_institution_members=len(r["same_institution_native_members"]),any_grid_members=len(r["any_grid_complete_members"]),institution=r["selected_institution"],status=r["status"]) for r in roster]),flush=True)
    with ThreadPoolExecutor(max_workers=12) as pool:metadata=list(pool.map(inspect,selected))
    good=[r for r in roster if r["selected_member"] and sum(q["source_id"]==r["source_id"] and q["status"]=="verified_metadata" for q in metadata)==9]
    bad=[r for r in metadata if r["status"]!="verified_metadata"]
    report=dict(status="CATALOG_METADATA_GATE",catalog_url=CATALOG,catalog_sha256=sha(catalog),catalog_bytes=len(catalog),selected_models=len(selected)//9,metadata_verified_models=len(good),metadata_verified_stores=len(metadata)-len(bad),selected_stores=len(metadata),complete_models=[r["source_id"] for r in good],institutions=sorted({q["institution_id"] for q in metadata if q["source_id"] in {r["source_id"] for r in good}}),failures=bad,stores=metadata,original_source_gate_sha256=sha(raw),limits="No climate values, actual coordinates, exact time coverage or biological outcomes examined. No model-skill or future-output selection.")
    (out/"metadata_receipt.json").write_text(json.dumps(report,indent=2))
    print("METADATA_GATE",json.dumps({k:v for k,v in report.items() if k!="stores"}),flush=True)
if __name__=="__main__":main()
