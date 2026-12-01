"""Freeze exact additional member source stores from existing catalog roster and hashes."""
import csv,io,json,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from catalog_gate import CATALOG,get,sha,inspect,VARS,EXPS,KEYS,rank

def run(catalog_dir,roster,out):
    out.mkdir(parents=True,exist_ok=True)
    primary=json.loads(roster.read_text())
    assert primary["status"]=="ROSTER_AND_SUPPORT_READY" and len(primary["accepted"])==27
    receipt=json.loads((catalog_dir/"metadata_receipt.json").read_text())
    fixed=json.loads((catalog_dir/"catalog_roster.json").read_text())
    raw=get(CATALOG,150_000_000)
    assert sha(raw)==receipt["catalog_sha256"]=="e319cd2bf1daf9b5aa531f92c022d5322ee6bce0b566ac81dfae31dbae203fd9"
    known={r["source_id"]:r for r in fixed}
    chosen=[];missing=[]
    for q in primary["accepted"]:
        m=q["model"];old=q["member"];inst=q["institution"];f=known[m]
        assert f["selected_member"]==old and f["selected_institution"]==inst
        for member in f["additional_native_members"]:
            assert member!=old
            chosen.append(dict(model=m,member=member,primary_member=old,institution=inst,key=m+"__"+member,initial_condition_only=rank(member)[1:]==rank(old)[1:],primary_folder=q["folder"]))
    wanted={(r["model"],r["member"],r["institution"]) for r in chosen}
    by={}
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        k=(r["source_id"],r["member_id"],r["institution_id"])
        if k not in wanted or r["experiment_id"] not in EXPS or VARS.get(r["variable_id"])!=r["table_id"] or r["grid_label"]!="gn":continue
        vk=r["variable_id"],r["experiment_id"]
        tab=by.setdefault(k,{})
        if vk not in tab or (r["version"],r["zstore"])>(tab[vk]["version"],tab[vk]["zstore"]):tab[vk]=r
    stores=[];eligible=[]
    for r in chosen:
        tab=by.get((r["model"],r["member"],r["institution"]),{})
        if set(tab)!=KEYS:
            missing.append(r|{"reason":"incomplete same-institution native stores","available":sorted(tab)})
        else:
            eligible.append(r);stores.extend(tab[k] for k in sorted(tab))
    with ThreadPoolExecutor(max_workers=12) as pool:verified=list(pool.map(inspect,stores))
    accepted=[];failed=[]
    for q in eligible:
        v=[r for r in verified if r["source_id"]==q["model"] and r["member_id"]==q["member"]]
        assert len(v)==9
        if all(r["status"]=="verified_metadata" for r in v):accepted.append(q)
        else:failed.append(q|{"failed_metadata":[r for r in v if r["status"]!="verified_metadata"]})
    result=dict(status="ADDITIONAL_MEMBER_METADATA_GATE",catalog_sha256=sha(raw),chosen=chosen,accepted=accepted,missing=missing,failed=failed,stores=verified,primary_models=27,limits="No new climate values; no outcome-dependent selection; not a balanced initial-condition ensemble.")
    (out/"receipt.json").write_text(json.dumps(result,indent=2))
    print("MEMBER_GATE",json.dumps({k:v for k,v in result.items() if k!="stores"}),flush=True)
    print("MEMBER_COUNTS",json.dumps(dict(candidates=len(chosen),metadata_pass=len(accepted),models=len({r["model"] for r in accepted}),initial_condition_only=sum(r["initial_condition_only"] for r in accepted),missing=len(missing),failed=len(failed))),flush=True)
if __name__=="__main__":
    run(*map(Path,sys.argv[1:4]))
