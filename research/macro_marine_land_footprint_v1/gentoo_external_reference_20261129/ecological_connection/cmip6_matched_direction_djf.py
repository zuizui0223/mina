"""Matched-direction DJF climate analogue diagnostic.
Frozen after cross-season joint audit, before matched forward outcomes.
Same 27 model roster, exact 100km mapping common marine support, same
DJF calendar-month climatology, same 2–100km query and 2–300km target
domains, same fixed componentwise thresholds (.5,1,2 x 10pp,.25C,.1).
Reverse: earlier local query vs later search. Forward: later local
query vs earlier search. Both use identical sample centres and weights.
Validate reverse classification against frozen common-support artifact
for all rows; no change to original endpoints. No observed calibration,
physiological thresholds, biological prediction, or inferential p-values.
Historical split is 10-year vs 10-year; future 20-year vs 20-year.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT
MET=["local","extension_100_150","extension_150_300","none300"]
KEY=["tile","model","institution","scenario","period","multiplier"]
def distances(a,z,q,c,r):
    # Each target search set is cumulative, so threshold membership is nested.
    # The nearest Chebyshev environmental distance tests existence exactly.
    out=np.full((3,3,len(q)),np.inf)
    for m in range(3):
        for i,R in enumerate((100.,150.,300.)):
            sub=c[r<=R]
            if len(sub):
                out[m,i]=cKDTree(z[m,sub]/SCALE).query(a[m,q]/SCALE,k=1,p=np.inf)[0]
    assert np.all(out[:,1]<=out[:,0]+1e-10) and np.all(out[:,2]<=out[:,1]+1e-10)
    return out
def categories(d,f):
    h=(d<=f+1e-10).mean(axis=(0,2))
    v=np.array([h[0],h[1]-h[0],h[2]-h[1],1-h[2]])
    assert np.all(v>=-1e-12) and abs(v.sum()-1)<1e-9
    return v
def main(root,roster,models,previous,out):
    out.mkdir(exist_ok=True,parents=True)
    f,b=native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    c=pd.read_csv(roster/"common_support.csv")
    b=b.merge(c[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108
    for k in ("recorded_any","recorded_ADPE","recorded_CHPE","recorded_GEPE"):
        assert b[k].isin([0,1,True,False]).all();b[k]=b[k].astype(bool)
    frozen=json.loads((roster/"roster.json").read_text())
    data={};inst={};base=None;valid=[]
    for p in sorted(models.iterdir()):
        if not p.is_dir():continue
        rec=json.loads((p/"receipt.json").read_text());m=rec["model"]
        assert m in frozen["sets"]["expanded"] and m not in data and rec["status"]=="EXECUTED"
        with np.load(p/"offshore_fields.npz",allow_pickle=False) as x:a={k:x[k] for k in x.files}
        if base is None:base={k:a[k] for k in ("sample_id","lat","lon")}
        else:assert all(np.array_equal(base[k],a[k]) for k in base),m
        data[m]=a;inst[m]=rec["institution"]
        valid.append(a["valid"]&np.isfinite(a["mapping_km"])&(a["mapping_km"]<=100))
    assert set(data)==set(frozen["sets"]["expanded"]) and len(data)==27
    common=np.logical_and.reduce(valid);assert common.sum()==8148
    la,lo=base["lat"],base["lon"];tree=cKDTree(native.xyz(la,lo))
    prev=pd.read_csv(previous/"common_tile_support.csv");eligible=set(prev.loc[prev.eligible,"tile"])
    assert len(eligible)==1334
    rows=[];support=[]
    for t in b.itertuples():
        k=np.asarray(tree.query_ball_point(native.xyz([t.lat],[t.lon])[0],2*np.sin(320/6371.0088/2)),int)
        d=geo_radius(t.lat,t.lon,la[k],lo[k]);g=(d>2)&(d<=300);k,d=k[g],d[g]
        near=d<=100;ok=common[k]
        n100=int((near&ok).sum());n300=int(ok.sum())
        keep=n100>=5 and n300>=20 and n100/max(int(near.sum()),1)>=.8 and n300/max(len(k),1)>=.8
        assert keep==(int(t.tile) in eligible)
        if not keep:continue
        q=k[ok&near];cc=k[ok];r=d[ok]
        support.append(dict(tile=int(t.tile),block=t.block,recorded_any=bool(t.recorded_any),recorded_ADPE=bool(t.recorded_ADPE),recorded_CHPE=bool(t.recorded_CHPE),recorded_GEPE=bool(t.recorded_GEPE)))
        for model,a in data.items():
            scenarios=[("historical_split","2005-2014",a["early"],a["late"])]
            for e in ("ssp245","ssp585"):
                for period in ("2041-2060","2081-2100"):
                    scenarios.append((e,period,a["past"],a[e+"_"+period]))
            for e,p,x,y in scenarios:
                rev=distances(x,y,q,cc,r);fwd=distances(y,x,q,cc,r)
                for scale in MULT:
                    v=categories(rev,scale);w=categories(fwd,scale)
                    row=dict(tile=int(t.tile),model=model,institution=inst[model],scenario=e,period=p,multiplier=scale)
                    row.update(dict(zip(["reverse_"+k for k in MET],v)))
                    row.update(dict(zip(["forward_"+k for k in MET],w)))
                    row["gap_none300"]=v[-1]-w[-1]
                    rows.append(row)
    s=pd.DataFrame(support);assert len(s)==1334 and s.recorded_any.sum()==108
    d=pd.DataFrame(rows)
    assert not d.duplicated(KEY).any() and len(d)==1334*27*5*3
    # Exact replay of the earlier reverse endpoint on same support.
    p=pd.read_csv(previous/"common_tile_accessibility.csv")
    check=d.merge(p,on=KEY,validate="one_to_one")
    assert len(check)==len(p)==len(d)
    error=max(float(np.max(np.abs(check["reverse_"+k]-check[k]))) for k in MET)
    assert error<1e-10,error
    d.to_csv(out/"matched_direction_tiles.csv",index=False)
    d=d.merge(s,on="tile",validate="many_to_one")
    metrics=["reverse_"+k for k in MET]+["forward_"+k for k in MET]+["gap_none300"]
    sums=[];contrasts=[]
    for label,mask in [("all",np.ones(len(d),bool)),("recorded",d.recorded_any),("ADPE",d.recorded_ADPE),("CHPE",d.recorded_CHPE),("GEPE",d.recorded_GEPE)]:
        a=d.loc[np.asarray(mask,dtype=bool)]
        for keys,g in a.groupby(["scenario","period","multiplier"]):
            by=g.groupby(["model","institution"])[metrics].mean().reset_index()
            assert len(by)==27
            instmean=by.groupby("institution")[metrics].mean().mean()
            blockmeans=g.groupby(["model","block"])[metrics].mean().groupby("model").mean().mean()
            sums.append(dict(group=label,scenario=keys[0],period=keys[1],multiplier=float(keys[2]),tiles=g.tile.nunique(),models=len(by),institutions=by.institution.nunique(),model_equal=by[metrics].mean().to_dict(),institution_equal=instmean.to_dict(),block_equal=blockmeans.to_dict(),gap_min=float(by.gap_none300.min()),gap_max=float(by.gap_none300.max()),reverse_gt_forward=int((by.gap_none300>1e-12).sum()),forward_gt_reverse=int((by.gap_none300< -1e-12).sum())))
    rec=dict(status="EXECUTED",tiles=len(s),recorded=int(s.recorded_any.sum()),models=len(data),reverse_max_abs_replay_error=error,summary=sums,limits="Matched directions with identical DJF model-relative fields, local query and finite search domain. No empirical biological tolerance or forecast; historical split not duration-matched to future.")
    (out/"summary.json").write_text(json.dumps(rec,indent=2,allow_nan=False))
    print("MATCHED_DIRECTION_RESULT",json.dumps({**rec,"summary":[x for x in sums if x["group"] in ("all","recorded") and (x["period"]=="2081-2100" or x["scenario"]=="historical_split")]},allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:6]))
