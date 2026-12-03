"""Aggregate completed DJF offshore extractions on identical marine centers.
Frozen before pilot outcomes. Recompute classifications after intersecting
center validity, not merely intersecting tile summaries. Require support
>=80% of fixed ocean mask, >=5 centers within100 and >=20 within300 km.
Each model's own 1995–2014 climate reference, not GPS or observed values.
Uniform model and equal-institution weights. Model-specific signs and
scenario differences on identical centers. No extrapolation beyond 300 km.
Model-level threshold sensitivity and historical split retained.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT

def categorize(a,z,q,c,r,f):
    counts=np.zeros(4)
    for m in range(3):
        hits=cKDTree(z[m,c]/SCALE).query_ball_point(a[m,q]/SCALE,r=f+1e-10,p=np.inf)
        d=np.array([r[h].min() if len(h) else np.inf for h in hits])
        counts+=np.array([(d<=100).mean(),((d>100)&(d<=150)).mean(),((d>150)&(d<=300)).mean(),np.isinf(d).mean()])/3
    assert abs(counts.sum()-1)<1e-9
    return counts
def main(root,roster,models,out,cutoff=100.):
    out.mkdir(parents=True,exist_ok=True)
    f,b=native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    c=pd.read_csv(roster/"common_support.csv")
    b=b.merge(c[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108
    frozen=json.loads((roster/"roster.json").read_text())
    data={};inst={};base=None;valid=[]
    for p in sorted(models.iterdir()):
        if not p.is_dir():continue
        if not (p/"receipt.json").exists():continue
        rec=json.loads((p/"receipt.json").read_text());m=rec["model"]
        assert m in frozen["sets"]["expanded"] and m not in data and rec["status"]=="EXECUTED"
        with np.load(p/"offshore_fields.npz",allow_pickle=False) as x:a={k:x[k] for k in x.files}
        if base is None:base={k:a[k] for k in ("sample_id","lat","lon")}
        else:
            assert all(np.array_equal(base[k],a[k]) for k in base),m
        assert a["valid"].dtype==bool
        for k in ("past","early","late","ssp245_2041-2060","ssp245_2081-2100","ssp585_2041-2060","ssp585_2081-2100"):
            assert a[k].shape==(3,len(a["valid"]),3)
            assert np.isfinite(a[k][:,a["valid"]]).all()
        data[m]=a;inst[m]=rec["institution"];valid.append(a["valid"]&np.isfinite(a["mapping_km"])&(a["mapping_km"]<=cutoff))
    assert data,"No complete model artifacts"
    common=np.logical_and.reduce(valid);la,lo=base["lat"],base["lon"];tree=cKDTree(native.xyz(la,lo))
    print("COMMON_CENTERS",json.dumps(dict(models=list(data),total=len(common),common=int(common.sum()),mapping_cutoff_km=cutoff)),flush=True)
    rows=[];support=[]
    for t in b.itertuples():
        k=np.asarray(tree.query_ball_point(native.xyz([t.lat],[t.lon])[0],2*np.sin(320/6371.0088/2)),int)
        d=geo_radius(t.lat,t.lon,la[k],lo[k]);g=(d>2)&(d<=300);k,d=k[g],d[g]
        near=d<=100;ok=common[k]
        n100=int((near&ok).sum());n300=int(ok.sum());raw100=int(near.sum());raw300=len(k)
        keep=n100>=5 and n300>=20 and n100/max(raw100,1)>=.8 and n300/max(raw300,1)>=.8
        support.append(dict(tile=int(t.tile),recorded_any=bool(t.recorded_any),recorded_ADPE=bool(t.recorded_ADPE),recorded_CHPE=bool(t.recorded_CHPE),recorded_GEPE=bool(t.recorded_GEPE),rock_area_m2=float(t.rock_area_m2),n100=n100,n300=n300,raw100=raw100,raw300=raw300,eligible=keep))
        if not keep:continue
        q=k[ok&near];cc=k[ok];r=d[ok]
        for model,a in data.items():
            scenarios=[("historical_split","2005-2014",a["early"],a["late"])]
            for e in ("ssp245","ssp585"):
                for period in ("2041-2060","2081-2100"):
                    scenarios.append((e,period,a["past"],a[e+"_"+period]))
            for e,p,ref,z in scenarios:
                for scale in MULT:
                    cat=categorize(ref,z,q,cc,r,scale)
                    rows.append(dict(tile=int(t.tile),model=model,institution=inst[model],scenario=e,period=p,multiplier=scale,local=cat[0],extension_100_150=cat[1],extension_150_300=cat[2],none300=cat[3]))
    s=pd.DataFrame(support);s.to_csv(out/"common_tile_support.csv",index=False)
    d=pd.DataFrame(rows);d.to_csv(out/"common_tile_accessibility.csv",index=False)
    if not len(d):
        rec=dict(status="SUPPORT_HOLD",models=list(data),mapping_cutoff_km=cutoff,common_centers=int(common.sum()),total_centers=len(common),tiles=0,recorded_tiles=0)
        (out/"summary.json").write_text(json.dumps(rec,indent=2));print("COMMON_OFFSHORE_RESULT",json.dumps(rec),flush=True);return
    d=d.merge(s,on="tile",validate="many_to_one")
    metrics=["local","extension_100_150","extension_150_300","none300"]
    outrows=[]
    for label,sel in [("all",np.ones(len(d),bool)),("recorded",d.recorded_any),("ADPE",d.recorded_ADPE),("CHPE",d.recorded_CHPE),("GEPE",d.recorded_GEPE)]:
        a=d[sel]
        if not len(a):continue
        for keys,g in a.groupby(["scenario","period","multiplier","model","institution"]):
            outrows.append(dict(group=label,scenario=keys[0],period=keys[1],multiplier=keys[2],model=keys[3],institution=keys[4],tiles=g.tile.nunique(),**{v:float(g[v].mean()) for v in metrics}))
    by=pd.DataFrame(outrows);by.to_csv(out/"model_summary.csv",index=False)
    summaries=[];contrasts=[]
    for keys,g in by.groupby(["group","scenario","period","multiplier"]):
        modelmean=g[metrics].mean();instmean=g.groupby("institution")[metrics].mean().mean()
        summaries.append(dict(group=keys[0],scenario=keys[1],period=keys[2],multiplier=float(keys[3]),models=len(g),institutions=g.institution.nunique(),tiles=int(g.tiles.iloc[0]),model_equal=modelmean.to_dict(),institution_equal=instmean.to_dict(),model_min=g[metrics].min().to_dict(),model_max=g[metrics].max().to_dict()))
    f=by[by.scenario.isin(["ssp245","ssp585"])]
    for keys,g in f.groupby(["group","period","multiplier"]):
        lo=g[g.scenario=="ssp245"].set_index("model");hi=g[g.scenario=="ssp585"].set_index("model")
        assert set(lo.index)==set(hi.index)
        delta=hi[metrics]-lo[metrics]
        contrasts.append(dict(group=keys[0],period=keys[1],multiplier=float(keys[2]),models=len(delta),mean_delta=delta.mean().to_dict(),none300_high_gt_moderate=int((delta.none300>0).sum()),local_high_lt_moderate=int((delta.local<0).sum())))
    rec=dict(status="EXECUTED",models=list(data),expected_models=len(frozen["sets"]["expanded"]),mapping_cutoff_km=cutoff,common_centers=int(common.sum()),total_centers=len(common),tiles=int(s.eligible.sum()),recorded_tiles=int(s.loc[s.eligible,"recorded_any"].sum()),summary=summaries,contrasts=contrasts,limits="Model-internal DJF climatology; identical fixed marine sampling centers across included models, separate model climate references. Incomplete ensemble if fewer than 27 models. Not observed calibration, habitat, movement, or abundance prediction.")
    (out/"summary.json").write_text(json.dumps(rec,indent=2,allow_nan=False))
    print("COMMON_OFFSHORE_RESULT",json.dumps({**rec,"summary":[x for x in summaries if x["group"] in ("all","recorded") and x["multiplier"]==1],"contrasts":[x for x in contrasts if x["group"] in ("all","recorded") and x["multiplier"]==1]},allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:5]),float(sys.argv[5]) if len(sys.argv)>5 else 100.)
