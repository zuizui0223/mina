"""Outcome-blind exact Pointe source-centroid support and EDI landing links."""
import hashlib,io,json,sys,zipfile
from pathlib import Path
from itertools import combinations
import numpy as np,pandas as pd,xarray as xr,fsspec
from scipy.spatial import cKDTree
import physical_source_pilot as old
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin,urlparse
from pyproj import CRS,Transformer
PIN4="99596d948068086c246308a4c9a7f0e5e6069f66b3351bc00c37a79f0f84da8b"
PIN8="e15a858adec444821bc287fb24bff85691e4aa2fa2a75045ad4400935c803794"
PINSOURCE="9f7fbed09b8c47e5c1b16ac9b31b735ba97f88c37c5ffe3c058583501236d4cd"
GPSPIN="07848a874ad677e7552b304edaa7b253540aa92cd97a356a4d3e0681ce303065"
CORRECT="10.6073/pasta/cb20f29bb1113e986bfcff8873f7de97"
YEARS=tuple(range(1995,2019))
PROXY="PIS"
def unpack(p,pin):
    assert hashlib.sha256(p.read_bytes()).hexdigest()==pin
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        for line in z.read("SHA256SUMS").decode().splitlines():
            h,n=line.split(maxsplit=1);assert old.sha(z.read(n.strip().removeprefix("./")))==h
        return {n:z.read(n) for n in z.namelist() if not n.endswith("/")}
def landing():
    u="https://portal.edirepository.org/nis/mapbrowse?packageid=knb-lter-pal.93.7"
    try:
        r=requests.get(u,timeout=(10,20),headers={"User-Agent":"academic-metadata-audit/1.0"})
        out=dict(status="EXACT_METADATA_HOLD",http=r.status_code,url=r.url)
        if r.status_code!=200:return out
        b=r.content;assert len(b)<3000000
        soup=BeautifulSoup(b,"html.parser")
        candidates=[]
        for a in soup.find_all("a",href=True):
            v=urljoin(u,a["href"])
            if urlparse(v).hostname not in ("portal.edirepository.org","pasta.lternet.edu","pasta.edirepository.org"):continue
            if ("knb-lter-pal.93.7" in v or "knb-lter-pal/93/7" in v) and any(k in v.lower() for k in ("eml","metadata")):
                candidates.append(dict(url=v,label=a.get_text(" ",strip=True)))
        out.update(sha256=old.sha(b),title=soup.title.get_text(" ",strip=True) if soup.title else None,explicit_metadata_links=candidates)
        # Fetch only an exact, provider-linked EML document, not an outcome table.
        for a in candidates[:2]:
            if "/eml/" not in a["url"]:continue
            q=requests.get(a["url"],timeout=(10,20))
            a["http"]=q.status_code
            if q.status_code==200:a["sha256"]=old.sha(q.content)
        return out
    except Exception as e:return dict(status="METADATA_HOLD",error_type=type(e).__name__)
def source_coordinates(s4,s8,source):
    r=json.loads(s4["receipt.json"])
    g=json.loads(s8["receipt.json"])["pointe"]
    roster=g["fixed_available_calendar_ids"]
    assert len(roster)==len(set(roster))==21
    assert g["fixed_available_calendar_single_component_series"]==21 and len(g["fixed_available_calendar_adjacent"])==9
    assert old.sha(source["coordinates.csv"])==GPSPIN
    assert old.sha(source["raw_109_demo.csv"])==g["raw_member_sha256"]
    c=pd.read_csv(io.BytesIO(source["coordinates.csv"]))
    assert c.colony_code.nunique()==len(c)==83
    q=c[c.colony_code.isin(roster)].copy();assert len(q)==21
    a=Transformer.from_crs(CRS.from_proj4("+proj=utm +zone=54 +south +ellps=GRS80 +units=m +no_defs"),4326,always_xy=True)
    b=Transformer.from_crs(32754,4326,always_xy=True)
    lon,lat=a.transform(q.x.to_numpy(),q.y.to_numpy())
    lon2,lat2=b.transform(q.x.to_numpy(),q.y.to_numpy())
    delta=old.GEOD.inv(lon,lat,lon2,lat2)[2]
    assert np.isfinite(delta).all() and np.max(delta)<=1.
    anchors={"PIS":r["geometry"]["anchors"]["PIS"]}
    anchors.update({k:(float(y),float(x)) for k,y,x in zip(q.colony_code,lat,lon)})
    assert len(anchors)==22 and len(set(zip(lat,lon)))==21
    a0,b0=anchors["PIS"];d=old.GEOD.inv(np.full(len(lat),b0),np.full(len(lat),a0),lon,lat)[2]
    assert (d<=10000).all()
    return anchors,sorted(roster),dict(crs="UTM54 south GRS80 as in source map code",max_crs_difference_m=float(np.max(delta)),max_distance_from_PIS_km=float(np.max(d))/1000,latitude_range=[float(min(lat)),float(max(lat))],longitude_range=[float(min(lon)),float(max(lon))],source_coordinate_count=len(q))
