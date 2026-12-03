"""DJF offshore climate accessibility: frozen physical pilot (not penguin SDM).
Original three accepted CMIP6 models, exact pinned nine stores/model. Common
coastal roster 1362 tiles; fixed 25km OSI SAF marine grid from mask-only DJF
2013/14, no observed climate values used. 2–300km geodesic search from tile.
Use reciprocal unambiguous native coordinates (<=100m, >=95% correspondence);
nearest joint historically wet native center <=100km, map to fixed equal-area
sample centers. No interpolation; record native mapping distances/duplicates.
Require >=5 sampled centers within 100km and >=20 within 300km, >=80% of
fixed mask support in both rings, complete historical/future monthly data.
Reference: model's own 1995–2014 calendar-month DJF climatological vectors at
all valid fixed sample centers within 100km (equal center and month weight).
Future: 2041–2060 and 2081–2100 SSP245/585, same month and common support.
Componentwise tolerances SIC 10pp, SST .25C, SSS .1, fixed 0.5/1/2 sensitivity.
Categories mutually exclusive: analogue <=100km, >100–150, >150–300,
none within 300km. No extrapolation past radius, no route feasibility or
future abundance. Historical split 1995–2004 -> 2005–2014 as internal
variability comparator, not a calibrated forecast or equal-duration contrast.
Report model-specific support, area and recorded labels; no pooling across
models before intersection audit. No GPS target, no EN4/SST substitution.
"""
import sys,json,math,traceback
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"ensemble_expansion"))
import native_model_gate as native
from geometry_equivalence import unique_centers,correspondence
import gps_sic_truncation as old
AXES=("siconc","tos","sos")
SCALE=np.array([10.,.25,.1])
MULT=(.5,1.,2.)
PERIODS={"historical":((1995,2014),),"ssp245":((2041,2060),(2081,2100)),"ssp585":((2041,2060),(2081,2100))}
MONTHS=(1,2,12)
R=300.
def periods(e):
    return [(y,m) for lo,hi in PERIODS[e] for y in range(lo,hi+1) for m in MONTHS]
def timeindices(ds,e):
    want=periods(e);wanted=set(want);t=ds.time.values
    ix=[i for i,x in enumerate(t) if (int(x.year),int(x.month)) in wanted]
    assert [(int(t[i].year),int(t[i].month)) for i in ix]==want,(e,len(ix),len(want))
    return ix
def model_extract(ds,v,e,py,px):
    import xarray as xr
    da=ds[v];dims=da.dims[1:];ix=timeindices(ds,e);parts=[]
    for i in range(0,len(ix),30):
        q=da.isel(time=xr.DataArray(ix[i:i+30],dims="season_month"),**{dims[0]:xr.DataArray(py,dims="native_cell"),dims[1]:xr.DataArray(px,dims="native_cell")})
        x=native.normalize(q.transpose("season_month","native_cell").values,v,da.attrs["units"])
        assert x.shape==(len(ix[i:i+30]),len(py))
        parts.append(x)
    return np.concatenate(parts)
def geo_radius(lat,lon,la,lo):
    return native.GEOD.inv(np.full(len(la),lon),np.full(len(la),lat),lo,la)[2]/1000
