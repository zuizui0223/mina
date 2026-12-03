"""Historical forward replay of colony-specific climate accessibility.
Predeclared before replay: match identical calendar months in earlier/later
seasons within site/species/stage; >=5 deployments in each group/month BEFORE
environment readback, >=5 after QA. No borrowing other sites or inferred stages.
Primary reference climate = individual hourly used SIC/T/S vectors, not fitted
niche; componentwise tolerance 10 percentage points, .25 degC, .1 practical
salinity. Multipliers .5,1,2 fixed, descriptive (not tolerance limits).
Common wet/observation support in both years, >=80% of source valid marine
centres within 300km and >=20 centres, >=80% source observed fixes, >=5 fixes.
Nearest analogue is minimum WGS84 colony radius among common grid centres,
not actual route/travel cost. Compare baseline vs later fraction available
within 100/150/300km and observed source q90 used radius; report losses,
gains, and paired distance shift among references with both analogues;
no finite imputation for no analogue within 300km.
Held-season used positions compared with earlier used climate pool, and
distance-ring matched available centres; no fit, no physiological claim.
Equal deployment then month; sites/stages separate, no p-values.
Stage-mixed CHPE source panel separate and overlapping with known-stage Signy.
No projection into 2100 yet. Preserve all previous models/manuscript.
"""
import sys,json
from collections import defaultdict,Counter
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.spatial import cKDTree
import gps_niche_transfer as base
import gps_chinstrap_geographic_transfer as mixed
old=base.old
SCALE=np.array([10.,.25,.1])
MULT=(.5,1.,2.)
def mean(a):return float(np.mean(a))
def count(rs):return len({x["dep"] for x in rs})
def ymonth(y,m):return (y+(m<7))*100+m
def prepare(root,out):
    a,aa=old.read_bas(root/"bas");b,bb=old.read_raatd(root/"raatd")
    c,cc=mixed.read_chpe(root/"bas")
    records=a+b+c
    months=sorted({int(k) for x in records for k in x[-1].month.unique()})
    with ThreadPoolExecutor(max_workers=6) as ex:rr=list(ex.map(old.acquire,months))
    ice={k:d for k,d,_ in rr if d is not None};assert len(ice)==len(months)
    (out/"osi_receipts.json").write_text(json.dumps([q for _,_,q in rr],indent=2))
    elat,elon,en,receipt=base.load_en4(months)
    (out/"en4_receipt.json").write_text(json.dumps(receipt,indent=2))
    la,lo,_,_,fp=next(iter(ice.values()));assert all(x[-1]==fp for x in ice.values())
    ids=np.flatnonzero(np.isfinite(la)&np.isfinite(lo)&(la<-50)&(lo>=-180)&(lo<=360))
    la,lo=la[ids],lo[ids];tree=cKDTree(old.xyz(la,lo))
    ela,elo=np.meshgrid(elat,elon,indexing="ij");ela=ela.ravel();elo=elo.ravel()
    et=cKDTree(old.xyz(ela,elo));_,j=et.query(old.xyz(la,lo))
    sep=old.GD.inv(lo,la,elo[j],ela[j])[2]/1000
    grid={}
    for m in months:
        _,_,sic,good,_=ice[m];d=en[m]
        v=np.column_stack([sic[ids],d["thetao"].ravel()[j],d["so"].ravel()[j]])
        w=np.column_stack([d["thetao_obs_weights"].ravel()[j],d["so_obs_weights"].ravel()[j]])
        g=good[ids]&(sep<=80)&np.isfinite(v).all(1)&(v[:,1]>=-5)&(v[:,1]<=30)&(v[:,2]>0)&(v[:,2]<=45)&np.isfinite(w).all(1)&(w>=.1).all(1)
        grid[m]=(v,g)
    return records,la,lo,tree,grid,dict(bas=aa,raatd=bb,mixed=cc)
