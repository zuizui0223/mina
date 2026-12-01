"""Pre-outcome repair: mutually unique, physically equivalent coordinates only.
See GEOMETRY_EQUIVALENCE_ADDENDUM.md. No future novelty calculations."""
import argparse,json,math,sys,traceback
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from native_model_gate import (
    frame, open_store, geometry, time_ix, extract_points, normalize,
    metrics, xyz, arrayhash, GEOD, GeometryHold, AXES, EXPS, YEARS
)

def unique_centers(lat,lon):
    mask=np.isfinite(lat)&np.isfinite(lon)&(lat<-45)
    y,x=np.where(mask)
    a,b=lat[y,x],lon[y,x]
    if len(y)<100:raise GeometryHold(("insufficient southern coordinates",len(y)))
    u=xyz(a,b)
    dd=cKDTree(u).query(u,k=2)[0][:,1]
    sep=2*6371000*np.arcsin(np.clip(dd/2,0,1))
    keep=sep>=200
    if keep.sum()<100:raise GeometryHold(("insufficient unambiguous centers",int(keep.sum())))
    return dict(y=y[keep],x=x[keep],lat=a[keep],lon=b[keep],xyz=u[keep],shape=list(lat.shape),valid=int(len(y)),ambiguous_removed=int((~keep).sum()),unambiguous=int(keep.sum()),lat_sha256=arrayhash(lat),lon_sha256=arrayhash(lon))

def correspondence(base,other):
    j=cKDTree(other["xyz"]).query(base["xyz"],k=1)[1]
    i=cKDTree(base["xyz"]).query(other["xyz"],k=1)[1]
    _,_,d=GEOD.inv(base["lon"],base["lat"],other["lon"][j],other["lat"][j])
    good=(i[j]==np.arange(len(j)))&np.isfinite(d)&(d<=100)
    matched=int(good.sum());denom=min(len(j),len(i))
    fraction=matched/denom
    stats=dict(reciprocal_matches=matched,smaller_center_count=denom,match_fraction=fraction,max_matched_displacement_m=float(d[good].max()) if matched else None)
    return np.where(good,j,-1),stats

def geo_summary(g):
    return {k:g[k] for k in ("shape","valid","ambiguous_removed","unambiguous","lat_sha256","lon_sha256")}

