"""Outcome-blind exact Signy GPS source support + corrected Palmer DOI."""
import hashlib,io,json,sys,zipfile
from pathlib import Path
from itertools import combinations
import numpy as np,pandas as pd,xarray as xr,fsspec
from scipy.spatial import cKDTree
import physical_source_pilot as old
import audit_stage7_source_semantics as sem
PIN4="99596d948068086c246308a4c9a7f0e5e6069f66b3351bc00c37a79f0f84da8b"
PIN7="930af8939741b313d2ab08b7bee855b20327cf84eff58d83bcd8a9976fa0dd61"
CORRECT="10.6073/pasta/cb20f29bb1113e986bfcff8873f7de97"
YEARS=tuple(range(1995,2019))
ROSTER=("A2","A3","A4","A64")
def unpack(p,pin):
    assert hashlib.sha256(p.read_bytes()).hexdigest()==pin
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        for line in z.read("SHA256SUMS").decode().splitlines():
            h,n=line.split(maxsplit=1);assert old.sha(z.read(n.strip().removeprefix("./")))==h
        return {n:z.read(n) for n in z.namelist() if not n.endswith("/")}
def corrected_palmer():
    sem.PAL=CORRECT
    result=sem.palmer()
    if result.get("doi")==CORRECT:
        result["correct_title_confirmed"]=any("reproduction success" in x.get("title","").casefold() for x in result.get("titles",[]))
        result["not_same_release_as_old_erddap"]=True
    result["endpoint_eligible"]=False
    result["boundary"]="A corrected bibliographic identity is not an ERDDAP crosswalk, verification of event/fate coding, or permission to fit outcomes."
    return result
