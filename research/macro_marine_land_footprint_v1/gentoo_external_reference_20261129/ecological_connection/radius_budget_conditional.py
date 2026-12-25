"""Distinguish wide-domain persistence from conditional displacement.
Fixed 100km query, same tile and model support for every radius within an input.
Physical climate analogues, not fitness or biological mobility.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from radius_budget_geography import frame,sensitivity

def ratios(d,cap):
    d=d.copy()
    d["wide_persistence"]=d[cap]
    d["near_persistence"]=d[100]
    d["no_analogue"]=1-d[cap]
    d["gain"]=d[cap]-d[100]
    d["conditional_displacement"]=d.gain/d.wide_persistence.replace(0,np.nan)
    d["recovery_efficiency"]=d.gain/(1-d.near_persistence).replace(0,np.nan)
    assert (d.gain>=-1e-9).all()
    for k in ("conditional_displacement","recovery_efficiency"):
        assert d[k].dropna().between(-1e-9,1+1e-9).all()
    return d
MET=["wide_persistence","near_persistence","no_analogue","gain","conditional_displacement","recovery_efficiency"]
def main(root,inp,out):
    out.mkdir(parents=True,exist_ok=True)
    s=pd.read_csv(inp/"support.csv")
    d=pd.read_csv(inp/"tile_radius.csv.gz",usecols=["tile","model","institution","scenario","period","multiplier","radius_km","access"])
    rr=[r for r in [100,150,300,500,1000] if r<=d.radius_km.max()]
    d=d[d.radius_km.isin(rr)]
    key=["tile","model","institution","scenario","period","multiplier"]
    assert not d.duplicated(key+["radius_km"]).any()
    assert d.groupby(key).radius_km.nunique().eq(len(rr)).all()
    x=d.pivot(index=key,columns="radius_km",values="access").reset_index()
    x=x.merge(s[["tile","recorded_any"]],on="tile",validate="many_to_one").merge(frame(root),on="tile",validate="many_to_one")
    assert len(x)==len(d)//len(rr) and x.model.nunique()==27 and x.institution.nunique()==16
    assert (np.diff(x[rr].to_numpy(),axis=1)>=-1e-9).all()
    k=["model","institution","scenario","period","multiplier"]
    pk=["model","institution","period","multiplier"]
    rows=[]; pooled=[]; details=[]
    for name,mask in [("all",np.ones(len(x),bool)),("recorded",x.recorded_any.astype(bool))]:
        q=x[mask]
        assert len(q)>0
        for weight in ("tile_equal","block_equal"):
            by=q.groupby(k,as_index=False)[rr].mean() if weight=="tile_equal" else q.groupby(k+["block"],as_index=False)[rr].mean().groupby(k,as_index=False)[rr].mean()
            for cap in rr[1:]:
                a=ratios(by,cap)
                a["group"]=name;a["weighting"]=weight;a["radius_km"]=cap
                details.append(a[k+["group","weighting","radius_km"]+MET])
                # Ratio of model-equal mean counts: all models, same support; distinct from equal-model mean ratios.
                pop=ratios(by.groupby(["scenario","period","multiplier"],as_index=False)[[100,cap]].mean(),cap)
                for r in pop.to_dict("records"):
                    pooled.append(dict(group=name,weighting=weight,radius_km=cap,n_tiles=int(q.tile.nunique()),n_blocks=int(q.block.nunique()),**{i:r[i] for i in ["scenario","period","multiplier"]+MET}))
                b=a[a.scenario=="ssp585"].merge(a[a.scenario=="ssp245"],on=pk,validate="one_to_one",suffixes=("_hi","_lo"))
                for (p,f),z in b.groupby(["period","multiplier"]):
                    assert len(z)==27
                    for m in MET:
                        g=z.dropna(subset=[m+"_lo",m+"_hi"]).copy()
                        if len(g)==0:continue
                        g["delta"]=g[m+"_hi"]-g[m+"_lo"]
                        inst=g.groupby("institution").delta.mean()
                        rows.append(dict(group=name,weighting=weight,radius_km=cap,period=p,multiplier=float(f),metric=m,moderate=float(g[m+"_lo"].mean()),high=float(g[m+"_hi"].mean()),delta=float(g.delta.mean()),negative_models=int((g.delta< -1e-12).sum()),positive_models=int((g.delta>1e-12).sum()),n_paired=int(len(g)),n_excluded=int(27-len(g)),n_institutions=int(len(inst)),institution_equal_delta=float(inst.mean()),institution_loo=sensitivity(inst),n_tiles=int(q.tile.nunique()),n_blocks=int(q.block.nunique())))
    outrows=pd.DataFrame(rows);outrows.to_csv(out/"paired_contrasts.csv",index=False)
    pd.concat(details,ignore_index=True).to_csv(out/"model_metrics.csv",index=False)
    pd.DataFrame(pooled).to_csv(out/"pooled_ratios.csv",index=False)
    p=outrows[(outrows.period=="2081-2100")&(outrows.multiplier==1)&(outrows.radius_km==max(rr))]
    print("CONDITIONAL_DISPLACEMENT_PRIMARY",p.to_json(orient="records"),flush=True)
    p=outrows[(outrows.period=="2081-2100")&(outrows.weighting=="block_equal")&(outrows.radius_km==max(rr))&outrows.metric.isin(["conditional_displacement","recovery_efficiency","gain"])]
    print("CONDITIONAL_DISPLACEMENT_SENSITIVITY",p.to_json(orient="records"),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:4]))
