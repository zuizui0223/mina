"""Verify the archive subset used by B.8, online or from the preservation ZIP."""
import csv, hashlib, os, subprocess, sys, zipfile
from pathlib import Path

rows = list(csv.DictReader(Path(__file__).with_name("inputs.csv").open()))
assert len(rows) == len({r["filename"] for r in rows}) == 15
local = zipfile.ZipFile(sys.argv[1]) if len(sys.argv)>1 else None
with zipfile.ZipFile("climate.zip", "w") as out:
    for row in rows:
        name = row["filename"]
        print(name, flush=True)
        if local:
            data = local.read(name)
        else:
            url = f"https://api.github.com/repos/zuizui0223/mina/actions/artifacts/{row['artifact_id']}/zip"
            req = subprocess.run(["curl","-fsSL","--retry","3","--max-time","180",
                "-H","Authorization: Bearer "+os.environ["GH_TOKEN"],url], stdout=subprocess.PIPE)
            if req.returncode: raise RuntimeError("Unavailable artifact for "+name)
            data = req.stdout
        if len(data)!=int(row["bytes"]) or hashlib.sha256(data).hexdigest()!=row["sha256"]:
            raise ValueError("Input changed: "+name)
        out.writestr(zipfile.ZipInfo(name), data)
