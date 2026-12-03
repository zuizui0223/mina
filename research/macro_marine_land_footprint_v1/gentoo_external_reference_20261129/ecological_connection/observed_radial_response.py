"""Exploratory observed radial-use response to independently defined climate displacement.
Frozen 2026-12-03 before new response outcomes. Not a trip or prey detection model.
Reuse pinned BAS (known stage) and RAATD SSM (unknown stage, separate) readers,
native OSI and EN4 snapshot and joint observation-weight mask from existing code.
Fixed public geographic anchors, <=10 km source-anchor agreement; no track-based
reference or search radius. Use all valid offshore hourly positions (including
>300 km) for response, before environmental matching. Exclude overlapping mixed
BAS panel. Primary group: site/source/species/stage/calendar month; >=5 distinct
deployments with >=12 hourly offshore positions per season. Consecutive eligible
observed seasons only; report actual gap. Unknown stage never pooled with known.
Exposure: earlier month's area-weighted (equal EASE2 centres) local climate
vectors 2-100 km from fixed anchor, common valid support >=80% in each date/domain,
>=5 local and >=20 within 300 km. Same month in later year. Fixed componentwise
scales (10 SIC pp, 0.25 C potential T, 0.1 practical salinity); half/double sensitivity.
Primary exposure = fraction of prior local climate vectors not matched within 100 km.
Response = change in median across deployments of log(1+monthly offshore radial Q90).
Secondary: conditional same-query minimum-radius displacement; joint support;
restricted radial mean (integral of nonavailability through 300 km, NOT an imputed
animal distance), raw km, median radial distance, local climate means and effort.
No significance test with repeated pair years and only two geographic settings.
No stage differences, causation, fitness, or validation of 2100 from this pilot.
Aggregate only; no raw tracks or individual summaries exported.
"""
import json,sys,unicodedata
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
import gps_climate_accessibility as ac

ANCHORS={"Signy":(-60.725,-45.58833),"Pointe Geologie":(-66.66,140.01)}
def sitekey(s):
    a=unicodedata.normalize("NFKD",str(s)).encode("ascii","ignore").decode().lower()
    if a=="signy":return "Signy"
    if "pointe" in a and "geolog" in a:return "Pointe Geologie"
    return None

def exposure(v0,v1,r,scale):
    local=r<=100
    q=v0[local]
    d0=ac.minradius(q,v0,r,scale)
    d1=ac.minradius(q,v1,r,scale)
    assert np.isfinite(d0).all() and (d0<=100+1e-8).all()
    match=np.isfinite(d1)
    return dict(local_lost=float(np.mean(d1>100)),
                absent_300=float(np.mean(~match)),
                conditional_shift_km=float(np.mean(d1[match]-d0[match])) if match.any() else None,
                matched_300=float(np.mean(match)),
                restricted_mean_shift_km=float(np.mean(np.minimum(d1,300)-d0)),
                n_reference=int(len(q)))

def selftest():
    r=np.array([10.,60.,160.,250.])
    v=np.array([[0.,0.,0.],[30.,0.,0.],[60.,0.,0.],[90.,0.,0.]])
    a=exposure(v,v,r,1.)
    assert a["local_lost"]==0 and a["restricted_mean_shift_km"]==0
    b=exposure(v,v[[2,3,0,1]],r,1.)
    assert b["local_lost"]==1 and b["conditional_shift_km"]==170
    c=exposure(v,v+np.array([0.,10.,0.]),r,1.)
    assert c["absent_300"]==1 and c["conditional_shift_km"] is None
    assert c["restricted_mean_shift_km"]==265

def summarize(d):
    a=np.asarray([x[0] for x in d.values()])
    return dict(n=len(a),q90_km=float(np.median(a[:,0])),
                log_q90=float(np.median(np.log1p(a[:,0]))),
                q50_km=float(np.median(a[:,1])),
                hourly_count=float(np.median(a[:,2])),
                fixed12_q90_km=float(np.median(a[:,3])))

