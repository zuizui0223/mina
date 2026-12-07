"""Read the locked run's posterior and diagnostic artifacts into a local scratch directory."""
import argparse
import concurrent.futures
import hashlib
import json
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

RUN = "repos/zuizui0223/mina/actions/runs/47729767048"
API = "repos/zuizui0223/mina/actions/artifacts"
SOURCE = "e3c3c7793ec7d11e360c9439298594ecb6d77f15"
HERE = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("--rscript", default="Rscript")
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    run = json.loads(subprocess.check_output(["gh","api",RUN]))
    assert run["head_sha"] == SOURCE and run["conclusion"] == "success"
    artifacts = json.loads(subprocess.check_output(["gh","api",RUN+"/artifacts?per_page=100"]))["artifacts"]
    selected = [a for a in artifacts if a["name"] == "emperor-empirical-aggregate" or
                (a["name"].startswith("emperor-empirical-posterior-") and not a["name"].endswith("-ice"))]
    assert len(selected) == 10 and len({a["name"] for a in selected}) == 10
    receipt = [{k:a[k] for k in ("name","id","size_in_bytes","digest")} for a in sorted(selected,key=lambda x:x["name"])]
    frozen = HERE/"bridge_artifacts.json"
    if frozen.is_file():
        assert receipt == json.loads(frozen.read_text(encoding="utf-8")), "Artifact pins changed"
    def extract(a):
        with tempfile.TemporaryDirectory(dir=args.scratch) as tmp:
            archive = Path(tmp)/"artifact.zip"
            with archive.open("wb") as stream:
                subprocess.run(["gh","api",f"{API}/{a['id']}/zip"],stdout=stream,check=True)
            assert archive.stat().st_size == a["size_in_bytes"]
            with archive.open("rb") as stream:
                digest = hashlib.sha256()
                for chunk in iter(lambda: stream.read(1024*1024), b""):
                    digest.update(chunk)
            assert "sha256:"+digest.hexdigest() == a["digest"]
            with zipfile.ZipFile(archive) as z:
                if a["name"].endswith("-aggregate"):
                    (args.scratch/"all_fit_readbacks.json").write_bytes(z.read("all_fit_readbacks.json"))
                else:
                    fit = a["name"].split("posterior-")[1]
                    rds = Path(tmp)/"posterior.rds"
                    with z.open("joint_posterior.rds") as inp, rds.open("wb") as out:
                        shutil.copyfileobj(inp,out)
                    subprocess.run([args.rscript,str(HERE/"extract_beta.R"),str(rds),str(args.scratch/(fit+".csv"))],check=True)
            print("Verified", a["name"], flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(extract,selected))
    (args.scratch/"bridge_artifacts.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")

if __name__ == "__main__":
    main()
