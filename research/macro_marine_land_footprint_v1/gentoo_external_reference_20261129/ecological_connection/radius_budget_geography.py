"""Fixed-support geographic and temporal robustness for radius curves.
Does not test biological movement, actual adaptation, or formal trend significance.
Same original 250-km blocks; deterministic leave-one-out sensitivity, not CIs.
"""
import sys,json,zipfile,io
from pathlib import Path
import numpy as np
import pandas as pd

def frame(root):
    with zipfile.ZipFile(root/"frame.zip") as z:
        files=[n for n in z.namelist() if n.endswith("/opportunity_tiles.csv") or n=="opportunity_tiles.csv"]
        assert len(files)==1,files
        f=pd.read_csv(io.BytesIO(z.read(files[0]))).query("band_km==5")
    assert len(f)==1722 and f.tile.is_unique
    assert f.block.notna().all()
    return f[["tile","block"]]

def sensitivity(v):
    a=np.asarray(v,dtype=float)
    assert np.isfinite(a).all()
    if len(a)<2:return [None,None]
    z=(a.sum()-a)/(len(a)-1)
    return [float(z.min()),float(z.max())]

def main(root,inp,out):
    out.mkdir(parents=True,exist_ok=True)
    s=pd.read_csv(inp/"support.csv")
    assert s.tile.is_unique
    u=["tile","model","institution","scenario","period","multiplier","radius_km","access"]
    d=pd.read_csv(inp/"tile_radius.csv.gz",usecols=u)
    cap=int(d.radius_km.max())
    rr=[r for r in (100,150,300,500,1000) if r<=cap]
    d=d[d.radius_km.isin(rr)]
    key=["tile","model","institution","scenario","period","multiplier"]
    assert not d.duplicated(key+["radius_km"]).any()
    assert d.groupby(key).radius_km.nunique().eq(len(rr)).all()
    assert d.model.nunique()==27 and d.institution.nunique()==16
    q=d.pivot(index=key,columns="radius_km",values="access").reset_index()
    assert (np.diff(q[rr].to_numpy(),axis=1)>=-1e-9).all()
    q=q.merge(s[["tile","recorded_any"]],on="tile",validate="many_to_one").merge(frame(root),on="tile",validate="many_to_one")
    assert len(q)==d.shape[0]//len(rr)
    assert q.groupby("tile").model.nunique().eq(27).all()
    result=[];table=[]
    idx=["model","institution","scenario","period","multiplier"]
    join=["model","institution","period","multiplier"]
    for label,mask in [("all",np.ones(len(q),dtype=bool)),("recorded",q.recorded_any.astype(bool))]:
        x=q[mask].copy()
        n=x.tile.nunique();nb=x.block.nunique()
        for w in ("tile_equal","block_equal"):
            if w=="tile_equal":by=x.groupby(idx,as_index=False)[rr].mean()
            else:by=x.groupby(idx+["block"],as_index=False)[rr].mean().groupby(idx,as_index=False)[rr].mean()
            for R in rr[1:]:
                by["gain"]=by[R]-by[100]
                by["fraction"]=by.gain/(1-by[100]).replace(0,np.nan)
                assert (by.gain>=-1e-9).all() and by.fraction.dropna().between(-1e-9,1+1e-9).all()
                t=by[idx+["gain","fraction"]].copy()
                t["group"]=label;t["weighting"]=w;t["radius_km"]=R
                table.append(t)
                p=t[t.scenario=="ssp585"].merge(t[t.scenario=="ssp245"],on=join,validate="one_to_one",suffixes=("_hi","_lo"))
                for (period,f),v in p.groupby(["period","multiplier"]):
                    for metric in ("gain","fraction"):
                        delta=v[metric+"_hi"]-v[metric+"_lo"]
                        inst=v.assign(delta=delta).groupby("institution").delta.mean()
                        block_loo=None
                        # For additive absolute gains, independently inspect geographic concentration.
                        if metric=="gain":
                            bb=x[(x.period==period)&(x.multiplier==f)].copy()
                            bb["g"]=bb[R]-bb[100]
                            a=bb.groupby(["block","scenario"]).g.mean().unstack()
                            z=a["ssp585"]-a["ssp245"]
                            assert len(z)==nb and np.isfinite(z).all()
                            if w=="block_equal":
                                assert abs(z.mean()-delta.mean())<1e-9
                                block_loo=sensitivity(z)
                        result.append(dict(group=label,weighting=w,radius_km=int(R),period=period,multiplier=float(f),metric=metric,moderate=float(v[metric+"_lo"].mean()),high=float(v[metric+"_hi"].mean()),delta=float(delta.mean()),negative_models=int((delta<0).sum()),positive_models=int((delta>0).sum()),negative_institutions=int((inst<0).sum()),positive_institutions=int((inst>0).sum()),institution_equal_delta=float(inst.mean()),institution_loo=sensitivity(inst.dropna()),block_loo=block_loo,n_tiles=int(n),n_blocks=int(nb),n_models=int(delta.notna().sum())))
    tab=pd.concat(table,ignore_index=True)
    tab.to_csv(out/"model_temporal.csv",index=False)
    pd.DataFrame(result).to_json(out/"robustness.json",orient="records",indent=2)
    # Historical split is only a variability comparator, not an equal-duration control.
    prim=tab[(tab.group=="recorded")&(tab.weighting=="tile_equal")&(tab.multiplier==1)&(tab.radius_km==cap)]
    print("TEMPORAL_GAIN",prim.groupby(["scenario","period"])[["gain","fraction"]].mean().reset_index().to_json(orient="records"),flush=True)
    print("GEOGRAPHY_PRIMARY",json.dumps([v for v in result if v["radius_km"]==cap and v["multiplier"]==1],allow_nan=False),flush=True)
    print("GEOGRAPHY_SENSITIVITY",json.dumps([v for v in result if v["radius_km"]==cap and v["period"]=="2081-2100" and v["weighting"]=="block_equal"],allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:4]))