def profile(records,la,lo,tree,grid):
    raw=defaultdict(list);good=defaultdict(list);reject=Counter()
    for src,sp,site,stage,yr,dep,anchor,kind,d in records:
        group=(src,sp,site,stage)
        cand=np.asarray(tree.query_ball_point(old.xyz([anchor[0]],[anchor[1]])[0],2*np.sin(320/6371.0088/2)),int)
        rad=old.distance(*anchor,la[cand],lo[cand])
        ok=(rad>2)&(rad<=300);cand,rad=cand[ok],rad[ok]
        for m,z in d.groupby("month"):
            m=int(m);key=(*group,int(yr),m%100)
            raw[key].append(dep)
            _,ix=tree.query(old.xyz(z.lat,z.lon))
            dd=old.GD.inv(z.lon.to_numpy(),z.lat.to_numpy(),lo[ix],la[ix])[2]/1000
            ur=old.distance(*anchor,la[ix],lo[ix]);r=z.r.to_numpy()
            v,g=grid[m]
            ok=(dd<=25)&(r<=300)&(ur>2)&(ur<=300)&g[ix]&np.isfinite(dd)
            # Retain exact used cells within adequately supported radial rings.
            rings=np.minimum((ur//50).astype(int),5)
            crings=np.minimum((rad//50).astype(int),5)
            validrings={k for k in range(6) if (g[cand]&(crings==k)).sum()>=3}
            ok&=np.isin(rings,list(validrings))
            if ok.sum()<5 or ok.mean()<.8:reject[key]+=1;continue
            assert np.isin(ix[ok],cand).all()
            good[key].append(dict(dep=dep,anchor=anchor,ix=ix[ok],n=len(z),cand=cand,rad=rad,rings=rings[ok],q90=float(np.quantile(ur[ok],.9)),m=m))
    return raw,good,reject
def minradius(q,v,r,f):
    # Chebyshev in three scaled axes; unique reference cells for speed.
    # Infinity is explicitly right-censored/no match within the search domain.
    a=cKDTree(v/SCALE)
    hits=a.query_ball_point(q/SCALE,r=f+1e-10,p=np.inf)
    return np.array([r[h].min() if len(h) else np.inf for h in hits])
def avg_rows(rows):
    # Equal deployments, not fixes or repeated months.
    keys=sorted(set().union(*(x.keys() for x in rows)))
    return {k:mean([r[k] for r in rows if r.get(k) is not None]) if any(r.get(k) is not None for r in rows) else None for k in keys if k!="dep"}
def compare(ref,target,grid,m0,m1):
    v0,g0=grid[m0];v1,g1=grid[m1]
    by={f:[] for f in MULT};used_hold={f:[] for f in MULT}
    dropped=Counter();refpool=[]
    for x in ref:
        c=x["cand"];r=x["rad"];u=x["ix"]
        both=g0[c]&g1[c];den=int(g0[c].sum())
        if den<20 or both.sum()<20 or both.sum()/den<.8:dropped["grid_common"]+=1;continue
        c,r=c[both],r[both]
        ok=g1[u]
        if ok.sum()<5 or ok.sum()/x["n"]<.8:dropped["fix_common"]+=1;continue
        u=u[ok];assert np.isin(u,c).all()
        q,ct=np.unique(u,return_counts=True);q=v0[q];wt=ct/ct.sum()
        refpool.append(q)
        for f in MULT:
            d0=minradius(q,v0[c],r,f);d1=minradius(q,v1[c],r,f)
            assert np.isfinite(d0).all()
            bothfinite=np.isfinite(d1)
            z=dict(dep=x["dep"],grid_coverage=float(len(c)/den),fix_common=float(len(u)/x["n"]),ref_q90=x["q90"])
            for k,R in [("100",100),("150",150),("300",300),("q90",x["q90"])]:
                a=d0<=R;b=d1<=R
                z["base_"+k]=float(wt@a);z["later_"+k]=float(wt@b)
                z["delta_"+k]=float(wt@(b.astype(float)-a.astype(float)))
                z["loss_"+k]=float(wt@(a&~b));z["gain_"+k]=float(wt@(~a&b))
            z["paired_shift_km"]=float(np.sum(wt[bothfinite]*(d1[bothfinite]-d0[bothfinite]))/wt[bothfinite].sum()) if bothfinite.any() else None
            z["paired_shift_weight"]=float(wt@bothfinite)
            z["lost_within300"]=float(wt@~bothfinite)
            by[f].append(z)
    if len(refpool)<5:return None,dict(dropped),len(refpool)
    # Held year use overlap with earlier observed climate set vs ring-uniform
    # baseline, on common environmental support, not a predictive accuracy claim.
    pool=np.concatenate(refpool);pt=cKDTree(pool/SCALE)
    for x in target:
        c=x["cand"];r=x["rad"];u=x["ix"];rings=x["rings"]
        both=g0[c]&g1[c];den=int(g1[c].sum())
        if den<20 or both.sum()<20 or both.sum()/den<.8:dropped["held_grid_common"]+=1;continue
        c,r=c[both],r[both];rb=np.minimum((r//50).astype(int),5)
        common=g0[u]
        validrings={k for k in range(6) if (rb==k).sum()>=3}
        common&=np.isin(rings,list(validrings))
        if common.sum()<5 or common.sum()/x["n"]<.8:dropped["held_fix_common"]+=1;continue
        u=u[common];rings=rings[common]
        ud=pt.query(v1[u]/SCALE,p=np.inf)[0];ad=pt.query(v1[c]/SCALE,p=np.inf)[0]
        for f in MULT:
            available=sum(int((rings==k).sum())*mean(ad[rb==k]<=f+1e-10) for k in validrings if (rings==k).any())/len(u)
            used=mean(ud<=f+1e-10)
            used_hold[f].append(dict(dep=x["dep"],held_used_analogue=used,held_available_analogue=available,held_difference=used-available))
    result=[]
    for f in MULT:
        result.append(dict(multiplier=f,n_reference=len(by[f]),n_held=len(used_hold[f]),reference=avg_rows(by[f]),held=avg_rows(used_hold[f]) if len(used_hold[f])>=5 else None))
    return result,dict(dropped),len(refpool)
def main():
    root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
    records,la,lo,tree,grid,audit=prepare(root,out)
    raw,good,reject=profile(records,la,lo,tree,grid)
    panels=defaultdict(list)
    for key,rs in raw.items():
        if len(set(rs))>=5:panels[(*key[:4],key[-1])].append(key[-2])
    pairs=[];support=[]
    for key,ys in sorted(panels.items()):
        ys=sorted(set(ys));group=key[:4];m=key[-1]
        for i,y0 in enumerate(ys):
            for y1 in ys[i+1:]:
                k0=(*group,y0,m);k1=(*group,y1,m)
                a,b=good[k0],good[k1]
                rec=dict(source=group[0],species=group[1],site=group[2],stage=group[3],month=m,reference_season=y0,later_season=y1,reference_pre=len(set(raw[k0])),held_pre=len(set(raw[k1])),reference_matched=count(a),held_matched=count(b))
                if count(a)<5 or count(b)<5:rec["status"]="JOINT_SUPPORT_HOLD";support.append(rec);continue
                res,drop,n=compare(a,b,grid,ymonth(y0,m),ymonth(y1,m))
                rec.update(status="EXECUTED" if res else "COMMON_SUPPORT_HOLD",common_reference=n,rejections=drop)
                support.append(rec)
                if res:pairs.append(dict(**rec,results=res))
    result=dict(status="EXECUTED",tolerance=SCALE.tolist(),multipliers=list(MULT),n_pre_tracks=len(records),n_matched_months=sum(map(len,good.values())),n_pairs=len(pairs),support=support,pairs=pairs,limits="Historical within-colony calendar-month replay; same variable definition and common grid; empirical reference climate not tolerance or habitat suitability. 300km radius is a search cap, not a biological barrier; nearest radius not travel distance. Stage-mixed Signy overlaps stage-known panel. EN4 1deg, OSI 25km, observation weights >=0.1; no future CMIP values.")
    def convert(x):
        if isinstance(x,np.generic):return x.item()
        raise TypeError(type(x))
    (out/"accessibility.json").write_text(json.dumps(result,indent=2,allow_nan=False,default=convert))
    print("ACCESSIBILITY_RESULT",json.dumps(result,allow_nan=False,default=convert),flush=True)
if __name__=="__main__":main()
