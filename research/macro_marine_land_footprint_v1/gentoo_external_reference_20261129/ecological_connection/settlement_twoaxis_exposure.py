"""Fixed two-axis historical exposure extraction after physical support hold.
Three-axis observation-weighted gate failed at all 22 tiles. Use only
previously supported SIC and upper-ocean potential temperature masks, same
1991-2010 reference, July/August, 2011-2021 observed tile years, 100/300 km,
fixed cells and original 10pp/.25C matching scales. Equal months. No
settlement data read or association fitted. Output per tile-year physical
metrics only; this is a separately labelled secondary two-axis analysis,
not validation of warming/freshening nor a DJF forecast.
"""
import datetime as dt,ftplib,hashlib,io,json,sys,zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np,pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree
import gps_sic_truncation as ice
import gps_niche_transfer as en4
import petrel_osi_continuation as cont
from settlement_zenodo_source_audit import fetch
from settlement_geographic_support import URL,PIN,FRAME_PIN
REF=list(range(1991,2011))
TARGET=list(range(2011,2022))
MONTHS=(7,8)
def get_geometry(frame):
    raw,rec=fetch(URL);assert rec["sha256"]==PIN
    d=pd.read_csv(io.BytesIO(raw),usecols=["colname","cam","species","season","lat","long"],dtype={"season":str})
    assert len(d)==288
    d["year"]=d.season.str.extract(r"^s(\d{2})-\d{2}$")[0].astype(int)+2000
    d=d[d.lat<=-60].copy();assert len(d)==261
    fr=frame.read_bytes();assert hashlib.sha256(fr).hexdigest()==FRAME_PIN
    with zipfile.ZipFile(io.BytesIO(fr)) as z:f=pd.read_csv(z.open("opportunity_tiles.csv")).query("band_km==5")
    assert len(f)==1722
    tr=Transformer.from_crs(4326,3031,always_xy=True)
    x,y=tr.transform(d.long.to_numpy(),d.lat.to_numpy())
    col=np.floor((x+3500000)/10000).astype(int);row=np.floor((3500000-y)/10000).astype(int)
    d["tile"]=np.where((col>=0)&(col<700)&(row>=0)&(row<700),700*row+col,-1)
    d=d.merge(f[["tile","block","lat","lon"]].rename(columns={"lat":"anchor_lat","lon":"anchor_lon"}),on="tile",how="left",validate="many_to_one")
    assert len(d)==261 and d.block.notna().all()
    return d,rec
