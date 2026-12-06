"""Actual climate-only M1/M2 features. No reproductive source or model is read."""
import datetime,io,json,sys
from pathlib import Path
import numpy as np,pandas as pd,h5py,xarray as xr,fsspec
from scipy.spatial import cKDTree
import physical_source_pilot as old
from stage8b_pointe_exact_support import unpack
PIN7="e7551f4ba43b1087de3cc305c7f00acae821c7f2873d134bcb6012979841ad89"
PIN8="e72f0fc691d923a72fde38ed0552e62027bebf7b583cac3367b1f8b70aa9cbec"
YEARS=np.arange(1995,2019)
NAMES=("sic","sst","sss")
def attr(v):
    if isinstance(v,np.ndarray) and v.size==1:v=v.item()
    if isinstance(v,bytes):return v.decode()
    return str(v)
def grid_info(f):
    ice=f["ice_conc"]
    mapping=attr(ice.attrs.get("grid_mapping",""))
    candidates=[k for k in f if isinstance(f[k],h5py.Dataset) and attr(f[k].attrs.get("grid_mapping_name",""))=="lambert_azimuthal_equal_area"]
    assert len(candidates)>=1,"equal-area grid mapping unverified"
    if mapping:assert mapping in candidates,(mapping,candidates)
    assert "xc" in f and "yc" in f
    spacings={}
    for k in ("xc","yc"):
        q=f[k];a=np.asarray(q[:],float)
        units=attr(q.attrs.get("units","")).strip().lower()
        factor={"km":1000,"kilometer":1000,"kilometre":1000,"m":1,"meter":1,"metre":1}.get(units)
        assert factor is not None,(k,units)
        assert a.ndim==1 and np.allclose(np.abs(np.diff(a))*factor,25000,atol=1,rtol=0),(k,units)
        spacings[k]=dict(units=units,cells=len(a),spacing_m=float(np.abs(np.diff(a)).mean()*factor))
    assert f["lat"].shape==(len(f["yc"]),len(f["xc"]))
    return dict(mapping_name="lambert_azimuthal_equal_area",mapping_variable=mapping or candidates[0],axes=spacings,cell_area_m2=625000000.,weighting="equal-area centre approximation")
def ice_fields(expected):
    values=[];valid=[];recs=[];finger=None;lat=lon=None;grid=None
    for year in YEARS:
        raw,r=old.get(old.OSI.format(year=year));recs.append(r)
        assert expected[r["url"]]==r["sha256"],r["url"]
        with h5py.File(io.BytesIO(raw),"r") as f:
            assert attr(f.attrs["product_version"])=="3.1"
            d=datetime.datetime(1978,1,1)+datetime.timedelta(seconds=float(f["time"][0]))
            assert (d.year,d.month)==(year,12)
            g=grid_info(f)
            if grid is None:grid=g
            assert grid==g
            a=f["lat"][:].ravel();b=f["lon"][:].ravel()
            h=old.sha(np.ascontiguousarray(np.column_stack([a,b])).tobytes())
            if finger is None:lat,lon,finger=a,b,h
            assert h==finger
            x=f["ice_conc"][0].ravel();q=f["status_flag"][0].ravel()
            sic=x*float(f["ice_conc"].attrs["scale_factor"][0])
            good=(x!=int(f["ice_conc"].attrs["_FillValue"][0]))&(q!=int(f["status_flag"].attrs["_FillValue"][0]))&((q&3)==0)&(sic>=0)&(sic<=100)&np.isfinite(a)&np.isfinite(b)
            values.append(sic.astype(float)/100);valid.append(good)
        print("ICE_HASH_VERIFIED",int(year),flush=True)
    return lat,lon,np.stack(valid),np.stack(values),dict(release="3.1",grid_sha256=finger,files=recs,grid=grid)
def prior_inputs(s7,s8):
    a=json.loads(s7["receipt.json"])["signy"];b=json.loads(s8["receipt.json"])["pointe"]
    assert a["source_receipt"]["grid_sha256"]==b["source_receipt"]["grid_sha256"]
    ex={x["url"]:x["sha256"] for x in a["source_receipt"]["files"]}
    assert len(ex)==24 and ex=={x["url"]:x["sha256"] for x in b["source_receipt"]["files"]}
    anchors={};regions={};reference={}
    for r,src,proxy,expected in [("Signy",a,"SIO",4),("Pointe Geologie",b,"PIS",21)]:
        keys=[k for k in src["anchors"] if k!=proxy];assert len(keys)==expected
        for k in keys:
            assert k not in anchors
            anchors[k]=src["anchors"][k];regions[k]=r
        for row in src["rows"]:
            if row["anchor"] in keys:
                reference[(row["anchor"],row["radius_km"])]=row
    assert len(anchors)==25 and len(reference)==50
    return anchors,regions,reference,ex,a["source_receipt"]["grid_sha256"]