def main(root,out):
    selftest()
    out.mkdir(parents=True,exist_ok=True)
    records,la,lo,tree,grid,audit=ac.prepare(root,out)
    old=ac.old
    panels=defaultdict(dict); rejected=Counter()
    for src,sp,site,stage,yr,dep,anchor,kind,d in records:
        if src not in {"BAS","RAATD_SSM"}:
            rejected["nonprimary_source_or_mixed"]+=1;continue
        if src=="BAS" and stage not in {"incubation","guard","creche"}:
            rejected["stage_not_known"]+=1;continue
        if src=="RAATD_SSM" and stage!="unknown":
            rejected["unexpected_raatd_stage"]+=1;continue
        s=sitekey(site)
        if s is None:rejected["site_not_frozen"]+=1;continue
        lat,lon=ANCHORS[s]
        if old.distance(lat,lon,[anchor[0]],[anchor[1]])[0]>10:
            rejected["anchor_disagreement"]+=1;continue
        for m,z in d.groupby("month"):
            if len(z)<12:rejected["hour_support"]+=1;continue
            dist=old.distance(lat,lon,z.lat.to_numpy(),z.lon.to_numpy())
            # Same count sensitivity: 12 time-spaced observed positions, not
            # a simulated or environment-matched subset. Includes >300 km.
            ids=np.linspace(0,len(dist)-1,12).round().astype(int)
            key=(src,sp,s,stage,int(m)%100,int(yr))
            if dep in panels[key]:raise ValueError("duplicate deployment-month")
            panels[key][dep]=(np.array([np.quantile(dist,.9),np.median(dist),len(dist),np.quantile(dist[ids],.9)]),kind)
    groups=defaultdict(list); support=[]
    for k,x in sorted(panels.items()):
        support.append(dict(panel=list(k[:-1]),season=k[-1],n=len(x)))
        if len(x)>=5:groups[k[:-1]].append(k[-1])
    rows=[]
    for k,years in sorted(groups.items()):
        src,sp,s,stage,month=k
        lat,lon=ANCHORS[s]
        cand=np.asarray(tree.query_ball_point(old.xyz([lat],[lon])[0],2*np.sin(320/6371.0088/2)),int)
        rad=old.distance(lat,lon,la[cand],lo[cand])
        keep=(rad>2)&(rad<=300)
        cand,rad=cand[keep],rad[keep]
        for y0,y1 in zip(sorted(years)[:-1],sorted(years)[1:]):
            b0,b1=summarize(panels[(*k,y0)]),summarize(panels[(*k,y1)])
            rec=dict(panel=list(k),earlier=y0,later=y1,gap=y1-y0,
                     n_earlier=b0["n"],n_later=b1["n"])
            v0,g0=grid[ac.ymonth(y0,month)];v1,g1=grid[ac.ymonth(y1,month)]
            common=g0[cand]&g1[cand];local=rad<=100
            fractions=[]
            for g in [g0,g1]:
                for d in [local,np.ones(len(rad),bool)]:
                    den=int(np.sum(g[cand]&d))
                    fractions.append(float(np.sum(common&d)/den) if den else 0.)
            if np.sum(common&local)<5 or common.sum()<20 or min(fractions)<.8:
                rec["status"]="ENV_SUPPORT_HOLD";rows.append(rec);continue
            ix,r=cand[common],rad[common]
            rec.update(status="EXECUTED",coverage_min=min(fractions),
                       n_local=int(np.sum(r<=100)),n_domain=int(len(ix)),
                       earlier_behavior=b0,later_behavior=b1,
                       delta_log_q90=b1["log_q90"]-b0["log_q90"],
                       delta_q90_km=b1["q90_km"]-b0["q90_km"],
                       delta_fixed12_q90_km=b1["fixed12_q90_km"]-b0["fixed12_q90_km"],
                       delta_q50_km=b1["q50_km"]-b0["q50_km"],
                       delta_hourly_count=b1["hourly_count"]-b0["hourly_count"],
                       local_climate_change=(v1[ix[r<=100]].mean(0)-v0[ix[r<=100]].mean(0)).tolist(),
                       climate={str(f):exposure(v0[ix],v1[ix],r,f) for f in ac.MULT})
            rows.append(rec)
    ok=[x for x in rows if x["status"]=="EXECUTED"]
    totals=[]
    for label,rr in [("known_stage",[r for r in ok if r["panel"][3]!="unknown"]),
                     ("unknown_stage",[r for r in ok if r["panel"][3]=="unknown"])]:
        r=[x for x in rr if x["climate"]["1.0"]["local_lost"]>1e-8]
        totals.append(dict(panel=label,n_pairs=len(rr),n_sites=len({x["panel"][2] for x in rr}),
                           n_positive_loss=len(r),n_longer=sum(x["delta_log_q90"]>0 for x in r),
                           n_shorter=sum(x["delta_log_q90"]<0 for x in r),
                           n_longer_fixed12=sum(x["delta_fixed12_q90_km"]>0 for x in r)))
    result=dict(status="EXPLORATORY_ONLY",support=support,rows=rows,summary=totals,
                rejections=dict(rejected),source_audit=audit,
                limits="Site-month ambient reference, not realized niche. All outcome distances independent of environmental matching. Two regions maximum; consecutive pairs can share seasons. Known/unknown stage separate. No p-values, no confirmed biological response, no future projection. Restricted mean is a capped physical summary, not an observed distance.")
    (out/"observed_radial_response.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    print("OBSERVED_RADIAL_RESPONSE",json.dumps(result,allow_nan=False),flush=True)
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="--selftest":selftest();print("SELFTEST_PASS")
    else:main(Path(sys.argv[1]),Path(sys.argv[2]))
