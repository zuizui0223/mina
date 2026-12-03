"""Ardley Island published-summary external contrast; NOT a raw-GPS replication.
Outcome means transcribed from Machado-Gaye et al. 2025, Table II, p.388,
doi:10.1017/S0954102025100291 (CC BY 4.0), PDF visually checked.
Five years are all reported years; two species separately, same environment.
Endpoint = log1p(mean per-trip maximum radial distance), NOT Petrel's
median deployment Q90. Chick-rearing sampling spans seasons and exact dates
are unavailable, so December climate is a proxy, not exact temporal matching.
No individual-level independence, causal inference, or formal validation.
Primary environmental definition and support rules copied unchanged from the
Petrel SIC-temperature secondary analysis; reference 1995-2014 December,
target 2019-2023 December. Both ice products, EN4 T observation weight >=0.1.
No radius, time window or tolerance selection after results. Report all effects.
"""
import json,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.spatial import cKDTree
import petrel_longterm_response as r
import petrel_longterm_response_repaired as osi
import petrel_longterm_response_nsidc as nsidc
from petrel_twoaxis_response import audit_mask,exposure2,selftest
ANCHOR=(-62-13/60,-58-56/60)
YEARS=list(range(2019,2024))
# Article Table II: per-trip means and annual support; not individual counts
# pooled across years. Preserve published endpoint units and exact values.
PUBLISHED={
    "ADPE":dict(max_km=[6.60,25.15,16.95,19.25,10.30],
                duration_h=[9.07,20.85,19.31,16.73,10.92],
                total_km=[19.33,64.66,46.95,47.80,25.43],
                trips=[67,59,98,86,35],birds=[19,16,24,10,6]),
    "GEPE":dict(max_km=[16.54,22.85,18.55,17.48,15.43],
                duration_h=[9.39,11.94,12.07,12.09,10.85],
                total_km=[38.07,51.97,44.80,42.10,36.79],
                trips=[100,83,115,122,74],birds=[19,20,21,21,8])}
def scalar(x):
    if isinstance(x,np.generic):return x.item()
    raise TypeError(type(x).__name__)
def run(out):
    selftest()
    assert r.YEARS==YEARS
    assert sum(PUBLISHED["ADPE"]["trips"])==345
    assert sum(PUBLISHED["GEPE"]["trips"])==494
    out.mkdir(exist_ok=True,parents=True)
    months=[y*100+12 for y in r.REF+YEARS]
    with ThreadPoolExecutor(max_workers=6) as ex:rr=list(ex.map(r.old.acquire,months))
    ice={k:d for k,d,_ in rr if d is not None}
    (out/"ice_receipts.json").write_text(json.dumps([q for _,_,q in rr],indent=2))
    assert len(ice)==len(months),"missing ice"
    ela,elo,en,receipt=r.base.load_en4(months)
    (out/"en4_receipt.json").write_text(json.dumps(receipt,indent=2))
    la,lo,_,_,fp=next(iter(ice.values()))
    assert all(x[-1]==fp for x in ice.values())
    ii=np.flatnonzero(np.isfinite(la)&np.isfinite(lo)&(la<-50)&(lo>=-180)&(lo<=360))
    rad=r.old.distance(*ANCHOR,la[ii],lo[ii]);ii=ii[(rad>2)&(rad<=300)]
    la,lo=la[ii],lo[ii];rad=r.old.distance(*ANCHOR,la,lo);near=rad<=100
    a,b=np.meshgrid(ela,elo,indexing="ij");a=a.ravel();b=b.ravel()
    _,j=cKDTree(r.old.xyz(a,b)).query(r.old.xyz(la,lo))
    sep=r.old.GD.inv(lo,la,b[j],a[j])[2]/1000
    vv=[];gg=[]
    for m in months:
        _,_,sic,good,_=ice[m];d=en[m]
        v=np.column_stack([sic[ii],d["thetao"].ravel()[j]])
        w=d["thetao_obs_weights"].ravel()[j]
        g=good[ii]&(sep<=80)&np.isfinite(v).all(1)&(v[:,0]>=0)&(v[:,0]<=100)&(v[:,1]>=-5)&(v[:,1]<=30)&np.isfinite(w)&(w>=.1)
        vv.append(v);gg.append(g)
    v=np.stack(vv);g=np.stack(gg)
    audit,fixed=audit_mask(g,near)
    result=dict(product=sys.argv[1],source="10.1017/S0954102025100291 Table II",
        anchor=ANCHOR,years=YEARS,support=audit,published=PUBLISHED,
        status="SUPPORT_HOLD" if not audit["gate"] else "EXPLORATORY_SUMMARY_ONLY",
        effects={},annual_environment={},
        limits="Different endpoint and unknown exact observation dates. December exposure proxy; one new colony, five years, two species sharing environment. No direct GPS replication or biological validation.")
    print("ARDLEY_SUPPORT",json.dumps(audit,default=scalar),flush=True)
    if audit["gate"]:
        n=len(r.REF);f=fixed
        x=np.nanmean(np.where(g[:n,f,None],v[:n,f],np.nan),axis=0)
        env={y:exposure2(x,v[n+i,f],rad[f]) for i,y in enumerate(YEARS)}
        result["annual_environment"]=env
        e=[env[y] for y in YEARS]
        pred={"signed_T":[z["signed_local_change"][1] for z in e],
              "signed_SIC":[z["signed_local_change"][0] for z in e],
              "local_mismatch":[z["local_mismatch"] for z in e],
              "restricted_shift":[z["analogue"]["1.0"]["restricted_shift"] for z in e]}
        for sp,p in PUBLISHED.items():
            result["effects"][sp]={endpoint:{k:r.effect(x,np.log1p(p[endpoint])) for k,x in pred.items()}
                for endpoint in ("max_km","duration_h","total_km")}
    (out/"ardley_summary_contrast.json").write_text(json.dumps(result,indent=2,allow_nan=False,default=scalar))
    print("ARDLEY_SUMMARY_CONTRAST",json.dumps(result,allow_nan=False,default=scalar),flush=True)
if __name__=="__main__":
    assert len(sys.argv)==2 and sys.argv[1] in ("osi","nsidc")
    r.YEARS=YEARS
    r.main=run
    (osi if sys.argv[1]=="osi" else nsidc).main()
