"""Extract preselected extra members at primary-model physical centers, no novelty calculations."""
import argparse,json,traceback
from pathlib import Path
import numpy as np
import pandas as pd
from native_model_gate import frame,open_store,geometry,extract_points,time_ix,AXES,EXPS,YEARS,GeometryHold
from geometry_equivalence import unique_centers,correspondence,geo_summary

def run(root,primary_catalog,additional_catalog,primary_dir,key,out):
    out.mkdir(parents=True,exist_ok=True)
    base=json.loads(primary_catalog.read_text());more=json.loads(additional_catalog.read_text())
    q=next(x for x in more["accepted"] if x["key"]==key);m=q["model"];member=q["member"]
    info=json.loads((primary_dir/"receipt.json").read_text())
    assert info["model"]==m and info["member"]==q["primary_member"] and info["status"]=="COMPLETE_ANNUAL_EXTRACTION"
    with np.load(primary_dir/"annual_native.npz") as a:
        py=a["grid_y"];px=a["grid_x"]
    _,b=frame(root)
    mapping=pd.read_csv(primary_dir/"mapping.csv").sort_values("tile").reset_index(drop=True)
    assert np.array_equal(mapping.tile,b.tile)
    p=next(x for x in base["stores"] if x["source_id"]==m and x["variable_id"]=="siconc" and x["experiment_id"]=="historical")
    with open_store(p) as ds:
        la,lo,_=geometry(ds,"siconc");ref=unique_centers(la,lo)
    reflookup={xy:i for i,xy in enumerate(zip(ref["y"],ref["x"]))}
    ids=np.array([reflookup.get(xy,-1) for xy in zip(py,px)])
    if (ids<0).any():raise GeometryHold(("primary cell not in unique centers",int((ids<0).sum())))
    primarycoords=pd.DataFrame(dict(grid_y=py,grid_x=px,grid_lat=ref["lat"][ids],grid_lon=ref["lon"][ids]))
    mm=mapping.merge(primarycoords,on=["grid_y","grid_x"],suffixes=("_archive","_ref"),validate="many_to_one")
    assert np.allclose(mm.grid_lat_archive,mm.grid_lat_ref,atol=1e-5,rtol=0) and np.allclose(mm.grid_lon_archive,mm.grid_lon_ref,atol=1e-5,rtol=0)
    stores={(x["variable_id"],x["experiment_id"]):x for x in more["stores"] if x["source_id"]==m and x["member_id"]==member}
    assert len(stores)==9 and all(x["status"]=="verified_metadata" for x in stores.values())
    geometry_rows=[];geos={};maps={}
    for e in EXPS:
        for v in AXES:
            with open_store(stores[v,e]) as ds:
                la,lo,_=geometry(ds,v);g=unique_centers(la,lo);time_ix(ds,e)
            ma,s=correspondence(ref,g);maps[v,e]=ma[ids];geos[v,e]=g
            geometry_rows.append(dict(variable=v,experiment=e,**geo_summary(g),**s,mapped_primary_cells=int((ma[ids]>=0).sum())))
    pd.DataFrame(geometry_rows).to_csv(out/"geometry_pairs.csv",index=False)
    if any(x["match_fraction"]<.95 for x in geometry_rows):raise GeometryHold(("non-equivalent extra-member grids",[(x["variable"],x["experiment"],x["match_fraction"]) for x in geometry_rows if x["match_fraction"]<.95]))
    common=np.logical_and.reduce([ma>=0 for ma in maps.values()])
    if not common.any():raise GeometryHold("zero matched primary cells")
    annual={"grid_y":py,"grid_x":px};cross=[]
    for e in EXPS:
        for v in AXES:
            ma=maps[v,e][common];g=geos[v,e]
            assert (ma>=0).all() and len(set(ma))==len(ma)
            yy,xx=g["y"][ma],g["x"][ma]
            with open_store(stores[v,e]) as ds:
                la,lo,_=geometry(ds,v);assert geo_summary(unique_centers(la,lo))==geo_summary(g)
                data=extract_points(ds,v,e,yy,xx)
            arr=np.full((len(YEARS[e]),len(py)),np.nan)
            arr[:,common]=data.reshape(len(YEARS[e]),4,len(ma)).mean(axis=1)
            annual[v+"__"+e]=arr
            cross.extend(dict(grid_y=int(y),grid_x=int(x),variable=v,experiment=e,native_y=int(a),native_x=int(c)) for y,x,a,c in zip(py[common],px[common],yy,xx))
            print("MEMBER_SOURCE_PASS",key,v,e,int(np.isfinite(arr).sum()),flush=True)
        annual[e+"_years"]=np.array(list(YEARS[e]))
    lookup={xy:i for i,xy in enumerate(zip(py,px))}
    ix=[lookup[xy] for xy in zip(mapping.grid_y,mapping.grid_x)]
    ok=mapping.distance_km.to_numpy()<=100
    for e in EXPS:
        for v in AXES:ok&=np.isfinite(annual[v+"__"+e][:,ix]).all(axis=0)
    np.savez_compressed(out/"annual_native.npz",**annual)
    pd.DataFrame(cross).to_csv(out/"cell_crosswalk.csv",index=False)
    result=q|dict(status="COMPLETE_MEMBER_EXTRACTION",matched_primary_cells=int(common.sum()),primary_cells=len(py),complete_tiles=int(ok.sum()),complete_recorded=int((ok&b.recorded_any).sum()),complete_area_pct=float(100*b.rock_area_m2[ok].sum()/b.rock_area_m2.sum()),min_geometry_match=min(x["match_fraction"] for x in geometry_rows))
    (out/"receipt.json").write_text(json.dumps(result,indent=2))
    print("ADDITIONAL_MEMBER_RESULT",json.dumps(result),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for a in ["root","primary_catalog","additional_catalog","primary_dir"]:p.add_argument(a,type=Path)
    p.add_argument("key");p.add_argument("out",type=Path);a=p.parse_args()
    try:run(a.root,a.primary_catalog,a.additional_catalog,a.primary_dir,a.key,a.out)
    except Exception as e:
        a.out.mkdir(parents=True,exist_ok=True)
        r=dict(key=a.key,status="GEOMETRY_HOLD" if isinstance(e,GeometryHold) else "TECHNICAL_HOLD",error=repr(e),traceback=traceback.format_exc())
        (a.out/"failure.json").write_text(json.dumps(r,indent=2))
        print("ADDITIONAL_MEMBER_RESULT",json.dumps(r),flush=True)
        raise