def sample_frame(root,roster,out):
    f,b=native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    c=pd.read_csv(roster/"common_support.csv")
    assert len(c)==1401 and int(c.expanded.sum())==1362
    b=b.merge(c[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108
    # Use source status/validity only, no climate values from the reference mask.
    months=[201312,201401,201402]
    with ThreadPoolExecutor(max_workers=3) as ex:r=list(ex.map(old.acquire,months))
    assert all(x[1] is not None for x in r)
    a=r[0][1];la,lo=a[:2];assert all(x[1][-1]==a[-1] for x in r)
    valid=np.logical_and.reduce([x[1][3] for x in r])&np.isfinite(la)&np.isfinite(lo)&(la<-45)
    ids=np.flatnonzero(valid);la,lo=la[ids],(lo[ids]+180)%360-180
    tree=cKDTree(native.xyz(la,lo));entries=[];allids=set()
    for t in b.itertuples():
        k=np.asarray(tree.query_ball_point(native.xyz([t.lat],[t.lon])[0],2*np.sin(320/6371.0088/2)),int)
        d=geo_radius(t.lat,t.lon,la[k],lo[k]);g=(d>2)&(d<=R);k,d=k[g],d[g]
        entries.append((k,d));allids.update(k.tolist())
    used=np.array(sorted(allids));lookup={k:i for i,k in enumerate(used)}
    entries=[(np.array([lookup[int(i)] for i in k],int),d) for k,d in entries]
    (out/"mask_receipt.json").write_text(json.dumps(dict(months=[x[2] for x in r],grid_sha256=a[-1],candidate_centers=len(used),tile_count=len(b)),indent=2))
    return b,la[used],lo[used],ids[used],entries
def extract(root,catalog,roster,out,model):
    out.mkdir(exist_ok=True,parents=True)
    b,slat,slon,sid,entries=sample_frame(root,roster,out)
    meta=json.loads(catalog.read_text());frozen=json.loads((roster/"roster.json").read_text());assert model in frozen["sets"]["expanded"]
    stores={(r["variable_id"],r["experiment_id"]):r for r in meta["stores"] if r["source_id"]==model}
    assert len(stores)==9 and all(r["status"]=="verified_metadata" for r in stores.values())
    gs={};maps={};base_key=("siconc","historical");pairs=[]
    for key in [base_key]+sorted(set(stores)-{base_key}):
        v,e=key
        with native.open_store(stores[key]) as ds:
            la,lo,_=native.geometry(ds,v);g=unique_centers(la,lo);timeindices(ds,e)
        gs[key]=g
        if key==base_key:
            ref=g;maps[key]=np.arange(len(g["y"]));continue
        m,stat=correspondence(ref,g);maps[key]=m;pairs.append(dict(variable=v,experiment=e,**stat))
    assert all(p["match_fraction"]>=.95 for p in pairs),pairs
    common=np.logical_and.reduce([x>=0 for x in maps.values()])
    for v in AXES:
        key=(v,"historical");g=gs[key];sel=np.flatnonzero(common);j=maps[key][sel]
        with native.open_store(stores[key]) as ds:
            ix=timeindices(ds,"historical")
            q=native.normalize(ds[v].isel(time=[ix[0],ix[1],ix[2]]).values,v,ds[v].attrs["units"])
        good=np.isfinite(q[:,g["y"][j],g["x"][j]]).all(0);common[sel[~good]]=False
    ids=np.flatnonzero(common);assert len(ids)>=100
    tree=cKDTree(ref["xyz"][ids]);_,j=tree.query(native.xyz(slat,slon));mapped=ids[j]
    md=native.GEOD.inv(slon,slat,ref["lon"][mapped],ref["lat"][mapped])[2]/1000
    geo_ok=np.isfinite(md)&(md<=100)
    selected=np.unique(mapped[geo_ok]);assert len(selected)>=100
    print("OFFSHORE_GEOMETRY",json.dumps(dict(model=model,centers=len(sid),mapped=int(geo_ok.sum()),native=len(selected),mapping_median_km=float(np.median(md[geo_ok])),pairs=pairs)),flush=True)
    back=np.searchsorted(selected,mapped);back[~geo_ok]=0
    fields={};source_receipts=[]
    for e in PERIODS:
        for v in AXES:
            key=(v,e);g=gs[key];j=maps[key][selected]
            with native.open_store(stores[key]) as ds:
                la,lo,_=native.geometry(ds,v)
                assert native.arrayhash(la)==g["lat_sha256"] and native.arrayhash(lo)==g["lon_sha256"]
                x=model_extract(ds,v,e,g["y"][j],g["x"][j])
            fields[(e,v)]=x
            source_receipts.append(dict(variable=v,experiment=e,shape=list(x.shape),finite=int(np.isfinite(x).sum()),zstore=stores[key]["zstore"],metadata_sha256=stores[key]["metadata_sha256"]))
            print("OFFSHORE_EXTRACTED",model,v,e,list(x.shape),flush=True)
    ok_native=np.logical_and.reduce([np.isfinite(x).all(0) for x in fields.values()])
    good=geo_ok&ok_native[back]
    def clim(e,start,stop):
        date=periods(e);sel=np.array([start<=y<=stop for y,m in date])
        assert sel.sum()==(stop-start+1)*3
        return np.stack([fields[e,v][sel].reshape(stop-start+1,3,len(selected)).mean(0) for v in AXES],-1)[:,back,:]
    past=clim("historical",1995,2014);early=clim("historical",1995,2004);late=clim("historical",2005,2014)
    scenarios=[("historical_split","2005-2014",early,late)]
    for e in ("ssp245","ssp585"):
        for y,z in PERIODS[e]:scenarios.append((e,f"{y}-{z}",past,clim(e,y,z)))
    support=[];rows=[]
    for i,(k,d) in enumerate(entries):
        t=b.iloc[i];g=good[k];nr=d<=100
        raw100=int(nr.sum());raw300=len(k);n100=int((g&nr).sum());n300=int(g.sum())
        keep=n100>=5 and n300>=20 and n100/max(raw100,1)>=.8 and n300/max(raw300,1)>=.8
        support.append(dict(tile=int(t.tile),rock_area_m2=float(t.rock_area_m2),recorded_any=bool(t.recorded_any),recorded_ADPE=bool(t.recorded_ADPE),recorded_CHPE=bool(t.recorded_CHPE),recorded_GEPE=bool(t.recorded_GEPE),n100=n100,n300=n300,raw100=raw100,raw300=raw300,eligible=keep,distinct_native100=int(len(np.unique(back[k[g&nr]]))),distinct_native300=int(len(np.unique(back[k[g]])))))
        if not keep:continue
        q=k[g&nr];c=k[g];r=d[g]
        for exp,period,a,z in scenarios:
            for f in MULT:
                cat=np.zeros(4);dist=[]
                for m in range(3):
                    tree=cKDTree(z[m,c]/SCALE);hits=tree.query_ball_point(a[m,q]/SCALE,r=f+1e-10,p=np.inf)
                    dd=np.array([r[h].min() if len(h) else np.inf for h in hits])
                    cat+=np.array([(dd<=100).mean(),((dd>100)&(dd<=150)).mean(),((dd>150)&(dd<=300)).mean(),np.isinf(dd).mean()])/3
                assert abs(cat.sum()-1)<1e-9
                rows.append(dict(tile=int(t.tile),scenario=exp,period=period,multiplier=f,local=float(cat[0]),extension_100_150=float(cat[1]),extension_150_300=float(cat[2]),none300=float(cat[3])))
    s=pd.DataFrame(support);d=pd.DataFrame(rows)
    s.to_csv(out/"tile_support.csv",index=False);d.to_csv(out/"tile_accessibility.csv",index=False)
    np.savez_compressed(out/"offshore_fields.npz",sample_id=sid,lat=slat,lon=slon,valid=good,mapping_km=md,native_index=back,past=past,early=early,late=late,**{e+"_"+p: z for e,p,a,z in scenarios})
    summary=[]
    if len(d):
        x=d.merge(s,on="tile",validate="many_to_one");metrics=["local","extension_100_150","extension_150_300","none300"]
        for (e,p,f),a in x.groupby(["scenario","period","multiplier"]):
            for label,sel in [("all",np.ones(len(a),bool)),("recorded",a.recorded_any),("ADPE",a.recorded_ADPE),("CHPE",a.recorded_CHPE),("GEPE",a.recorded_GEPE)]:
                b1=a[sel]
                if len(b1):summary.append(dict(scenario=e,period=p,multiplier=float(f),group=label,n=len(b1),**{v:float(b1[v].mean()) for v in metrics}))
    receipt=dict(status="EXECUTED" if len(d) else "SUPPORT_HOLD",model=model,institution=stores[base_key]["institution_id"],sample_centers=len(sid),mapped_centers=int(geo_ok.sum()),complete_centers=int(good.sum()),distinct_native=int(len(selected)),eligible_tiles=int(s.eligible.sum()),eligible_recorded=int(s.loc[s.eligible,"recorded_any"].sum()),median_native100=float(s.loc[s.eligible,"distinct_native100"].median()) if s.eligible.any() else None,geometry=pairs,sources=source_receipts,summary=summary,limits="Model-internal calendar DJF climatology. Fixed equal-area OSI sampling centres mapped to native centres (up to 100km); no independent 25km climate resolution, no observational calibration, no biologically validated climate tolerance. Model-specific support; intersect before comparing models. Native 100km mapping is coarse; physical accessibility metric not travel path or penguin habitat.")
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2,allow_nan=False))
    print("OFFSHORE_RESULT",json.dumps({k:v for k,v in receipt.items() if k not in ("sources","geometry")},allow_nan=False),flush=True)
if __name__=="__main__":
    root,catalog,roster,out=map(Path,sys.argv[1:5])
    try:extract(root,catalog,roster,out,sys.argv[5])
    except Exception as e:
        out.mkdir(exist_ok=True,parents=True)
        rec=dict(status="TECHNICAL_HOLD",model=sys.argv[5],error=repr(e),traceback=traceback.format_exc())
        (out/"failure.json").write_text(json.dumps(rec,indent=2));print("OFFSHORE_FAILURE",json.dumps(rec),flush=True);raise