def run(root,receipt,out,model):
    out.mkdir(parents=True,exist_ok=True)
    f,b=frame(root)
    meta=json.loads(receipt.read_text())
    assert model in meta["complete_models"]
    stores={(r["variable_id"],r["experiment_id"]):r for r in meta["stores"] if r["source_id"]==model}
    assert len(stores)==9 and all(r["status"]=="verified_metadata" for r in stores.values())
    info=dict(model=model,member=stores["siconc","historical"]["member_id"],institution=stores["siconc","historical"]["institution_id"],status="GEOMETRY_AUDIT_STARTED",rule="reciprocal_unique_100m_95pct_smaller_200m_separation")
    base_key=("siconc","historical")
    with open_store(stores[base_key]) as ds:
        la,lo,_=geometry(ds,"siconc");base=unique_centers(la,lo)
        time_ix(ds,"historical")
    maps={base_key:np.arange(len(base["y"]))}
    geos={base_key:base}
    rows=[dict(variable="siconc",experiment="historical",**geo_summary(base),reciprocal_matches=len(base["y"]),smaller_center_count=len(base["y"]),match_fraction=1.,max_matched_displacement_m=0.)]
    for key,store in stores.items():
        if key==base_key:continue
        v,e=key
        with open_store(store) as ds:
            la,lo,_=geometry(ds,v);other=unique_centers(la,lo);time_ix(ds,e)
        mapping,stat=correspondence(base,other)
        geos[key]=other;maps[key]=mapping
        rows.append(dict(variable=v,experiment=e,**geo_summary(other),**stat))
    pd.DataFrame(rows).to_csv(out/"geometry_pairs.csv",index=False)
    print("GEOMETRY_PAIRS",model,json.dumps(rows),flush=True)
    if any(r["match_fraction"]<.95 for r in rows):
        raise GeometryHold(("non-equivalent physical grids",[(r["variable"],r["experiment"],r["match_fraction"]) for r in rows if r["match_fraction"]<.95]))
    common=np.logical_and.reduce([x>=0 for x in maps.values()])
    common_before=int(common.sum())
    if common_before<100:raise GeometryHold(("joint equivalent centers",common_before))
    # Historical wetness only. No scenario value is used in geographic selection.
    for v in AXES:
        key=(v,"historical");g=geos[key];sel=np.flatnonzero(common);j=maps[key][sel]
        with open_store(stores[key]) as ds:
            la,lo,_=geometry(ds,v)
            assert arrayhash(la)==g["lat_sha256"] and arrayhash(lo)==g["lon_sha256"]
            ix=time_ix(ds,"historical")
            arr=normalize(ds[v].isel(time=[ix[0],ix[3]]).values,v,ds[v].attrs["units"])
        good=np.isfinite(arr[:,g["y"][j],g["x"][j]]).all(axis=0)
        common[sel[~good]]=False
    ids=np.flatnonzero(common)
    if len(ids)<100:raise GeometryHold(("joint equivalent wet cells",len(ids)))
    la,lo=base["lat"][ids],base["lon"][ids];tree=cKDTree(base["xyz"][ids]);co=xyz(f.lat.to_numpy(float),f.lon.to_numpy(float));near=tree.query(co,k=1)[1]
    mapping=[]
    for row,z,j in zip(f.itertuples(),co,near):
        x,y=float(row.lon),float(row.lat)
        d0=float(GEOD.inv(x,y,float(lo[j]),float(la[j]))[2])
        radius=2*math.sin(min(math.pi,(d0+1)/6300000)/2)+1e-12
        cand=np.array(tree.query_ball_point(z,radius),int)
        assert len(cand)>0 and j in cand
        dd=GEOD.inv(np.full(len(cand),x),np.full(len(cand),y),lo[cand],la[cand])[2]
        k=int(cand[np.lexsort((base["x"][ids[cand]],base["y"][ids[cand]],dd))[0]])
        i=ids[k];km=float(GEOD.inv(x,y,float(lo[k]),float(la[k]))[2]/1000)
        assert km<=d0/1000+1e-8
        mapping.append(dict(tile=row.tile,block=row.block,grid_y=int(base["y"][i]),grid_x=int(base["x"][i]),grid_lat=float(la[k]),grid_lon=float(lo[k]),distance_km=km,base_idx=int(i)))
    ref=b[["tile","block"]].merge(pd.DataFrame(mapping),on=["tile","block"],validate="one_to_one")
    assert len(ref)==1401 and np.array_equal(ref.tile,b.tile)
    selected=np.array(sorted(set(ref.base_idx),key=lambda i:(base["y"][i],base["x"][i])),int)
    py,px=base["y"][selected],base["x"][selected]
    annual={"grid_y":py,"grid_x":px}
    cross=[]
    for key,g in geos.items():
        j=maps[key][selected]
        assert (j>=0).all() and len(set(j))==len(j)
        cross.extend(dict(grid_y=int(y),grid_x=int(x),variable=key[0],experiment=key[1],native_y=int(yy),native_x=int(xx),lat=float(aa),lon=float(bb)) for y,x,yy,xx,aa,bb in zip(py,px,g["y"][j],g["x"][j],g["lat"][j],g["lon"][j]))
    pd.DataFrame(cross).to_csv(out/"cell_crosswalk.csv",index=False)
    ref.drop(columns="base_idx").to_csv(out/"mapping.csv",index=False)
    info["geometry"]=dict(joint_equivalent_before_wetness=common_before,joint_wet_cells=len(ids),distinct_cells=len(selected),matched_le100=int((ref.distance_km<=100).sum()),median_distance_km=float(ref.distance_km.median()),maximum_distance_km=float(ref.distance_km.max()),min_pair_fraction=min(r["match_fraction"] for r in rows))
    print("GEOMETRY_EQUIVALENCE_PASS",model,json.dumps(info["geometry"]),flush=True)
    for e in EXPS:
        for v in AXES:
            key=v,e;g=geos[key];j=maps[key][selected]
            with open_store(stores[key]) as ds:
                la,lo,_=geometry(ds,v)
                assert arrayhash(la)==g["lat_sha256"] and arrayhash(lo)==g["lon_sha256"]
                val=extract_points(ds,v,e,g["y"][j],g["x"][j])
            annual[v+"__"+e]=val.reshape(len(YEARS[e]),4,len(selected)).mean(axis=1)
            print("ANNUAL_SOURCE_PASS",model,v,e,"valid",int(np.isfinite(annual[v+"__"+e]).sum()),flush=True)
        annual[e+"_years"]=np.array(list(YEARS[e]))
        if e=="historical":
            hist,support=metrics(b,ref,annual)
            pd.DataFrame(hist).to_csv(out/"historical_diagnostics.csv",index=False)
            support.to_csv(out/"historical_support.csv",index=False)
            info["historical_complete_tiles"]=int(support.historical_complete.sum())
            print("HISTORICAL_DIAGNOSTICS",model,json.dumps(hist),flush=True)
            (out/"historical_receipt.json").write_text(json.dumps(info,indent=2))
    lookup={c:i for i,c in enumerate(zip(py,px))}
    ix=[lookup[c] for c in zip(ref.grid_y,ref.grid_x)]
    ok=(ref.distance_km.to_numpy()<=100)
    for e in EXPS:
        for v in AXES:
            a=annual[v+"__"+e];assert a.shape==(len(YEARS[e]),len(selected))
            ok&=np.isfinite(a[:,ix]).all(axis=0)
    info.update(status="COMPLETE_ANNUAL_EXTRACTION",complete_tiles=int(ok.sum()),complete_recorded=int((ok&b.recorded_any).sum()),complete_area_pct=float(100*b.rock_area_m2[ok].sum()/b.rock_area_m2.sum()))
    np.savez_compressed(out/"annual_native.npz",**annual)
    (out/"receipt.json").write_text(json.dumps(info,indent=2))
    print("MODEL_GATE",json.dumps(info),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("receipt",type=Path);p.add_argument("out",type=Path);p.add_argument("model");a=p.parse_args()
    try:run(a.root,a.receipt,a.out,a.model)
    except Exception as e:
        a.out.mkdir(parents=True,exist_ok=True)
        status="GEOMETRY_HOLD" if isinstance(e,GeometryHold) else "TECHNICAL_HOLD"
        record=dict(model=a.model,status=status,error=repr(e),traceback=traceback.format_exc())
        (a.out/"failure.json").write_text(json.dumps(record,indent=2))
        print("MODEL_GATE",json.dumps(record),flush=True)
        raise