def physical(s4,s8,source):
    r=json.loads(s4["receipt.json"]);assert r["months"]==24 and r["pilot_replayed"]
    anchors,roster,coord=source_coordinates(s4,s8,source)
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
        print("POINTE_MONTH_SUPPORT",yr,int((V[i,ids]&mapped&sal[i]&sst[i]).sum()),flush=True)
    ice=V[:,ids];I=ice.all(0);S=sal.all(0);T=sst.all(0)
    common=mapped&I&S&T
    categories={"mapping_gt25":~mapped,"ice_invalid":mapped&~I,"salinity_only_invalid":mapped&I&~S&T,"temperature_only_invalid":mapped&I&S&~T,"both_ocean_invalid":mapped&I&~S&~T,"valid":common}
    assert np.all(np.stack(list(categories.values())).sum(0)==1)
    rows=[];months=[];masks={}
    ref=pd.read_csv(io.BytesIO(s4["calendar_support.csv"])).query('calendar=="full24" and anchor=="PIS"')
    rm=pd.read_csv(io.BytesIO(s4["monthly_support.csv"])).query('anchor=="PIS"')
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
            if site=="PIS":
                prior=ref[ref.radius_km==R].iloc[0]
                for k,v in rec.items():
                    if k=="fraction":assert abs(v-prior[k])<1e-12
                    else:assert v==prior[k],(k,v,prior[k])
    pd.testing.assert_frame_equal(pd.DataFrame(months).query('anchor=="PIS"').sort_values(["radius_km","year"]).reset_index(drop=True),rm.sort_values(["radius_km","year"]).reset_index(drop=True),check_dtype=False)
    assert len(rows)==44 and len(months)==1056
    overlap=[]
    for a,b in combinations(roster,2):
        aa,ab=anchors[a];ba,bb=anchors[b]
        km=old.GEOD.inv(ab,aa,bb,ba)[2]/1000
        for R in (100,1000):
            A=masks[(a,R)];B=masks[(b,R)];u=len(A|B)
            overlap.append(dict(a=a,b=b,radius_km=R,distance_km=km,intersection=len(A&B),union=u,jaccard=len(A&B)/u if u else None))
    return dict(status="EXACT_SOURCE_CENTROID_SUPPORT",anchors=anchors,coordinate_audit=coord,source_receipt=src,prior_pis_rows_replayed=2,prior_pis_months_replayed=48,rows=rows,monthly_support=months,pairwise_common_grid_overlap=overlap,limits="Source map centroids, not verified historical polygon boundaries or actual animal use. One geographic group, no biological eligibility.")
def main():
    s4,s8,source,out=map(Path,sys.argv[1:5]);out.mkdir(parents=True,exist_ok=True)
    a=unpack(s4,PIN4);b=unpack(s8,PIN8)
    assert old.sha(source.read_bytes())==PINSOURCE
    with zipfile.ZipFile(source) as z:
        assert z.testzip() is None
        raw={n:z.read(n) for n in ("coordinates.csv","raw_109_demo.csv")}
    pal=landing();print("PALMER_LANDING",json.dumps(pal),flush=True)
    v=physical(a,b,raw)
    pd.DataFrame(v["rows"]).to_csv(out/"pointe_calendar_support.csv",index=False)
    pd.DataFrame(v["monthly_support"]).to_csv(out/"pointe_monthly_support.csv",index=False)
    pd.DataFrame(v["pairwise_common_grid_overlap"]).to_csv(out/"pointe_grid_overlap.csv",index=False)
    local=[r for r in v["rows"] if r["anchor"]!="PIS" and r["radius_km"]==100]
    wide=[r for r in v["rows"] if r["anchor"]!="PIS" and r["radius_km"]==1000]
    both=sorted({r["anchor"] for r in local if r["passes"]}&{r["anchor"] for r in wide if r["passes"]})
    overlap=v["pairwise_common_grid_overlap"]
    summary=dict(coordinate_audit=v["coordinate_audit"],local=local,wide=wide,passing_both=both,
       distance_km_range=[min(x["distance_km"] for x in overlap),max(x["distance_km"] for x in overlap)],
       overlap_ranges={str(R):[min(x["jaccard"] for x in overlap if x["radius_km"]==R),max(x["jaccard"] for x in overlap if x["radius_km"]==R)] for R in (100,1000)},
       prior_pis_rows_replayed=2,prior_pis_months_replayed=48)
    rec=dict(status="STAGE8B_COMPLETE",pointe=v,palmer=pal,summary=summary,eligible_matched_regions_verified=0,models_fitted=False,outcome_magnitudes_exported=False)
    (out/"receipt.json").write_text(json.dumps(rec,indent=2,allow_nan=False)+"\n")
    print("POINTE_EXACT_SUPPORT",json.dumps(summary),flush=True)
if __name__=="__main__":main()