def ice_fields(keys,out):
    with ThreadPoolExecutor(max_workers=6) as ex:rows=list(ex.map(ice.acquire,[k for k in keys if k<=202012]))
    assert all(x[1] is not None for x in rows),[x[2] for x in rows if x[1] is None]
    # Validate both continuation months against the last published CDR schema.
    u=ice.BASE.format(year=2020,k=202012)
    _,cdr=cont.parse(cont.get(u),202012,"OSI-450-a1",u)
    assert cdr["sha256"]=="7844570ad9b516c193e978bc6bfa6a20095f94ca7f30dd31113433f60871138e"
    with ftplib.FTP("osisaf.met.no",timeout=45) as ftp:
        ftp.login()
        for k in [k for k in keys if k>202012]:
            folder="/reprocessed/ice/conc-cont-reproc/v3p0/monthly/"+str(k//100)
            name="ice_conc_sh_ease2-250_icdr-v3p0_"+str(k)+".nc"
            ftp.cwd(folder)
            assert name in [x.rsplit("/",1)[-1] for x in ftp.nlst()]
            b=io.BytesIO()
            def write(chunk):
                b.write(chunk);assert b.tell()<=4_000_000
            ftp.retrbinary("RETR "+name,write)
            data,rec=cont.parse(b.getvalue(),k,"OSI-430-a","ftp://osisaf.met.no"+folder+"/"+name)
            cont.compatible(cdr,rec);rec["compatible_schema"]=True
            rows.append((k,data,rec))
    assert {x[0] for x in rows}==set(keys)
    assert len({x[1][-1] for x in rows})==1
    (out/"ice_receipts.json").write_text(json.dumps([x[2] for x in rows],indent=2))
    return {k:d for k,d,_ in rows}
def audit(g,near,native,targetyears):
    # g is year x month x center with separate reference/target calendar years
    ref=g[:20].sum(axis=0)>=16
    target=g[20:]
    fixed=ref.all(0)&target.all(axis=(0,1))
    masks=list(ref)+[x for a in target for x in a]
    cov=[]
    for mask in masks:
        for z in (near,np.ones(len(near),bool)):
            n=(mask&z).sum();cov.append(float((fixed&z).sum()/n) if n else 0.)
    nlocal=int((fixed&near).sum());nwide=int(fixed.sum())
    return dict(n_near=nlocal,n_wide=nwide,n_native_en4_near=int(len(set(native[fixed&near]))),
                n_native_en4_wide=int(len(set(native[fixed]))),min_coverage=min(cov),
                gate=bool(nlocal>=5 and nwide>=20 and min(cov)>=.8),targetyears=targetyears)
def main(frame,out):
    out.mkdir(exist_ok=True,parents=True)
    d,receipt=get_geometry(frame)
    keys=[y*100+m for y in REF+TARGET for m in MONTHS]
    ff=ice_fields(keys,out)
    la,lo,_,_,fp=ff[keys[0]]
    ela,elo,en,er=en4.load_en4(keys)
    (out/"en4_receipt.json").write_text(json.dumps(er,indent=2))
    ids=np.flatnonzero(np.isfinite(la)&np.isfinite(lo)&(la<-50)&(lo>=-180)&(lo<=360))
    aa,bb=np.meshgrid(ela,elo,indexing="ij");aa=aa.ravel();bb=bb.ravel()
    _,j=cKDTree(ice.xyz(aa,bb)).query(ice.xyz(la[ids],lo[ids]))
    sep=ice.GD.inv(lo[ids],la[ids],bb[j],aa[j])[2]/1000
    modes=("ice_only","temperature_observed","salinity_observed","both_observed","all_valid_three_axis")
    mask={k:[] for k in modes};values=[]
    for k in keys:
        _,_,sic,good,_=ff[k];v=en[k]
        tt=v["thetao"].ravel()[j];ss=v["so"].ravel()[j];wt=v["thetao_obs_weights"].ravel()[j];ws=v["so_obs_weights"].ravel()[j]
        gi=good[ids]&np.isfinite(sic[ids])&(sic[ids]>=0)&(sic[ids]<=100)
        gt=gi&(sep<=80)&np.isfinite(tt)&(tt>=-5)&(tt<=30)
        gs=gi&(sep<=80)&np.isfinite(ss)&(ss>0)&(ss<=45)
        to=gt&np.isfinite(wt)&(wt>=.1);so=gs&np.isfinite(ws)&(ws>=.1)
        for mode,val in zip(modes,(gi,to,so,to&so,gt&gs)):mask[mode].append(val)
        values.append(np.column_stack([sic[ids],tt]))
    mask={k:np.stack(v).reshape(31,2,len(ids)) for k,v in mask.items()}
    vals=np.stack(values).reshape(31,2,len(ids),2)
    rows=[];features=[]
    scale=np.array([10.,.25])
    for tile,z in d.groupby("tile"):
        assert z.block.nunique()==1
        years=sorted(map(int,z.year.unique()))
        lat,lon=float(z.anchor_lat.iloc[0]),float(z.anchor_lon.iloc[0])
        rad=ice.distance(lat,lon,la[ids],lo[ids]);c=np.flatnonzero((rad>2)&(rad<=300));near=rad[c]<=100
        if not len(c):continue
        take=np.r_[np.arange(20),[20+TARGET.index(y) for y in years]]
        ans={k:audit(g[take][:,:,c],near,j[c],years) for k,g in mask.items()}
        assert ans["temperature_observed"]["gate"] and not ans["both_observed"]["gate"]
        g=mask["temperature_observed"][take][:,:,c]
        fixed=(g[:20].sum(axis=0)>=16).all(0)&g[20:].all(axis=(0,1))
        assert int((fixed&near).sum())==ans["temperature_observed"]["n_near"]
        assert int(fixed.sum())==ans["temperature_observed"]["n_wide"]
        v=vals[take][:,:,c,:][:,:,fixed,:];gf=g[:,:,fixed]
        x=np.nanmean(np.where(gf[:20,:,:,None],v[:20],np.nan),axis=0)
        local=near[fixed]
        assert np.isfinite(x).all()
        for iy,year in enumerate(years):
            per=[]
            for month in range(2):
                q=x[month,local,:];y=v[20+iy,month]
                assert np.isfinite(y).all()
                delta=y[local]-q
                d=(y[None,:,:]-q[:,None,:])/scale
                dlocal=d[:,local,:]
                mag=np.abs(d)
                outrow=dict(signed_sic=float(delta[:,0].mean()),signed_thetao=float(delta[:,1].mean()),
                    local_mismatch=float(np.abs(dlocal).max(axis=2).min(axis=1).mean()),
                    wide_mismatch=float(mag.max(axis=2).min(axis=1).mean()))
                for f in (.5,1.,2.):
                    k=(np.abs(dlocal)>f+1e-10).sum(axis=2).min(axis=1)
                    wide=(mag.max(axis=2).min(axis=1)<=f+1e-10)
                    assert np.all(wide[k==0])
                    pref="scale_"+str(f)+"_"
                    outrow.update({pref+"compound_local":float((k==2).mean()),pref+"compound_unmatched300":float(((k==2)&~wide).mean()),
                        pref+"local_unmatched":float((k>=1).mean()),pref+"wide_unmatched":float((~wide).mean()),
                        pref+"unique_warming_ice_loss":float(((k==2)&np.all((dlocal[:,:,0]<-f-1e-10)&(dlocal[:,:,1]>f+1e-10),axis=1)).mean())})
                per.append(outrow)
            features.append(dict(tile=int(tile),block=str(z.block.iloc[0]),year=year,**{k:float(np.mean([v[k] for v in per])) for k in per[0]}))
        rows.append(dict(tile=int(tile),block=str(z.block.iloc[0]),n_source_rows=len(z),n_distinct_years=len(years),n_candidate_camera_labels=int(z.colname.nunique()),n_candidate_sites=int(z.cam.nunique()),n_geometry_near=int(near.sum()),n_geometry_wide=len(c),masks=ans))
    summary={}
    for k in modes:
        passed=[r for r in rows if r["masks"][k]["gate"]]
        repeated=[r for r in passed if r["n_distinct_years"]>=3]
        summary[k]=dict(tiles=len(passed),source_rows=sum(r["n_source_rows"] for r in passed),
          repeated_tiles=len(repeated),repeated_blocks=sorted({r["block"] for r in repeated}),
          n_repeated_blocks=len({r["block"] for r in repeated}),n_native_near_range=[min([r["masks"][k]["n_native_en4_near"] for r in repeated],default=0),max([r["masks"][k]["n_native_en4_near"] for r in repeated],default=0)])
    assert summary["temperature_observed"]["tiles"]==22 and summary["temperature_observed"]["source_rows"]==261 and summary["temperature_observed"]["n_repeated_blocks"]==6
    assert summary["both_observed"]["tiles"]==0
    pd.DataFrame(features).to_csv(out/"two_axis_tile_year.csv",index=False)
    result=dict(status="TWO_AXIS_EXPOSURE_READY",n_tile_year=len(features),source=receipt,n_target_tiles=len(rows),n_months=len(keys),reference=REF,calendar_months=list(MONTHS),masks=summary,tiles=rows,limits="Upper bound at tile level, not verified colony-species repeated panels. Both axes measured-support primary; all-valid EN4 model-assisted. No settlement outcome read. 2021 ICDR schema comparison does not establish calibration equivalence.")
    (out/"support.json").write_text(json.dumps(result,indent=2))
    print("SETTLEMENT_TWOAXIS_EXPOSURE",json.dumps({k:v for k,v in result.items() if k!="tiles"}),flush=True)
    print("SETTLEMENT_TWOAXIS_FEATURE_SUMMARY",json.dumps({k:{"min":float(pd.DataFrame(features)[k].min()),"max":float(pd.DataFrame(features)[k].max())} for k in features[0] if k not in ("tile","block","year")}),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:3]))
