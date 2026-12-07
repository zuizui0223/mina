"""Read exact public archive, selected data only; no original code execution or outcome fitting."""
import hashlib,json,sys,zipfile,re
from pathlib import Path
import requests
work=Path(sys.argv[1]);work.mkdir(parents=True,exist_ok=True)
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
url="https://zenodo.org/records/15374707/files/predatorEncountersWorkflowAndScripts.zip?download=1"
pin="8b4e2a70ba54ccf0fee9cd88bb863ba439017ea1af5e034fd7704503ef6eeeb7"
p=work/"source.zip"
s=hashlib.sha256();n=0
with requests.get(url,stream=True,timeout=(30,120),headers={"User-Agent":"Academic ecological source audit/1.0"}) as r:
    r.raise_for_status()
    with p.open("wb") as f:
        for b in r.iter_content(1048576):
            n+=len(b)
            if n>650_000_000:raise ValueError("archive exceeds cap")
            s.update(b);f.write(b)
assert s.hexdigest()==pin and n==498685485,"source differs"
wanted={"unetPredatorEncountersClean.RDS","vesselPositionData.RDS","krillFleetMovement.RDS","processedFilesProps20240502.csv"}
docs=[];members=[];sources=[]
with zipfile.ZipFile(p) as z:
    for i in z.infolist():
        if i.is_dir() or i.filename.startswith("__MACOSX/"):continue
        members.append({"name":i.filename,"size":i.file_size})
        nm=Path(i.filename).name
        if nm in wanted:
            assert i.file_size<100_000_000
            b=z.read(i);(work/nm).write_bytes(b)
            sources.append({"name":nm,"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b)})
        # Include Quarto/Rmarkdown workflow documents and code without running it.
        if re.search(r"\.(qmd|rmd|r|py|md|rmarkdown|html|ipynb|txt)$",i.filename,re.I) and i.file_size<3_000_000:
            b=z.read(i)
            txt=b.decode("utf-8",errors="replace")
            lines=[l.strip()[:380] for l in txt.splitlines() if re.search(r"unetPredatorEncountersClean|krillFleetMovement|processedFilesProps|krill.swarm|krill.pixel|bubble.trail|fishingHours|dive.time|predator.encounter|readRDS|saveRDS|krill\s*=",l,re.I)]
            docs.append({"name":i.filename,"relevant_lines":lines[:70]})
assert {x["name"] for x in sources}==wanted
result={"archive_sha256":pin,"members":members,"selected_files":sources,"docs":docs,"effect_estimates_computed":False}
(out/"source_schema_inventory.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
print("FISHERY_FILES "+json.dumps({"members":members,"selected_files":sources},separators=(",",":")),flush=True)
for d in docs:
    if d["relevant_lines"]:print("FISHERY_CODE "+json.dumps(d,ensure_ascii=False,separators=(",",":")),flush=True)
p.unlink()
