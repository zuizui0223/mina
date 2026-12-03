"""GPS-conditioned model-relative marine climate accessibility.
Frozen after continent-wide physical diagnostics, before tracked-location outcomes.
Reuse exact stage-known BAS and RAATD adult GPS/SSM inclusion; no stage inference,
no pooled species or sites, no additional unknown-stage BAS records. Actual
hourly DJF positions and actual deployment/nest/first-fix proxy anchors, NOT
coastal tile centers. Nearest original fixed marine sample <=25km, no nearest
valid rescue. Original common 8148-cell model support; primary require >=5
matched positions and >=80% of ALL monthly fixes, actual and mapped radius
>2--300km. Keep every failed group in support ledger. Report raw/mapped
distance discrepancy, q90 observed radius from ALL monthly hourly fixes,
native mapping displacement and number of distinct native cells.
Primary reference: CMIP6 model's OWN 1995--2014 calendar month climatology at
tracked positions, weighted by hourly fix counts. Not observed EN4/OSI values,
fitted niche, tolerance or feeding behavior. Same ring-matched availability
(50km bins, >=3 common centers) as an exploratory reference control.
Target: same month 2041--2060 and 2081--2100, SSP245/585, all 8148 common
nearshore sample centers; baseline self-search; historical 10-year split
diagnostic; thresholds .5/1/2, fixed previous model Q95 (not GPS calibrated).
Evaluate baseline and later match within empirical q90, q90+25/+50km, observed
maximum, fixed 100/300km, and sampled union; not hard physiological ceilings.
Only aggregate deployment-month then deployment then year means by
source/site/species/stage. No individual-level output. Cohort >=5 distinct
deployments in >=2 seasons is a descriptive support screen, not significance.
All previous negative use-transfer results and manuscript hold preserved.
"""
import sys,json
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT,old

RADIUS_KEYS=("q90","q90_plus25","q90_plus50","max","100","300","union")
def load_models(models,roster):
    wanted=set(json.loads((roster/"roster.json").read_text())["sets"]["expanded"])
    data={};inst={};base=None;valid=[]
    for p in sorted(models.iterdir()):
        rec=json.loads((p/"receipt.json").read_text());m=rec["model"]
        assert m in wanted and rec["status"]=="EXECUTED" and m not in data
        with np.load(p/"offshore_fields.npz",allow_pickle=False) as x:a={k:x[k] for k in x.files}
        if base is None:base={k:a[k] for k in ("sample_id","lat","lon")}
        else:assert all(np.array_equal(base[k],a[k]) for k in base)
        valid.append(a["valid"]&np.isfinite(a["mapping_km"])&(a["mapping_km"]<=100))
        data[m]=a;inst[m]=rec["institution"]
    assert set(data)==wanted and len(data)==27
    common=np.logical_and.reduce(valid);assert int(common.sum())==8148
    return data,inst,base,common