def native(anchors,regions,reference,la,lo,V,ice):
    ds=xr.open_zarr(fsspec.get_mapper(old.STORE),consolidated=True)
    assert all(k in ds.variables for k in ("latitude","longitude","elevation","time","so","thetao"))
    y=np.asarray(ds.latitude.values);x=np.asarray(ds.longitude.values)
    assert y.ndim==x.ndim==1 and np.all(np.diff(y)>0)
    t=pd.DatetimeIndex(ds.time.values)
    depth=int(np.argmin(abs(ds.elevation.values)));assert abs(float(ds.elevation.values[depth])+0.49402499198913574)<1e-5
    imax=int(np.flatnonzero(y<=-50)[-1])
    units={k:str(ds[k].attrs.get("units","")) for k in ("so","thetao")}
    # Celsius is required. Fail closed on an unrecognized/absent temperature unit.
    temp=units["thetao"].lower().replace(" ","").replace("_","")
    assert temp in ("degreesc","degreec","degc","celsius","degreecelsius","degreescelsius","°c","c"),units
    assert units["so"],units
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
    SST=np.zeros((24,len(ids)));SSS=SST.copy()
    for i,yr in enumerate(YEARS):
        ti=np.flatnonzero((t.year==yr)&(t.month==12));assert len(ti)==1
        SSS[i]=field("so",ti[0])[gy,gx]
        SST[i]=field("thetao",ti[0])[gy,gx]
        print("GLORYS_MONTH_EXTRACTED",int(yr),flush=True)
    valid_s=np.isfinite(SSS)&(SSS>=20)&(SSS<=42)
    valid_t=np.isfinite(SST)&(SST>=-4)&(SST<=25)
    V=V[:,ids]
    common=mapped&V.all(0)&valid_s.all(0)&valid_t.all(0)
    fields=np.stack([ice[:,ids],SST,SSS],axis=2)
    support=[];geom=[];annual=[];contrasts=[]
    for site,d in radii.items():
        for R,nmin in [(100,5),(1000,20)]:
            z=(d>2)&(d<=R);good=z&common
            den=int(z.sum());n=int(good.sum());distinct=len(set(zip(gy[good],gx[good])))
            frac=n/den
            p=reference[(site,R)]
            assert (den,n,distinct)==(p["union_osi_centres"],p["common_centres"],p["distinct_glorys_cells"]),(site,R)
            passed=bool(n>=nmin and distinct>=nmin and frac>=.8)
            assert passed==p["passes"] and passed
            support.append(dict(region=regions[site],site=site,radius_km=R,union_osi_centres=den,common_centres=n,distinct_glorys_cells=distinct,fraction=frac,passes=passed,mask_sha256=old.sha(np.asarray(ids[good],dtype="<i8").tobytes())))
            if R!=100:continue
            assert distinct==n
            for k in np.flatnonzero(good):
                geom.append(dict(region=regions[site],site=site,osi_index=int(ids[k]),osi_lat=float(la[ids[k]]),osi_lon=float(lo[ids[k]]),glorys_lat_index=int(gy[k]),glorys_lon_index=int(gx[k]),glorys_lat=float(y[gy[k]]),glorys_lon=float(x[gx[k]]),mapping_distance_km=float(dist[k]),site_distance_km=float(d[k]),area_weight=1/n))
            z=fields[:,good,:]
            assert np.isfinite(z).all()
            means=z.mean(axis=1);baseline=means[:10].mean(axis=0);anomaly=means-baseline
            assert np.allclose(anomaly[:10].mean(0),0,atol=1e-11)
            assert np.allclose(anomaly,(z-z[:10].mean(axis=0)).mean(axis=1),atol=1e-11)
            for i,yr in enumerate(YEARS):
                r=dict(region=regions[site],site=site,year=int(yr),reference=bool(yr<=2004),n_common_centres=n)
                for j,key in enumerate(NAMES):
                    r[key]=float(means[i,j]);r[key+"_reference"]=float(baseline[j]);r[key+"_anomaly"]=float(anomaly[i,j])
                annual.append(r)
                if yr>=2006:
                    r=dict(region=regions[site],site=site,year=int(yr),previous_year=int(yr-1),year_centered=float(yr-2011.5))
                    for j,key in enumerate(NAMES):
                        r[key+"_prev"]=float(anomaly[i-1,j])
                        change=anomaly[i,j]-anomaly[i-1,j]
                        assert abs(change-(means[i,j]-means[i-1,j]))<1e-11
                        r[key+"_change"]=float(change)
                    contrasts.append(r)
    assert len(annual)==600 and len(contrasts)==325 and len(support)==50
    a=pd.DataFrame(annual);c=pd.DataFrame(contrasts)
    assert not a.duplicated(["site","year"]).any() and not c.duplicated(["site","year"]).any()
    summary={}
    for region,g in a.groupby("region"):
        ann=g.groupby("year")[[k+"_anomaly" for k in NAMES]].mean().loc[2005:2018]
        ch=c[c.region==region].groupby("year")[[k+"_change" for k in NAMES]].mean()
        assert len(ann)==14 and len(ch)==13
        corr=ch.corr()
        def finite(v):return float(v) if np.isfinite(v) else None
        summary[region]=dict(sites=g.site.nunique(),annual_anomaly_ranges={k:[float(ann[k+"_anomaly"].min()),float(ann[k+"_anomaly"].max())] for k in NAMES},annual_change_sd={k:float(ch[k+"_change"].std(ddof=1)) for k in NAMES},change_correlations={f"{a}_{b}":finite(corr.loc[a+"_change",b+"_change"]) for a,b in (("sic","sst"),("sic","sss"),("sst","sss"))})
    return a,c,pd.DataFrame(support),pd.DataFrame(geom),summary,units,float(ds.elevation.values[depth])
