"""Pre-frozen source substitution comparison. Aggregate output only.
Never overwrite the original optical panel or upload its row-level values."""
import datetime, hashlib, io, json, sys, time, urllib.request, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import h5py
from pyproj import Geod
from scipy.stats import t
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"manuscript_v01/recovery_v38"))
import recover_v38 as old

YEARS=list(range(2004,2011))
MONTHS=[100*y+m for y in YEARS for m in (11,12)]+[100*(y+1)+m for y in YEARS for m in (1,2)]
MONTHS=sorted(MONTHS)
URL="https://thredds.met.no/thredds/fileServer/osisaf/met.no/reprocessed/ice/conc_450a1_files/monthly/{year}/ice_conc_sh_ease2-250_cdr-v3p1_{k}.nc"
SIC="author_SIC_150km_NovFeb_center_approx_fraction"
NEW="osi450a1_SIC_150km_NovFeb_fraction"
def sha(b):return hashlib.sha256(b).hexdigest()
def acquire(k):
    u=URL.format(year=k//100,k=k)
    for i in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"research-reproducibility-source-repair/1.0"}),timeout=40) as f:b=f.read(4000001)
            assert 100000<len(b)<=4000000
            return b,u
        except Exception:
            if i==1:raise
            time.sleep(1)
def run(root,out):
    out.mkdir(parents=True,exist_ok=True)
    z=old.open_sources(root);d,_,_=old.reconstruct(z)
    original=old.verify(d);assert original.match.all()
    geo=pd.read_csv(z[14539723210].open("source_original_88_site_polynya_25km_100km_native_grid_geography.csv"),dtype={"site_id":str}).query("radius_km==100")
    geo=geo[geo.site_id.isin(d.site_id)].sort_values("site_id")
    assert len(geo)==85 and len(d)==439
    zz=z[15315721311];r={100*x["year"]+x["month"]:x for x in json.loads(zz.read("receipts.json"))}
    V=[];G=[];rec=[];fp=None
    for k in MONTHS:
        if k in r:
            a=r[k];b=zz.read("raw/"+a["file"]);assert sha(b)==a["sha256"];u=a["url"];mode="original_DJF_archive"
        else:
            assert k%100==11;b,u=acquire(k);mode="new_November_source"
        with h5py.File(io.BytesIO(b),"r") as f:
            ver=f.attrs["product_version"]
            if isinstance(ver,bytes):ver=ver.decode()
            assert ver=="3.1"
            dt=datetime.datetime(1978,1,1)+datetime.timedelta(seconds=float(f["time"][0]))
            assert 100*dt.year+dt.month==k
            lat=f["lat"][:].ravel();lon=f["lon"][:].ravel()
            h=sha(np.ascontiguousarray(np.column_stack([lat,lon])).tobytes())
            if fp is None:fp=h;la,lo=lat,lon
            assert h==fp
            raw=f["ice_conc"][0].ravel();flag=f["status_flag"][0].ravel()
            sic=raw*float(f["ice_conc"].attrs["scale_factor"][0])
            good=(raw!=int(f["ice_conc"].attrs["_FillValue"][0]))&(flag!=int(f["status_flag"].attrs["_FillValue"][0]))&((flag&3)==0)&(sic>=0)&(sic<=100)
            V.append(sic);G.append(good)
        rec.append(dict(yyyymm=k,source=u,sha256=sha(b),bytes=len(b),mode=mode))
        print("MONTH_VERIFIED",k,mode,flush=True)
    assert fp==json.loads(zz.read("qa.json"))["native_grid_sha256"]
    V=np.array(V);G=np.array(G);assert len(V)==28
    gd=Geod(ellps="WGS84");ids=np.flatnonzero(np.isfinite(la)&np.isfinite(lo)&(la<-58)&G.any(0))
    rows=[]
    for p in geo.itertuples():
        _,_,dist=gd.inv(np.full(len(ids),p.colony_lon),np.full(len(ids),p.colony_lat),lo[ids],la[ids])
        j=ids[np.isfinite(dist)&(dist<=150000)]
        for y in YEARS:
            ks=[MONTHS.index(x) for x in [100*y+11,100*y+12,100*(y+1)+1,100*(y+1)+2]]
            g=G[np.ix_(ks,j)]
            good=len(j)>=3 and (g.sum(1)>=3).all() and (g.mean(1)>=.8).all()
            v=float(np.mean([V[k,j[G[k,j]]].mean() for k in ks])/100) if good else np.nan
            rows.append(dict(site_id=p.site_id,season=y,**{NEW:v}))
    a=d.merge(pd.DataFrame(rows),on=["site_id","season"],validate="one_to_one")
    assert len(a)==439
    full=a.dropna(subset=[NEW]);comp=a.dropna(subset=["ow10","log_gap_all"]);matched=comp.dropna(subset=[NEW])
    assert len(comp)==399
    # Same archived estimands, with original and replacement always on identical rows.
    shared=matched.dropna(subset=["log_original","log_gap_shared"]);strict=matched[matched.npp_n>=5]
    base=old.BASE
    cases=[
      ("all439","M_P",full,[x for x in base if x!="GLORYS_NovFeb_salinity"],old.Y),
      ("all439","M_SP",full,base,old.Y),
      ("all439","M_SP+OW",full,base+["ow10"],old.Y),
      ("NPP3","M_SP",matched,base,old.Y),
      ("NPP3","M_SP+OW",matched,base+["ow10"],old.Y),
      ("NPP3","M_SP+NPP",matched,base+["log_gap_all"],old.Y),
      ("NPP3","M_SP+OW+NPP",matched,base+["ow10","log_gap_all"],old.Y),
      ("NPP3","M_SP+OW+NPP_R1000",matched,base+["ow10","log_gap_all"],old.YA),
      ("NPP_shared","M_SP",shared,base,old.Y),
      ("NPP_shared","M_SP+OW+NPP",shared,base+["ow10","log_gap_all"],old.Y),
      ("NPP_shared","M_SP+OW+original_NPP",shared,base+["ow10","log_original"],old.Y),
      ("NPP5","M_SP",strict,base,old.Y),
      ("NPP5","M_SP+OW+NPP",strict,base+["ow10","log_gap_all"],old.Y)]
    def informative(dat,pred):
        j=pred.index("p10");z=old.residual(dat,pred);x=np.delete(z,j,axis=1);p=z[:,j]-x@np.linalg.lstsq(x,z[:,j],rcond=None)[0]
        return {str(r) for r in dat[old.R].unique() if (p[dat[old.R]==r]**2).sum()>1e-12}
    fits=[]
    for cohort,model,dat,pred,y in cases:
        pn=[NEW if x==SIC else x for x in pred]
        if len(dat)<10:
            fits.append(dict(cohort=cohort,model=model,status="INSUFFICIENT_ROWS",n=len(dat)));continue
        x=old.evaluate(dat,pred,y);n=old.evaluate(dat,pn,y)
        regs=sorted(informative(dat,pred)&informative(dat,pn));pair={}
        if len(regs)>=3:
            j=pred.index("p10");delta=n["beta_per_10pp"]-x["beta_per_10pp"]
            dd=np.array([old.solve(dat[dat[old.R]!=g],pn,y)[j]-old.solve(dat[dat[old.R]!=g],pred,y)[j] for g in regs])
            se=np.sqrt((len(regs)-1)/len(regs)*np.sum((dd-delta)**2))
            pair=dict(beta_difference=float(delta),lo=float(delta-t.ppf(.975,len(regs)-1)*se),hi=float(delta+t.ppf(.975,len(regs)-1)*se),shared_regions=len(regs))
        fits.append(dict(cohort=cohort,model=model,status="COMPARED",old_matched=x,new_matched=n,paired_difference=pair))
    primary=next(f for f in fits if f["cohort"]=="NPP3" and f["model"]=="M_SP+OW+NPP")
    receipt=dict(status="COMPARISON_COMPLETE" if len(matched)==399 and len(full)==439 and len(fits)==13 and all(f["status"]=="COMPARED" for f in fits) else "SUPPORT_REVIEW_REQUIRED",old_all=len(a),new_all=len(full),old_complete=len(comp),new_complete=len(matched),new_shared=len(shared),new_strict=len(strict),sic_correlation=float(matched[[SIC,NEW]].corr().iloc[0,1]),sic_mean_difference_pp=float(100*(matched[NEW]-matched[SIC]).mean()),grid_sha256=fp,source_months=rec,primary=primary,comparisons=fits,limits="Cross-product replacement, no old or new row-level values released. No manuscript replacement, rights clearance or independent ecological validation.")
    (out/"comparison_receipt.json").write_text(json.dumps(receipt,indent=2,allow_nan=False)+"\n")
    print("ROUTE_A_RESULT",json.dumps({k:v for k,v in receipt.items() if k not in ["source_months","comparisons"]}),flush=True)
if __name__=="__main__":run(*map(Path,sys.argv[1:3]))