def make_profiles(raw,base,common):
    a,aa=old.read_bas(raw/"bas");b,bb=old.read_raatd(raw/"raatd");records=a+b
    lat,lon=base["lat"],base["lon"];tree=cKDTree(native.xyz(lat,lon))
    mapper=np.full(len(common),-1,dtype=int);mapper[common]=np.arange(common.sum())
    la,lo=lat[common],lon[common]
    groups=defaultdict(list);support=defaultdict(lambda:dict(total_deps=set(),matched_deps=set(),total_months=0,matched_months=0,total_fixes=0,matched_fixes=0,failed=Counter(),years=set(),matched_years=set()))
    for src,sp,site,stage,yr,dep,anchor,kind,d in records:
        key=(src,sp,site,stage);s=support[key]
        s["total_deps"].add(dep);s["years"].add(int(yr))
        rad=geo_radius(anchor[0],anchor[1],la,lo);rad[rad<=2]=np.inf
        for month,z in d.groupby("month"):
            r=z.r.to_numpy(float);n=len(z);s["total_months"]+=1;s["total_fixes"]+=n
            _,ix=tree.query(native.xyz(z.lat,z.lon))
            sep=native.GEOD.inv(z.lon.to_numpy(float),z.lat.to_numpy(float),lon[ix],lat[ix])[2]/1000
            u=mapper[ix];good=(u>=0)&np.isfinite(sep)&(sep<=25)&(r<=300)
            # Strict anchor-matched common-cell domain. Never rescue invalid nearest.
            gi=np.flatnonzero(good);good[gi]&=rad[u[gi]]<=300
            if good.sum()<5 or good.mean()<.8:
                s["failed"]["joint_position_support"]+=1;continue
            u=u[good];assert (u>=0).all() and np.isfinite(rad[u]).all()
            q,ct=np.unique(u,return_counts=True);w=ct/ct.sum()
            radii=np.array([np.quantile(r,.9),np.quantile(r,.9)+25,np.quantile(r,.9)+50,r.max(),100,300,np.inf])
            # Control is matched to exactly the same used-cell radial ring and
            # same month, with no climate selection. Not an independent control.
            ring=np.minimum((rad[q]//50).astype(int),5)
            cq=[];cw=[]
            for k in np.unique(ring):
                c=np.flatnonzero(np.isfinite(rad)&(rad<=300)&(np.minimum(rad,300)//50==k))
                if k==5:c=np.flatnonzero(np.isfinite(rad)&(rad<=300)&(rad>=250))
                if len(c)<3:break
                cq.extend(c.tolist());cw.extend([float(w[ring==k].sum())/len(c)]*len(c))
            av_ok=bool(cw) and abs(sum(cw)-1)<1e-10
            profile=dict(group=key,season=int(yr),dep=dep,month=int(month),month_index={1:0,2:1,12:2}[int(month)%100],anchor_kind=kind,
                q=q,w=w,rad=rad,radii=radii,n=n,matched=int(good.sum()),
                match_fraction=float(good.mean()),outside300=float((r>300).mean()),
                median_map_km=float(np.median(sep[good])),mapped_minus_raw_median=float(np.median(rad[u]-r[good])),
                q90=float(radii[0]),qmax=float(radii[3]),av_q=np.array(cq,dtype=int) if av_ok else None,av_w=np.array(cw) if av_ok else None)
            groups[key].append(profile)
            s["matched_deps"].add(dep);s["matched_years"].add(int(yr));s["matched_months"]+=1;s["matched_fixes"]+=int(good.sum())
    serial=[]
    for k,s in sorted(support.items()):
        p=groups[k]
        rec=dict(zip(("source","species","site","stage"),k))
        rec.update({x:len(v) if isinstance(v,set) else dict(v) if isinstance(v,Counter) else v for x,v in s.items()})
        rec["ring_control_months"]=sum(x["av_q"] is not None for x in p)
        rec["support_screen"]=len(s["matched_deps"])>=5 and len(s["matched_years"])>=2
        for v in ("match_fraction","outside300","median_map_km","mapped_minus_raw_median","q90","qmax"):
            rec[v+"_median"]=float(np.median([x[v] for x in p])) if p else None
        serial.append(rec)
    return groups,serial,dict(BAS=aa,RAATD=bb)
def nearest_radii(a,z,month,q,rad,thresholds,tree):
    # Direct nearest analogue existence and radius; no route or water-mass motion.
    x=a[month,q]/SCALE
    y=z[month]/SCALE
    hits=tree.query_ball_point(x,r=max(thresholds)+1e-10,p=np.inf)
    out=np.full((len(thresholds),len(q)),np.inf)
    for j,h in enumerate(hits):
        h=np.asarray(h,int)
        if not len(h):continue
        dist=np.max(np.abs(y[h]-x[j]),axis=1)
        for i,f in enumerate(thresholds):
            k=dist<=f+1e-10
            if k.any():out[i,j]=float(rad[h[k]].min())
    return out
def availability(d,radii,w):
    return np.array([float(w@((d<=r)&np.isfinite(d))) for r in radii])
def main(raw,roster,models,paired,out,shard):
    out.mkdir(exist_ok=True,parents=True)
    data,inst,base,common=load_models(models,roster)
    groups,support,audit=make_profiles(raw,base,common)
    (out/"support.json").write_text(json.dumps(dict(groups=support,source_audit=audit),indent=2,allow_nan=False))
    print("GPS_CLIMATE_SUPPORT",json.dumps(support,allow_nan=False),flush=True)
    assert sum(len(p) for p in groups.values())>0
    cal=pd.read_csv(paired/"historical_calibration.csv").set_index("model")
    assert set(cal.index)==set(data) and np.isfinite(cal.q95).all()
    wanted=sorted(data)[shard::3];assert len(wanted)==9
    rows=[]
    for m in wanted:
        a={k:v[:,common,:] for k,v in data[m].items() if k in ("past","early","late","ssp245_2041-2060","ssp245_2081-2100","ssp585_2041-2060","ssp585_2081-2100")}
        assert len(a)==7 and all(v.shape==(3,8148,3) and np.isfinite(v).all() for v in a.values())
        native_idx=data[m]["native_index"][common]
        map_km=data[m]["mapping_km"][common]
        scenarios=[("historical_split","2005-2014","early","late")]
        for e in ("ssp245","ssp585"):
            for p in ("2041-2060","2081-2100"):scenarios.append((e,p,"past",e+"_"+p))
        th=[(str(x),float(x)) for x in MULT]+[("historical_Q95",float(cal.loc[m,"q95"]))]
        labels,scales=zip(*th)
        trees={k:[cKDTree(v[i]/SCALE) for i in range(3)] for k,v in a.items()}
        internal=[]
        for group,profiles in groups.items():
            for p in profiles:
                mi=p["month_index"];rad=p["rad"];r=p["radii"]
                for ref,q,w in [("tracked",p["q"],p["w"]),("ring_available",p["av_q"],p["av_w"])]:
                    if q is None:continue
                    for exp,period,oldkey,newkey in scenarios:
                        x=a[oldkey];y=a[newkey]
                        db=nearest_radii(x,x,mi,q,rad,scales,trees[oldkey][mi])
                        df=nearest_radii(x,y,mi,q,rad,scales,trees[newkey][mi])
                        assert np.isfinite(db).all() and np.all(db<=rad[q][None,:]+1e-8)
                        for i,threshold in enumerate(labels):
                            b0=availability(db[i],r,w);f0=availability(df[i],r,w)
                            assert b0[-1]>1-1e-10
                            row=dict(zip(("source","species","site","stage"),group))
                            row.update(season=p["season"],dep=p["dep"],month=p["month"],reference=ref,scenario=exp,period=period,threshold=threshold,
                                n_unique_native=len(np.unique(native_idx[q])),native_mapping_km=float(w@map_km[q]),q90=p["q90"])
                            for k,z0,z1 in zip(RADIUS_KEYS,b0,f0):
                                row["baseline_"+k]=float(z0);row["later_"+k]=float(z1);row["loss_"+k]=float(z0-z1)
                            internal.append(row)
        d=pd.DataFrame(internal)
        metrics=[v for v in d if v.startswith(("baseline_","later_","loss_"))]+["n_unique_native","native_mapping_km","q90"]
        k=["source","species","site","stage","reference","scenario","period","threshold"]
        # equal months within deployment; equal deployments within season;
        # equal seasons. Do not output individual identifiers or locations.
        dep=d.groupby(k+["season","dep"])[metrics].mean().reset_index()
        seas=dep.groupby(k+["season"])[metrics].mean().reset_index()
        for kk,g in seas.groupby(k):
            row=dict(zip(k,kk));row.update(model=m,institution=inst[m],seasons=len(g),**{v:float(g[v].mean()) for v in metrics})
            rows.append(row)
        print("GPS_CLIMATE_MODEL",m,"group_rows",len(rows),flush=True)
    pd.DataFrame(rows).to_csv(out/"model_gps_accessibility.csv",index=False)
    rec=dict(status="EXECUTED",shard=shard,models=wanted,groups=support,n_group_rows=len(rows),limits="Empirical radius scenario geometry at tracked locations; model climatology at tracked positions, no observed climate transfer, behavioral or biological tolerance claim. Stage-known BAS and stage-unknown RAATD SSM separate.")
    (out/"receipt.json").write_text(json.dumps(rec,indent=2,allow_nan=False))
    print("GPS_CLIMATE_SHARD",json.dumps(dict(status=rec["status"],shard=shard,models=wanted,n_group_rows=len(rows))),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:6]),int(sys.argv[6]))
