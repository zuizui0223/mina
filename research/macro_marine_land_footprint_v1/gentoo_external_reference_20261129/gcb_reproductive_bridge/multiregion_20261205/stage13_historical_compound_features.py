"""Stage 13 physical-only M3. Stage12 native extraction logic replayed with compound hook."""
import io,json,sys
from pathlib import Path
import numpy as np,pandas as pd,xarray as xr,fsspec
from scipy.spatial import cKDTree
from stage12_historical_features import old,unpack,PIN7,PIN8,YEARS,NAMES,prior_inputs,ice_fields
import stage13_compound_diagnostic as compound
PIN12="a263d4b22420cb8d3833ae33ec0adc2173ea3e04a9cf09ebb6643a58f97001bb"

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
    support=[];geom=[];annual=[];contrasts=[];compound_rows=[]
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
            compound_rows.extend(compound.series(fields,good,(d>2)&(d<=1000)&common,YEARS,site,regions[site]))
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
    return a,c,pd.DataFrame(support),pd.DataFrame(geom),summary,units,float(ds.elevation.values[depth]),pd.DataFrame(compound_rows)

def frame(raw,n):
    return pd.read_csv(io.BytesIO(raw[n]),float_precision="round_trip")
def replay(current,prior,keys):
    a=current.sort_values(keys).reset_index(drop=True)
    b=prior.sort_values(keys).reset_index(drop=True)
    pd.testing.assert_frame_equal(a,b,check_dtype=False,check_exact=False,rtol=0,atol=1e-11)
    return len(a)
def main():
    p7,p8,p12,out=map(Path,sys.argv[1:5]);out.mkdir(parents=True,exist_ok=True)
    ntests=compound.selftest()
    s7=unpack(p7,PIN7);s8=unpack(p8,PIN8);s12=unpack(p12,PIN12)
    previous=json.loads(s12["receipt.json"])
    assert previous["status"]=="CLIMATE_ONLY_M1_M2_FEATURES_EXTRACTED"
    anchors,regions,ref,expected,finger=prior_inputs(s7,s8)
    assert anchors==previous["anchors"]
    la,lo,V,ice,src=ice_fields(expected)
    assert src["grid_sha256"]==finger
    assert src["grid"]==previous["source_receipt"]["grid"]
    a,c,s,g,summary,units,depth,m=native(anchors,regions,ref,la,lo,V,ice)
    assert units==previous["glorys_units"] and depth==previous["glorys_surface_elevation"]
    counts=dict(annual_M1_M2=replay(a,frame(s12,"site_december_means_anomalies.csv"),["site","year"]),
        old_contrasts=replay(c,frame(s12,"climate_only_adjacent_contrasts.csv"),["site","year"]),
        support=replay(s,frame(s12,"support_replay.csv"),["site","radius_km"]),
        geometry=replay(g,frame(s12,"local_centre_mapping.csv"),["site","osi_index"]))
    assert counts["annual_M1_M2"]==600 and counts["old_contrasts"]==325 and counts["support"]==50
    assert len(m)==1800 and not m.duplicated(["site","year","multiplier"]).any()
    assert set(m.multiplier)=={.5,1.,2.}
    standard=m[m.multiplier==1.].copy().sort_values(["site","year"])
    standard["previous_year"]=standard.groupby("site").year.shift()
    standard["compound_prev"]=standard.groupby("site").compound_unmatched.shift()
    standard["compound_change"]=standard.groupby("site").compound_unmatched.diff()
    q=standard[standard.year>=2006][["region","site","year","previous_year","compound_prev","compound_change"]].copy()
    q["previous_year"]=q.previous_year.astype(int)
    assert len(q)==325 and np.isfinite(q[["compound_prev","compound_change"]]).all().all()
    assert ((q.compound_prev>=0)&(q.compound_prev<=1)&(q.compound_change.abs()<=1)).all()
    prior=frame(s12,"climate_only_adjacent_contrasts.csv")
    keys=["region","site","year","previous_year"]
    merged=prior.merge(q,on=keys,validate="one_to_one",how="inner",sort=False)
    assert len(merged)==len(prior)==325
    pd.testing.assert_frame_equal(merged[prior.columns],prior,check_exact=True)
    # Full-year absolute U_C and all signed partitions, not baseline-adjusted loss.
    metrics=[x for x in m if x not in ("region","site","year","multiplier","n_local","n_wide")]
    regional=m.groupby(["region","year","multiplier"],as_index=False)[metrics].mean()
    assert len(regional)==144
    rs={}
    for (reg,f),t in regional.query("year>=2005").groupby(["region","multiplier"]):
        t=t.sort_values("year")
        assert t.year.tolist()==list(range(2005,2019))
        rs.setdefault(reg,{})[str(f)]=dict(
            compound_unmatched_mean=float(t.compound_unmatched.mean()),
            compound_unmatched_range=[float(t.compound_unmatched.min()),float(t.compound_unmatched.max())],
            nonzero_years=int((t.compound_unmatched>0).sum()),
            compound_change_sd=float(t.compound_unmatched.diff().dropna().std(ddof=1)),
            mean_local_compound=float(t.local_compound.mean()),
            mean_wide_availability=float(t.wide_availability.mean()),
            mean_compound_recovered=float(t.compound_recovered.mean()),
            mean_unique_warming_freshening=float(t.unique_warming_freshening.mean()),
            mean_unique_warming_freshening_unmatched=float(t.unique_warming_freshening_unmatched.mean()))
    m.to_csv(out/"historical_compound_by_site_year_scale.csv",index=False)
    regional.to_csv(out/"historical_compound_regional_year_scale.csv",index=False)
    merged.to_csv(out/"climate_only_adjacent_contrasts_M1_M2_M3.csv",index=False)
    pd.testing.assert_frame_equal(pd.read_csv(out/"climate_only_adjacent_contrasts_M1_M2_M3.csv",float_precision="round_trip")[prior.columns],prior,check_exact=True)
    s.to_csv(out/"support_replay.csv",index=False)
    (out/"SOURCE_AND_USE.md").write_bytes(s12["SOURCE_AND_USE.md"])
    rec=dict(status="CLIMATE_ONLY_M3_EXTRACTED",stage12_replay=counts,synthetic_edge_cases_passed=ntests,
       input_pins={"stage7b":PIN7,"stage8b":PIN8,"stage12":PIN12},source_receipt=src,glorys_store=old.STORE,glorys_units=units,glorys_surface_elevation=depth,
       sites=25,regional_systems=2,annual_site_year_scale_rows=len(m),regional_year_scale_rows=len(regional),climate_only_contrast_rows=len(merged),
       scales=list(compound.MULT),standard=1.,thresholds={"sic_fraction":.1,"sst_C":.25,"sss_source_units":.1},
       reference="1995-2004 fixed per-local-centre December climatology",regional_summary_2005_2018=rs,
       all_M1_M2_features_preserved=True,eligible_matched_regions_verified=0,biological_data_read=False,real_models_fitted=False,alternative_product_verified=False,direct_observed_salinity_verified=False,
       boundary="Historical mean-to-annual forward physical analogue, not future climate climatology or biological validation; Pointe locations are the earlier 21 subcolonies, not six-island Viollat.")
    (out/"receipt.json").write_text(json.dumps(rec,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("STAGE13_COMPOUND",json.dumps({k:v for k,v in rec.items() if k!="source_receipt"},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