def main():
    p7,p8,out=map(Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True)
    s7=unpack(p7,PIN7);s8=unpack(p8,PIN8)
    anchors,regions,ref,expected,finger=prior_inputs(s7,s8)
    la,lo,V,ice,src=ice_fields(expected);assert src["grid_sha256"]==finger
    annual,c,support,geom,summary,units,depth=native(anchors,regions,ref,la,lo,V,ice)
    for n,t in [("site_december_means_anomalies",annual),("climate_only_adjacent_contrasts",c),("support_replay",support),("local_centre_mapping",geom)]:
        t.to_csv(out/(n+".csv"),index=False)
    rec=dict(status="CLIMATE_ONLY_M1_M2_FEATURES_EXTRACTED",input_artifact_pins={"15979592402":PIN7,"15980234076":PIN8},anchors=anchors,site_count=25,regional_systems=2,calendar_rows=len(annual),candidate_climate_contrast_rows=len(c),prior_radius_rows_replayed=len(support),reference_years=list(range(1995,2005)),source_receipt=src,glorys_store=old.STORE,glorys_surface_elevation=depth,glorys_units=units,regional_descriptives=summary,eligible_matched_regions_verified=0,biological_data_read=False,real_models_fitted=False,M3_extracted=False,alternative_product_verified=False,direct_observed_salinity_verified=False,boundary="Source-coordinate physical candidates only; Pointe points correspond to the earlier 21-subcolony roster, not six-island Viollat aggregate. No biological contrasts, predictive gains, causal inference, or geographic independence.")
    (out/"receipt.json").write_text(json.dumps(rec,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    (out/"SOURCE_AND_USE.md").write_text("# Source attribution and traceability\nDerived climate-only point features from EUMETSAT OSI SAF OSI-450-a1 v3.1, DOI 10.15770/EUM_SAF_OSI_0023; and Copernicus Marine Service GLORYS12V1 GLOBAL_MULTIYEAR_PHY_001_030 DOI 10.48670/moi-00021, 202311 archived edition. Product license: https://marine.copernicus.eu/user-corner/service-commitments-and-licence. The receipt preserves source URLs, OSI checksums, geometry and computation provenance; retain these records and attribution in downstream use. No original gridded fields or biological observations included. Internal derived analytical inputs, not a final publicly deposited product. Review downstream license notices and data-author requirements before public release.\n")
    print("STAGE12_CLIMATE_FEATURES",json.dumps({k:v for k,v in rec.items() if k not in ("source_receipt","anchors")},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
