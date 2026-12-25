"""Expanded physical geometry pilot; no manuscript or biological inference."""
import sys,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
import cmip6_offshore_accessibility as core

def expanded_frame(root,roster,out):
    f,b=core.native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    c=pd.read_csv(roster/"common_support.csv")
    b=b.merge(c[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108
    months=[201312,201401,201402]
    with ThreadPoolExecutor(max_workers=3) as ex: r=list(ex.map(core.old.acquire,months))
    assert all(x[1] is not None for x in r),"Original OSI mask unavailable"
    a=r[0][1];la,lo=a[:2]
    assert all(x[1][-1]==a[-1] for x in r)
    original=json.loads((root/"frozen_mask_receipt.json").read_text())
    assert original["grid_sha256"]==a[-1]
    valid=np.logical_and.reduce([x[1][3] for x in r])&np.isfinite(la)&np.isfinite(lo)&(la<-45)
    ids=np.flatnonzero(valid);la,lo=la[ids],(lo[ids]+180)%360-180
    tree=cKDTree(core.native.xyz(la,lo));entries=[];inner=set();outer=set()
    for t in b.itertuples():
        k=np.asarray(tree.query_ball_point(core.native.xyz([t.lat],[t.lon])[0],2*np.sin(1030/6371.0088/2)),int)
        d=core.geo_radius(t.lat,t.lon,la[k],lo[k])
        g=(d>2)&(d<=1000);k,d=k[g],d[g];outer.update(k.tolist())
        n=d<=300;entries.append((k[n],d[n]));inner.update(k[n].tolist())
    i=np.array(sorted(inner))
    with np.load(root/"frozen_mask.npz",allow_pickle=False) as z:
        assert len(i)==8256
        assert np.array_equal(ids[i],z["sample_id"]) and np.array_equal(la[i],z["lat"]) and np.array_equal(lo[i],z["lon"]),"300km mask replay failed"
    used=np.array(sorted(outer));lookup={k:i for i,k in enumerate(used)}
    entries=[(np.array([lookup[int(i)] for i in k],int),d) for k,d in entries]
    (out/"mask_receipt.json").write_text(json.dumps(dict(months=[x[2] for x in r],grid_sha256=a[-1],candidate_centers=len(used),inner_replayed=len(i),tile_count=len(b),radius_km=1000),indent=2))
    # Core extracts all centers, but its legacy classification still uses only 300km entries.
    return b,la[used],lo[used],ids[used],entries

def pinned_expanded_frame(root,roster,out):
    """Reuse ONLY geometry of a successful preregistered pilot.
    No OSI re-download, no climate outcome or validity read from pilot geometry.
    Reconstruct both distance domains and assert the exact frozen inner roster.
    """
    f,b=core.native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    c=pd.read_csv(roster/"common_support.csv")
    b=b.merge(c[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108
    with np.load(root/"expanded_mask.npz",allow_pickle=False) as z:
        ids,la,lo=(z[k].copy() for k in ("sample_id","lat","lon"))
    receipt=json.loads((root/"expanded_mask_receipt.json").read_text())
    original=json.loads((root/"frozen_mask_receipt.json").read_text())
    assert receipt["candidate_centers"]==34135 and receipt["inner_replayed"]==8256
    assert receipt["grid_sha256"]==original["grid_sha256"]
    assert len(ids)==len(la)==len(lo)==34135 and np.all(np.diff(ids)>0)
    assert np.isfinite(la).all() and np.isfinite(lo).all() and (la<-45).all()
    tree=cKDTree(core.native.xyz(la,lo));inner=set();outer=set();entries=[]
    for t in b.itertuples():
        k=np.asarray(tree.query_ball_point(core.native.xyz([t.lat],[t.lon])[0],2*np.sin(1030/6371.0088/2)),int)
        d=core.geo_radius(t.lat,t.lon,la[k],lo[k])
        g=(d>2)&(d<=1000);k,d=k[g],d[g];outer.update(k.tolist())
        n=d<=300;entries.append((k[n],d[n]));inner.update(k[n].tolist())
    assert len(outer)==len(ids)
    i=np.array(sorted(inner))
    with np.load(root/"frozen_mask.npz",allow_pickle=False) as z:
        assert len(i)==8256
        assert np.array_equal(ids[i],z["sample_id"]) and np.array_equal(la[i],z["lat"]) and np.array_equal(lo[i],z["lon"])
    (out/"mask_receipt.json").write_text(json.dumps(dict(receipt,geometry_source_artifact=15691291999,read_fields=["sample_id","lat","lon"]),indent=2))
    return b,la,lo,ids,entries

def replay(old,new):
    with np.load(old,allow_pickle=False) as a,np.load(new,allow_pickle=False) as b:
        j=np.searchsorted(b["sample_id"],a["sample_id"])
        assert np.all(j<len(b["sample_id"]))
        for k in ("sample_id","lat","lon","valid"):
            assert np.array_equal(a[k],b[k][j]),k
        assert np.allclose(a["mapping_km"],b["mapping_km"][j],atol=1e-7,rtol=0,equal_nan=True)
        valid=a["valid"]
        for k in ("past","early","late","ssp245_2041-2060","ssp245_2081-2100","ssp585_2041-2060","ssp585_2081-2100"):
            assert np.allclose(a[k][:,valid],b[k][:,j[valid]],atol=1e-8,rtol=0),k
        return {"replayed_centers":len(j),"expanded_centers":len(b["sample_id"]),"valid_inner":int(valid.sum())}

if __name__=="__main__":
    root,catalog,roster,out=map(Path,sys.argv[1:5])
    core.sample_frame=pinned_expanded_frame if (root/"expanded_mask.npz").exists() else expanded_frame
    core.extract(root,catalog,roster,out,sys.argv[5])
    result=replay(root/"frozen_mask.npz",out/"offshore_fields.npz") if sys.argv[5]=="BCC-CSM2-MR" else replay(Path(sys.argv[6]),out/"offshore_fields.npz")
    (out/"radius_replay.json").write_text(json.dumps(result,indent=2))
    print("RADIUS_MASK_AND_FIELDS_REPLAY",json.dumps(result),flush=True)
