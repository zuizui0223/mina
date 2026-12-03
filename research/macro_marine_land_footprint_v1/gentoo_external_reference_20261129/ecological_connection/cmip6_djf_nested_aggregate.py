"""Exact roster aggregation of nested geographical search; freeze before results."""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
BINS=["within100","between100_150","between150_300","between300_500","between500_1000","beyond1000_in_union","none_union"]
MET=BINS+["none300","relocated_in_union","none150"]
def main(shards,roster,out):
    out.mkdir(exist_ok=True,parents=True)
    wanted=set(json.loads((roster/"roster.json").read_text())["sets"]["expanded"])
    pieces=[];receipts=[];models=[]
    for p in sorted(shards.iterdir()):
        r=json.loads((p/"receipt.json").read_text())
        assert r["status"]=="EXECUTED" and len(r["models"])==9 and r["tiles"]==1334 and r["centers"]==8148 and r["replay_error"]<1e-9
        assert r["n_rows"]==1334*9*5*2*4
        receipts.append(r);models+=r["models"]
        d=pd.read_csv(p/"model_nested_summary.csv",dtype={"threshold":str})
        assert set(d.model)==set(r["models"])
        pieces.append(d)
    assert len(receipts)==3 and len(models)==27 and set(models)==wanted
    d=pd.concat(pieces,ignore_index=True)
    keys=["group","scenario","period","direction","threshold"]
    assert not d.duplicated(keys+["model"]).any()
    assert d.groupby(keys).model.nunique().eq(27).all() and d.groupby(keys).institution.nunique().eq(16).all()
    assert np.allclose(d[BINS].sum(1),1,atol=1e-10,rtol=0)
    assert np.allclose(d.none300,d.none_union+d.relocated_in_union,atol=1e-10,rtol=0)
    summaries=[];contrasts=[]
    for k,g in d.groupby(keys):
        m=g[MET].mean();i=g.groupby("institution")[MET].mean().mean()
        block=g[["block_"+v for v in MET]].mean();block.index=MET
        rec=dict(zip(keys,k))|dict(tiles=int(g.tiles.iloc[0]),models=27,institutions=16,model_equal=m.to_dict(),institution_equal=i.to_dict(),block_equal=block.to_dict(),fraction_of_local_loss_without_union_analogue=float(m.none_union/m.none300) if m.none300>0 else None)
        summaries.append(rec)
    for k,g in d[d.scenario.isin(["ssp245","ssp585"])].groupby(["group","period","direction","threshold"]):
        lo=g[g.scenario=="ssp245"].set_index("model");hi=g[g.scenario=="ssp585"].set_index("model")
        assert set(lo.index)==set(hi.index)==wanted
        hi=hi.reindex(lo.index)
        delta=hi[MET]-lo[MET]
        inst=delta.assign(institution=lo.institution).groupby("institution").mean()
        assert np.allclose(delta.none300,delta.none_union+delta.relocated_in_union,atol=1e-10)
        contrasts.append(dict(group=k[0],period=k[1],direction=k[2],threshold=k[3],model_equal=delta.mean().to_dict(),institution_equal=inst.mean().to_dict(),positive_models={v:int((delta[v]>1e-12).sum()) for v in ["none300","none_union","relocated_in_union"]},leave_institution_delta={v:[float(min(inst[v].drop(i).mean() for i in inst.index)),float(max(inst[v].drop(i).mean() for i in inst.index))] for v in ["none300","none_union","relocated_in_union"]}))
    d.to_csv(out/"all_model_nested_summary.csv",index=False)
    rec=dict(status="EXECUTED",models=27,receipts=receipts,summary=summaries,contrasts=contrasts,limits="Entire sampled 8148-center Antarctic nearshore union, not all Southern Ocean. Geodesic distance from same coastal anchor; not route length, migration or physiology.")
    (out/"summary.json").write_text(json.dumps(rec,indent=2,allow_nan=False))
    print("NESTED_DOMAIN_RESULT",json.dumps(dict(models=27,summary=[a for a in summaries if a["group"] in ("all","recorded") and a["threshold"] in ("1.0","historical_Q95")],contrasts=[a for a in contrasts if a["group"] in ("all","recorded") and a["period"]=="2081-2100"]),allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:4]))
