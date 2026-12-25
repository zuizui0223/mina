"""Technical repair only: reuse verified BCC pilot geographic mask.
Read ONLY sample_id/lat/lon from hash-verified source NPZ; no climate fields.
Recompute exactly the same frozen tile and distance geometry. Do not change
tolerance, period, model roster, validity gate, or any climate outcome.
"""
import sys,json,traceback
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
import cmip6_offshore_accessibility as core
def sample_frame(root,roster,out):
    f,b=core.native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    c=pd.read_csv(roster/"common_support.csv")
    assert len(c)==1401 and int(c.expanded.sum())==1362
    b=b.merge(c[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108
    with np.load(root/"frozen_mask.npz",allow_pickle=False) as z:
        ids=z["sample_id"].copy();la=z["lat"].copy();lo=z["lon"].copy()
    assert len(ids)==8256 and len(la)==len(lo)==len(ids) and len(np.unique(ids))==len(ids)
    assert np.all(np.diff(ids)>0) and np.isfinite(la).all() and np.isfinite(lo).all()
    tree=cKDTree(core.native.xyz(la,lo));entries=[];allids=set()
    for t in b.itertuples():
        k=np.asarray(tree.query_ball_point(core.native.xyz([t.lat],[t.lon])[0],2*np.sin(320/6371.0088/2)),int)
        d=core.geo_radius(t.lat,t.lon,la[k],lo[k]);g=(d>2)&(d<=core.R);k,d=k[g],d[g]
        entries.append((k,d));allids.update(k.tolist())
    assert len(allids)==len(ids)
    original=json.loads((root/"frozen_mask_receipt.json").read_text())
    assert original["candidate_centers"]==8256 and original["tile_count"]==1362
    (out/"mask_receipt.json").write_text(json.dumps({**original,"reused_from_artifact":15681976876,"read_fields":["sample_id","lat","lon"]},indent=2))
    return b,la,lo,ids,entries
if __name__=="__main__":
    core.sample_frame=sample_frame
    root,catalog,roster,out=map(Path,sys.argv[1:5])
    try:core.extract(root,catalog,roster,out,sys.argv[5])
    except Exception as e:
        out.mkdir(exist_ok=True,parents=True)
        rec=dict(status="TECHNICAL_HOLD",model=sys.argv[5],error=repr(e),traceback=traceback.format_exc())
        (out/"failure.json").write_text(json.dumps(rec,indent=2));print("OFFSHORE_FAILURE",json.dumps(rec),flush=True);raise