def physical(s4,s7):
    r=json.loads(s4["receipt.json"])
    g=json.loads(s7["source_semantics.json"])["sources"]["signy"]
    assert r["months"]==24 and r["pilot_replayed"]
    assert g["all_four_have_unique_gps"] and g["roster"]==list(ROSTER)
    assert g["gps_csv_sha256"]=="8749ac44b1f9e75d1a889c876afde01574e57a9303588dcd426119dbcad02c92"
    assert len(g["all_four_georeferenced_adjacent_upper_bound"])==11
    anchors={"SIO":r["geometry"]["anchors"]["SIO"]}
    anchors.update({a["site"]:(a["lat"],a["lon"]) for a in g["gps_coordinates"] if a["site"] in ROSTER})
    assert set(anchors)=={"SIO",*ROSTER}
    old.YEARS=YEARS
    la,lo,V,src=old.ice()
    assert src["grid_sha256"]==r["source_receipt"]["grid_sha256"]
    assert {x["url"]:x["sha256"] for x in src["files"]}=={x["url"]:x["sha256"] for x in r["source_receipt"]["files"]}
    ds=xr.open_zarr(fsspec.get_mapper(old.STORE),consolidated=True)
    assert all(k in ds.variables for k in ("latitude","longitude","elevation","time","so","thetao"))
    y=np.asarray(ds.latitude.values);x=np.asarray(ds.longitude.values)
    assert y.ndim==x.ndim==1 and np.all(np.diff(y)>0)
    t=pd.DatetimeIndex(ds.time.values)
    depth=int(np.argmin(abs(ds.elevation.values)));assert abs(float(ds.elevation.values[depth])+0.49402499198913574)<1e-5
    imax=int(np.flatnonzero(y<=-50)[-1])
    def field(name,i):
        return np.asarray(ds[name].isel(time=int(i),elevation=depth,latitude=slice(0,imax+1)).load().values,dtype=float)
    sept=np.flatnonzero((t.year==2011)&(t.month==9));assert len(sept)==1
    a=field("so",sept[0]);assert a.shape==(imax+1,len(x))
    iy,ix=np.nonzero(np.isfinite(a)&(a>=20)&(a<=42))
    assert len(iy)==1101879
    universe=np.flatnonzero(V.any(0)&np.isfinite(la)&np.isfinite(lo)&(la<-50))
    radii={};sel=np.zeros(len(universe),bool)
    for site,(lat,lon) in anchors.items():
        d=old.GEOD.inv(np.full(len(universe),lon),np.full(len(universe),lat),lo[universe],la[universe])[2]/1000
        radii[site]=d;sel|=(d>2)&(d<=1000)
    ids=universe[sel];radii={k:d[sel] for k,d in radii.items()}
    tree=cKDTree(old.xyz(y[iy],x[ix]))
    _,near=tree.query(old.xyz(la[ids],lo[ids]),k=12)
    cy,cx=iy[near],ix[near]
    dd=old.GEOD.inv(np.repeat(lo[ids],12),np.repeat(la[ids],12),x[cx].ravel(),y[cy].ravel())[2].reshape(-1,12)
    j=np.argmin(dd,axis=1);row=np.arange(len(ids));gy=cy[row,j];gx=cx[row,j];dist=dd[row,j]/1000
    mapped=dist<=25
    sal=np.zeros((len(YEARS),len(ids)),bool);sst=sal.copy()
    for i,yr in enumerate(YEARS):
        ti=np.flatnonzero((t.year==yr)&(t.month==12));assert len(ti)==1
        sv=field("so",ti[0])[gy,gx];tv=field("thetao",ti[0])[gy,gx]
        sal[i]=np.isfinite(sv)&(sv>=20)&(sv<=42)
        sst[i]=np.isfinite(tv)&(tv>=-4)&(tv<=25)
        print("SIGNY_MONTH_SUPPORT",yr,int((V[i,ids]&mapped&sal[i]&sst[i]).sum()),flush=True)
    ice=V[:,ids];I=ice.all(0);S=sal.all(0);T=sst.all(0)
    common=mapped&I&S&T
    categories={"mapping_gt25":~mapped,"ice_invalid":mapped&~I,"salinity_only_invalid":mapped&I&~S&T,"temperature_only_invalid":mapped&I&S&~T,"both_ocean_invalid":mapped&I&~S&~T,"valid":common}
    assert np.all(np.stack(list(categories.values())).sum(0)==1)
    rows=[];months=[];masks={}
    ref=pd.read_csv(io.BytesIO(s4["calendar_support.csv"])).query('calendar=="full24" and anchor=="SIO"')
    rm=pd.read_csv(io.BytesIO(s4["monthly_support.csv"])).query('anchor=="SIO"')
    for site,d in radii.items():
        for R,nmin in [(100,5),(1000,20)]:
            z=(d>2)&(d<=R);good=z&common
            den=int(z.sum());n=int(good.sum());distinct=len(set(zip(gy[good],gx[good])))
            frac=n/den if den else 0.
            counts={k:int((z&a).sum()) for k,a in categories.items()};assert sum(counts.values())==den
            rec=dict(calendar="full24",anchor=site,radius_km=R,union_osi_centres=den,common_centres=n,distinct_glorys_cells=distinct,fraction=frac,passes=bool(n>=nmin and distinct>=nmin and frac>=.8),**counts,any_mapping_failure=int((z&~mapped).sum()),any_ice_invalid=int((z&~I).sum()),any_salinity_invalid=int((z&~S).sum()),any_temperature_invalid=int((z&~T).sum()))
            rows.append(rec);masks[(site,R)]=set(ids[good].tolist())
            for i,yr in enumerate(YEARS):
                months.append(dict(anchor=site,radius_km=R,year=yr,union_osi_centres=den,month_common=int((z&mapped&ice[i]&sal[i]&sst[i]).sum())))
            if site=="SIO":
                prior=ref[ref.radius_km==R].iloc[0]
                for k,v in rec.items():
                    if k=="fraction":assert abs(v-prior[k])<1e-12
                    else:assert v==prior[k],(k,v,prior[k])
    pd.testing.assert_frame_equal(pd.DataFrame(months).query('anchor=="SIO"').sort_values(["radius_km","year"]).reset_index(drop=True),rm.sort_values(["radius_km","year"]).reset_index(drop=True),check_dtype=False)
    assert len(rows)==10 and len(months)==240
    overlap=[]
    for a,b in combinations(ROSTER,2):
        aa,ab=anchors[a];ba,bb=anchors[b]
        km=old.GEOD.inv(ab,aa,bb,ba)[2]/1000
        for R in (100,1000):
            A=masks[(a,R)];B=masks[(b,R)];u=len(A|B)
            overlap.append(dict(a=a,b=b,radius_km=R,distance_km=km,intersection=len(A&B),union=u,jaccard=len(A&B)/u if u else None))
    return dict(status="EXACT_SOURCE_GPS_POINT_SUPPORT",anchors=anchors,source_receipt=src,prior_sio_rows_replayed=2,prior_sio_months_replayed=48,rows=rows,monthly_support=months,pairwise_common_grid_overlap=overlap,roster_adjacent_year_upper_bound=g["all_four_georeferenced_adjacent_upper_bound"],comment_rows=g["comment_rows"],limits="Source GPS points not historical survey polygons; four sites are one geographic group. Environmental support only; no biological eligibility or outcome fit.")
def main():
    s4,s7,out=map(Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True)
    a=unpack(s4,PIN4);b=unpack(s7,PIN7)
    pal=sem.safe(corrected_palmer)
    print("PALMER_CORRECTED_SOURCE",json.dumps(pal,default=str),flush=True)
    signy=physical(a,b)
    pd.DataFrame(signy["rows"]).to_csv(out/"signy_calendar_support.csv",index=False)
    pd.DataFrame(signy["monthly_support"]).to_csv(out/"signy_monthly_support.csv",index=False)
    pd.DataFrame(signy["pairwise_common_grid_overlap"]).to_csv(out/"signy_grid_overlap.csv",index=False)
    rec=dict(status="STAGE7B_OUTCOME_BLIND_COMPLETE",palmer=pal,signy=signy,eligible_matched_regions_verified=0,models_fitted=False,outcome_magnitudes_exported=False)
    (out/"receipt.json").write_text(json.dumps(rec,indent=2,ensure_ascii=False,allow_nan=False,default=str)+"\n")
    print("SIGNY_EXACT_SUPPORT",json.dumps({k:v for k,v in signy.items() if k not in ("source_receipt","monthly_support")},default=str),flush=True)
if __name__=="__main__":main()
