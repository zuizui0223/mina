"""Repack exact existing physical replay inputs for anonymous-format review.
No new climate/biological data acquisition or analysis selection; no biological rows."""
import json,hashlib,zipfile,sys,shutil
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
KEEP={
"frame":["opportunity_tiles.csv"],
"ice":["marine_tiles_30yr.csv","monthly_120.csv"],
"hydro":["hydro_tiles.csv","hydro_monthly.csv"],
"native_polynya":["monthly.csv","winter.csv","result.json"],
"terrain":["terrain_tiles.csv","result.json","source_geometry.json"],
"polynya":["shared_aug_oct_tiles.csv","winter_vs_aug_nov_tiles.csv","result.json"],
"terrain_match":["matching_weights.csv","residual.json","result.json"],
"ACCESS-CM2":["result.json","mapping.csv","native_monthly.npz","source_metadata.json","tile_model_periods.csv"],
"BCC-CSM2-MR":["result.json","mapping.csv","native_monthly.npz","source_metadata.json","tile_model_periods.csv"],
"CESM2":["result.json","mapping.csv","native_monthly.npz","source_metadata.json","tile_model_periods.csv"],
"future":["primary_tile_scenarios.csv","result.json"],
"joint":["correlations.csv","joint_summary.csv","rank_novelty.csv"],
"species":["common_block.csv","species_exposure.csv"],
"polynya_overlap":["local_quartiles.csv","quartiles.csv","blocks.csv","species.csv","summary.csv","tiles.csv"],
"land":["consensus.csv","local.csv","quartiles.csv","species.csv","stock.csv","tiles.csv","traits.csv"]}
def build(old,out):
    out.mkdir(parents=True,exist_ok=False);(out/"inputs").mkdir()
    m=json.loads((old/"source_manifest.json").read_text())
    e={a["name"]:a for a in m["entries"]}
    rep={};members=[];rows=[]
    for role,names in KEEP.items():
        orig=old/"inputs"/(str(e[role]["id"])+".zip")
        assert sha(orig.read_bytes())==e[role]["sha256"]
        dst=out/"inputs"/(role+".zip")
        with zipfile.ZipFile(orig) as z,zipfile.ZipFile(dst,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as zz:
            assert z.testzip() is None
            for n in names:
                b=z.read(n);v=b
                if role=="future" and n=="result.json":
                    d=json.loads(b)
                    for model in ["ACCESS-CM2","BCC-CSM2-MR","CESM2"]:
                        assert d["model_support"][model]["archive_sha256"]==e[model]["sha256"]
                        d["model_support"][model]["archive_sha256"]=rep[e[model]["sha256"]]
                    v=(json.dumps(d,indent=2,allow_nan=False)+"\n").encode()
                zi=zipfile.ZipInfo(n,(2020,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;zz.writestr(zi,v)
                members.append(dict(role=role,member=n,identical=v==b,sha256=sha(v)))
        rep[e[role]["sha256"]]=sha(dst.read_bytes())
        rows.append(dict(name=role,sha256=rep[e[role]["sha256"]],role=e[role]["role"]))
    assert len(members)==52 and sum(x["identical"] for x in members)==51
    assert [(x["role"],x["member"]) for x in members if not x["identical"]]==[("future","result.json")]
    for folder in ["physical","diagnostics"]:
        for src in (old/"code"/folder).glob("*.py"):
            t=src.read_text()
            for a,b in rep.items():t=t.replace(a,b)
            p=out/"code"/folder/src.name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(t)
    t=(old/"replay_bundle.py").read_text().replace('p=root/"inputs"/(str(r["id"])+".zip")','p=root/"inputs"/(name+".zip")').replace('"id":r["id"],','').replace('prefix="mina-replay-"','prefix="physical-replay-"').replace('for dest in [name+".zip",str(r["id"])+".zip","github-actions-artifact-"+str(r["id"])+".zip"]:','for dest in [name+".zip"]:')
    a=t.index('        p=execute("audit",');b=t.index('    import platform, scipy',a);t=t[:a]+t[b:]
    t=t.replace("and figure generation.","(legacy numerical tables; superseded figures omitted).")
    (out/"replay_bundle.py").write_text(t)
    (out/"source_manifest.json").write_text(json.dumps(dict(entries=rows,biological_refit="Separate held biological panel; not part of this physical replay."),indent=2)+"\n")
    shutil.copy2(old/"requirements.txt",out/"requirements_original.txt")
    (out/"repack_receipt.json").write_text(json.dumps(dict(status="PHYSICAL_NEUTRAL_ROLE_REPACK",members=members,identical=51,metadata_only_changed=1,archives=15),indent=2))
    print("REPACK_PASS",len(rows),len(members),flush=True)
if __name__=="__main__":build(*map(Path,sys.argv[1:3]))
