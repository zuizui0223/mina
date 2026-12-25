"""Replay the physical/geographic part of the integrated manuscript from extracted archives.

No network I/O, no original-gridded-source acquisition, no food-web regression refit.
Inputs are immutable; outputs written into a new directory. 
"""
import argparse, hashlib, json, os, subprocess, sys, tempfile, zipfile
from pathlib import Path
import numpy as np
import pandas as pd

def main(root,out):
    root=root.resolve();out=out.resolve()
    if out.exists() and any(out.iterdir()):
        raise ValueError("Output directory must be new or empty")
    out.mkdir(parents=True,exist_ok=True)
    m=json.loads((root/"source_manifest.json").read_text())
    entries={r["name"]:r for r in m["entries"]}
    archives={}; verified=[]; reports=[]
    for name,r in entries.items():
        p=root/"inputs"/(str(r["id"])+".zip")
        if hashlib.sha256(p.read_bytes()).hexdigest()!=r["sha256"]:
            raise ValueError("SHA256 mismatch: "+name)
        with zipfile.ZipFile(p) as z:
            if z.testzip() is not None:raise ValueError("CRC "+name)
        archives[name]=p
        verified.append({"id":r["id"],"name":name,"bytes":p.stat().st_size,"sha256":r["sha256"]})
    code=root/"code"; phys=code/"physical";diag=code/"diagnostics";fig=code/"figures"
    env=os.environ.copy()
    env.update(OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",PYTHONDONTWRITEBYTECODE="1",MPLBACKEND="Agg")
    def execute(name,script,*args):
        path=out/name;path.mkdir(exist_ok=True)
        with (path/"run.log").open("w") as f:
            subprocess.run([sys.executable,str(script),*(str(v) for v in args)],cwd=root,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
        print("EXECUTED",name,flush=True)
        return path
    def member(z,name):
        v=[p for p in z.namelist() if Path(p).name==name]
        if len(v)!=1:raise ValueError(("member",name,v))
        return v[0]
    def csv_check(path,archive,membername=None,weight_col=False):
        with zipfile.ZipFile(archives[archive]) as z:
            a=pd.read_csv(z.open(member(z,membername or path.name)))
        b=pd.read_csv(path)
        if a.shape!=b.shape or list(a.columns)!=list(b.columns):
            raise AssertionError((path.name,a.shape,b.shape,list(a.columns),list(b.columns)))
        if weight_col:
            for i,(x,y) in enumerate(zip(a.weights,b.weights)):
                np.testing.assert_allclose(list(map(float,x.split(";"))),list(map(float,y.split(";"))),rtol=1e-10,atol=1e-12,err_msg=f"matching weights row {i}")
            a=a.drop(columns="weights");b=b.drop(columns="weights")
        pd.testing.assert_frame_equal(a,b,check_dtype=False,check_exact=False,rtol=1e-9,atol=1e-10)
        reports.append({"archive":archive,"table":path.name,"rows":len(b),"columns":len(b.columns),"status":"MATCH","tolerance":"rtol 1e-9; atol 1e-10; strings/labels exact"})
    def compare_json(a,b,label):
        if isinstance(a,dict):
            if not isinstance(b,dict) or set(a)!=set(b):raise AssertionError((label,"keys"))
            for k in a:compare_json(a[k],b[k],label+"/"+k)
        elif isinstance(a,list):
            if not isinstance(b,list) or len(a)!=len(b):raise AssertionError((label,"length"))
            for i,(x,y) in enumerate(zip(a,b)):compare_json(x,y,label+"/"+str(i))
        elif type(a) in (int,float) and type(b) in (int,float):
            if type(a)==type(b)==int:
                if a!=b:raise AssertionError((label,a,b))
            elif not np.isclose(a,b,rtol=1e-8,atol=1e-10,equal_nan=True):raise AssertionError((label,a,b))
        elif a!=b:raise AssertionError((label,a,b))
    def json_check(path,archive):
        with zipfile.ZipFile(archives[archive]) as z:
            a=json.loads(z.read(member(z,path.name)))
        b=json.loads(path.read_text())
        compare_json(a,b,path.name)
        reports.append({"archive":archive,"table":path.name,"status":"MATCH","tolerance":"rtol 1e-8; atol 1e-10; integer counts and strings exact"})
    with tempfile.TemporaryDirectory(prefix="mina-replay-") as tmp:
        alias=Path(tmp)
        for name,r in entries.items():
            p=archives[name]
            for dest in [name+".zip",str(r["id"])+".zip","github-actions-artifact-"+str(r["id"])+".zip"]:
                try:os.link(p,alias/dest)
                except OSError:
                    import shutil
                    shutil.copy2(p,alias/dest)
        # Original scripts continue using the pinned reference archives rather than
        # rewriting ZIP bytes; upstream outputs are checked separately against them.
        p=execute("historical",phys/"common_polynya_v29b.py",archives["ice"],archives["hydro"],archives["native_polynya"],out/"historical",entries["native_polynya"]["sha256"])
        for n in ["shared_aug_oct_tiles.csv","winter_vs_aug_nov_tiles.csv"]:csv_check(p/n,"polynya")
        json_check(p/"result.json","polynya")
        p=execute("matching",phys/"terrain_match_v30b.py",archives["terrain"],archives["polynya"],out/"matching",entries["terrain"]["sha256"])
        csv_check(p/"matching_weights.csv","terrain_match",weight_col=True);json_check(p/"result.json","terrain_match")
        p=execute("terrain_residual",phys/"terrain_residual_v30c.py",archives["terrain"],archives["polynya"],out/"terrain_residual",entries["terrain"]["sha256"])
        json_check(p/"residual.json","terrain_match")
        args=[archives["ice"],archives["hydro"],archives["terrain"],out/"future"]
        for model in ["ACCESS-CM2","BCC-CSM2-MR","CESM2"]:args.extend([archives[model],entries[model]["sha256"]])
        p=execute("future",phys/"future_physical_v31c.py",*args)
        csv_check(p/"primary_tile_scenarios.csv","future")
        json_check(p/"result.json","future")
        for tag,script,arc,names in [
            ("joint","joint_novelty.py","joint",["joint_summary.csv","correlations.csv","rank_novelty.csv"]),
            ("species","species_exposure.py","species",["species_exposure.csv","common_block.csv"]),
            ("polynya_overlap","polynya_future_overlap.py","polynya_overlap",["summary.csv","blocks.csv","quartiles.csv","local_quartiles.csv","species.csv","tiles.csv"]),
            ("land_overlap","land_marine_overlap.py","land",["stock.csv","local.csv","quartiles.csv","traits.csv","species.csv","consensus.csv","tiles.csv"])
        ]:
            p=execute(tag,diag/script,alias,out/tag)
            for n in names:csv_check(p/n,arc)
        p=execute("audit",fig/"audit_v04.py",alias,out/"audit"/"audit_v04.json")
        json_check(p/"audit_v04.json","figures_v04")
        p=execute("figures",fig/"make_figures_v04.py",alias,out/"figures")
        for i in range(1,5):
            for suffix in [".png",".svg"]:
                fs=list(p.glob(f"Fig{i}_*"+suffix))
                if len(fs)!=1 or fs[0].stat().st_size<1000:raise AssertionError(("missing figure",i,suffix))
        reports.append({"stage":"figures","status":"RENDERED","note":"Figure 2 redraws frozen coefficient tables; biological regressions not refitted. Image bytes need not match across rendering libraries."})
    import platform, scipy, pyproj, matplotlib
    result={"status":"PASS_PHYSICAL_DERIVED_REPLAY","input_archives":verified,"comparisons":reports,"runtime":{"python":platform.python_version(),"numpy":np.__version__,"pandas":pd.__version__,"scipy":scipy.__version__,"pyproj":pyproj.__version__,"matplotlib":matplotlib.__version__},"scope":"Extracted monthly/native-cell physical data through derived summary, matching, scenario and exposure tables and figure generation. Not independent ecological replication or raw satellite/model extraction.", "biological_refit":m["biological_refit"]}
    (out/"replay_receipt.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("PASS",len(verified),"input archives,",len(reports),"checks",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("bundle",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    main(a.bundle,a.output)
