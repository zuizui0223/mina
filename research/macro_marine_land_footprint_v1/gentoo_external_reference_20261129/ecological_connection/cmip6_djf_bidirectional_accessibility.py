"""Matched bidirectional DJF climate analogue test, physical diagnostic.
Frozen after reverse-only common-support results, before forward outcomes.
Same 27 models, exact common eligible 100km native mapping support (also 75/50
as fixed sensitivity), same calendar months and coastal anchors.
For each sampled source cell within 100km, search target 2–300km for analogues.
Reverse (past -> future) = loss of old local climate access; forward
(future -> past) = novel future local climate relative to past nearby sea.
Both directions use identical origins, reference count, search geometry,
variables, thresholds, weights. Joint categories pair at same sample cell
and month (different climate vectors), not individuals or ecological states.
Fixed componentwise 0.5/1/2 thresholds; additional model-specific historical
Q95 of minimum scaled Chebyshev distance to a 300km analogue, both directions
in 1995-2004 vs 2005-2014, equal tile/month/direction weighting.
Q95 calibrated in-sample; no out-of-sample/physiological tolerance claim.
Historical 10-year periods versus 20-year future periods not equivalent.
No selection of model/tolerance; all scenarios, cohorts, mapping sensitivities.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist
from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT

def weighted_q(v,w,p):
    v=np.asarray(v);w=np.asarray(w)
    i=np.argsort(v,kind="stable");v=v[i];w=w[i]
    assert np.isfinite(v).all() and np.isfinite(w).all() and (w>0).all()
    return float(v[np.searchsorted(np.cumsum(w),p*w.sum(),side="left")])
def mins(a,z,q,c,r):
    # One pairwise matrix per month/direction, all radii derive from it.
    # No nearest wet rescue or inferred route, just the common sample geometry.
    out=[]
    for m in range(3):
        v=cdist(a[m,q]/SCALE,z[m,c]/SCALE,metric="chebyshev")
        d=np.stack([v[:,r<=R].min(1) for R in (100.,150.,300.)],axis=1)
        assert (d[:,0]>=d[:,1]-1e-12).all() and (d[:,1]>=d[:,2]-1e-12).all()
        out.append(d)
    return np.concatenate(out,axis=0)
def classify(rev,fwd,f):
    r=rev[:,2]>f+1e-10;t=fwd[:,2]>f+1e-10
    a=dict(reverse_none300=float(r.mean()),forward_none300=float(t.mean()),
           both=float((r&t).mean()),reverse_only=float((r&~t).mean()),
           forward_only=float((~r&t).mean()),neither=float((~r&~t).mean()),
           reverse_local=float((rev[:,0]<=f+1e-10).mean()),forward_local=float((fwd[:,0]<=f+1e-10).mean()),
           reverse_none150=float((rev[:,1]>f+1e-10).mean()),forward_none150=float((fwd[:,1]>f+1e-10).mean()))
    assert abs(a["both"]+a["reverse_only"]+a["forward_only"]+a["neither"]-1)<1e-9
    assert abs(a["reverse_none300"]-a["forward_none300"]-(a["reverse_only"]-a["forward_only"]))<1e-9
    return a
def main(root,roster,models,previous,out,cutoff):
    out.mkdir(exist_ok=True,parents=True)
    f,b=native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    c=pd.read_csv(roster/"common_support.csv")
    b=b.merge(c[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108
    frozen=json.loads((roster/"roster.json").read_text())
    data={};inst={};base=None;valid=[]
    for p in sorted(models.iterdir()):
        rec=json.loads((p/"receipt.json").read_text());m=rec["model"]
        assert m in frozen["sets"]["expanded"] and rec["status"]=="EXECUTED" and m not in data
        with np.load(p/"offshore_fields.npz",allow_pickle=False) as x:a={k:x[k] for k in x.files}
        if base is None:base={k:a[k] for k in ("sample_id","lat","lon")}
        else:assert all(np.array_equal(base[k],a[k]) for k in base)
        valid.append(a["valid"]&np.isfinite(a["mapping_km"])&(a["mapping_km"]<=cutoff))
        data[m]=a;inst[m]=rec["institution"]
    assert set(data)==set(frozen["sets"]["expanded"]) and len(data)==27
    common=np.logical_and.reduce(valid)
    la,lo=base["lat"],base["lon"];tree=cKDTree(native.xyz(la,lo));entries=[]
    for t in b.itertuples():
        k=np.asarray(tree.query_ball_point(native.xyz([t.lat],[t.lon])[0],2*np.sin(320/6371.0088/2)),int)
        r=geo_radius(t.lat,t.lon,la[k],lo[k]);g=(r>2)&(r<=300);k,r=k[g],r[g]
        near=r<=100;ok=common[k];n100=int((near&ok).sum());n300=int(ok.sum())
        if n100>=5 and n300>=20 and n100/max(int(near.sum()),1)>=.8 and n300/max(len(k),1)>=.8:
            entries.append((int(t.tile),k[near&ok],k[ok],r[ok]))
    old_support=pd.read_csv(previous/"common_tile_support.csv")
    assert old_support.eligible.isin([True,False,0,1]).all()
    assert set(x[0] for x in entries)==set(old_support.loc[old_support.eligible.astype(bool),"tile"])
    assert len(entries)>0
    rows=[];cal=[]
    for m,a in data.items():
        hist=[]
        for tile,q,c,r in entries:
            rev=mins(a["early"],a["late"],q,c,r);fwd=mins(a["late"],a["early"],q,c,r)
            hist.append((rev,fwd))
        v=np.concatenate([x[:,2] for h in hist for x in h])
        w=np.concatenate([np.full(len(x),1/(2*len(x))) for h in hist for x in h])
        q95=weighted_q(v,w,.95)
        cal.append(dict(model=m,institution=inst[m],q95=q95,history_weighted_cdf=float(w[v<=q95+1e-10].sum()/w.sum())))
        th=[(str(x),x) for x in MULT]+[("historical_Q95",q95)]
        for (tile,q,c,r),(rev,fwd) in zip(entries,hist):
            for label,threshold in th:rows.append(dict(tile=tile,model=m,institution=inst[m],scenario="historical_split",period="2005-2014",threshold=label,threshold_value=threshold,**classify(rev,fwd,threshold)))
            for exp in ("ssp245","ssp585"):
                for period in ("2041-2060","2081-2100"):
                    z=a[exp+"_"+period];rev=mins(a["past"],z,q,c,r);fwd=mins(z,a["past"],q,c,r)
                    for label,threshold in th:rows.append(dict(tile=tile,model=m,institution=inst[m],scenario=exp,period=period,threshold=label,threshold_value=threshold,**classify(rev,fwd,threshold)))
        print("BIDIRECTIONAL_MODEL",m,"Q95",q95,flush=True)
    d=pd.DataFrame(rows)
    # Exact reverse replay against already published same-support fixed-threshold
    # result; no result accepted unless agreement to numerical precision.
    old=pd.read_csv(previous/"common_tile_accessibility.csv")
    fixed=d[d.threshold!="historical_Q95"].copy();fixed["multiplier"]=fixed.threshold.astype(float)
    keys=["tile","model","scenario","period","multiplier"]
    x=fixed.merge(old[keys+["none300","local","extension_100_150"]],on=keys,validate="one_to_one")
    assert len(x)==len(fixed)==len(old)
    errs=[float(np.max(np.abs(x.reverse_none300-x.none300))),float(np.max(np.abs(x.reverse_local-x.local))),float(np.max(np.abs(x.reverse_none150-(1-x.local-x.extension_100_150))))]
    assert max(errs)<1e-9,errs
    d.to_csv(out/"tile_bidirectional.csv",index=False)
    pd.DataFrame(cal).to_csv(out/"historical_calibration.csv",index=False)
    d=d.merge(b[["tile","block","recorded_any","recorded_ADPE","recorded_CHPE","recorded_GEPE"]],on="tile",validate="many_to_one")
    metrics=list(classify(np.zeros((1,3)),np.zeros((1,3)),1))
    models_summary=[]
    for group,sel in [("all",np.ones(len(d),bool)),("recorded",d.recorded_any.astype(bool)),("ADPE",d.recorded_ADPE.astype(bool)),("CHPE",d.recorded_CHPE.astype(bool)),("GEPE",d.recorded_GEPE.astype(bool))]:
        x=d.loc[sel]
        for k,g in x.groupby(["scenario","period","threshold","model","institution"]):
            models_summary.append(dict(group=group,scenario=k[0],period=k[1],threshold=k[2],model=k[3],institution=k[4],tiles=g.tile.nunique(),**{v:float(g[v].mean()) for v in metrics}))
    mm=pd.DataFrame(models_summary);mm.to_csv(out/"model_bidirectional.csv",index=False)
    summaries=[];contrasts=[]
    for k,g in mm.groupby(["group","scenario","period","threshold"]):
        summaries.append(dict(group=k[0],scenario=k[1],period=k[2],threshold=k[3],models=len(g),tiles=int(g.tiles.iloc[0]),model_equal=g[metrics].mean().to_dict(),institution_equal=g.groupby("institution")[metrics].mean().mean().to_dict(),reverse_gt_forward=int((g.reverse_none300>g.forward_none300+1e-12).sum())))
    for k,g in mm[mm.scenario.isin(["ssp245","ssp585"])].groupby(["group","period","threshold"]):
        lo=g[g.scenario=="ssp245"].set_index("model");hi=g[g.scenario=="ssp585"].set_index("model")
        assert set(lo.index)==set(hi.index)
        delta=hi[metrics]-lo[metrics]
        contrasts.append(dict(group=k[0],period=k[1],threshold=k[2],mean_delta=delta.mean().to_dict(),reverse_high_gt_moderate=int((delta.reverse_none300>1e-12).sum()),forward_high_gt_moderate=int((delta.forward_none300>1e-12).sum())))
    rec=dict(status="EXECUTED",mapping_cutoff_km=cutoff,models=len(data),centers=int(common.sum()),tiles=len(entries),recorded_tiles=int(b.loc[b.tile.isin([x[0] for x in entries]),"recorded_any"].sum()),reverse_replay_max_error=max(errs),calibration=dict(min=min(x["q95"] for x in cal),median=float(np.median([x["q95"] for x in cal])),max=max(x["q95"] for x in cal)),summary=summaries,contrasts=contrasts,limits="Matched model-internal DJF climate-space directions; source and target share identical geographic domains and thresholds. Historical calibration is in-sample on two ten-year windows, not biological tolerance; fixed and calibrated results all retained. No population or movement prediction.")
    (out/"summary.json").write_text(json.dumps(rec,indent=2,allow_nan=False))
    print("BIDIRECTIONAL_RESULT",json.dumps({**rec,"summary":[x for x in summaries if x["group"] in ("all","recorded") and x["threshold"] in ("1.0","historical_Q95")],"contrasts":[x for x in contrasts if x["group"] in ("all","recorded")]},allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:6]),float(sys.argv[6]))
