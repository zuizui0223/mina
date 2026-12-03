"""Read back completed constraint shards; exact 27-model roster and accounting.
Do not choose a dominant mechanism by significance or refit thresholds.
Report absolute contributions and high-minus-moderate contributions
with model/institution/block weighting; all scales and both directions retained.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
def main(shards,roster,out):
    out.mkdir(exist_ok=True,parents=True)
    frozen=json.loads((roster/"roster.json").read_text())
    wanted=set(frozen["sets"]["expanded"]);assert len(wanted)==27
    models=[];pieces=[];receipts=[]
    for p in sorted(shards.iterdir()):
        r=json.loads((p/"receipt.json").read_text())
        assert r["status"]=="EXECUTED" and len(r["models"])==9 and r["tiles"]==1334 and r["reverse_forward_replay_error"]<1e-9
        assert r["n_rows"]==1334*9*3*2*4
        receipts.append(r);models.extend(r["models"])
        a=pd.read_csv(p/"model_axis_summary.csv",dtype={"threshold":str})
        assert set(a.model)==set(r["models"])
        pieces.append(a)
    assert len(receipts)==3 and len(models)==27 and set(models)==wanted
    d=pd.concat(pieces,ignore_index=True)
    keys=["group","scenario","period","direction","threshold"]
    assert not d.duplicated(keys+["model"]).any() and d.groupby(keys).model.nunique().eq(27).all()
    assert d.groupby(keys).institution.nunique().eq(16).all()
    cols=[v for v in d if v.startswith(("fail_","shapley_","rescued_remove_")) or v in ("single_blocker","joint_only") or v.endswith(("_below_target","_above_target","_interior_gap")) and not v.startswith("block_")]
    sh=["shapley_sic","shapley_sst","shapley_sss"]
    assert np.allclose(d[sh].sum(1),d.fail_all,atol=1e-10,rtol=0)
    assert np.allclose(d.single_blocker+d.joint_only,d.fail_all,atol=1e-10,rtol=0)
    summaries=[];contrast=[]
    for k,g in d.groupby(keys):
        m=g[cols].mean();i=g.groupby("institution")[cols].mean().mean()
        block=g[["block_"+v for v in cols]].mean();block.index=cols
        rank=g[sh].to_numpy()
        row=dict(zip(keys,k))|dict(models=len(g),institutions=g.institution.nunique(),tiles=int(g.tiles.iloc[0]),model_equal=m.to_dict(),institution_equal=i.to_dict(),block_equal=block.to_dict(),largest_shapley={v:int((rank[:,j]>=rank.max(1)-1e-12).sum()) for j,v in enumerate(sh)})
        summaries.append(row)
    for k,g in d[d.scenario.isin(["ssp245","ssp585"])].groupby(["group","period","direction","threshold"]):
        lo=g[g.scenario=="ssp245"].set_index("model");hi=g[g.scenario=="ssp585"].set_index("model")
        assert set(lo.index)==set(hi.index)==wanted
        hi=hi.reindex(lo.index);assert (hi.institution==lo.institution).all()
        delta=hi[cols]-lo[cols]
        inst=delta.assign(institution=lo.institution).groupby("institution").mean()
        assert np.allclose(delta[sh].sum(1),delta.fail_all,atol=1e-10,rtol=0)
        contrast.append(dict(group=k[0],period=k[1],direction=k[2],threshold=k[3],model_equal=delta.mean().to_dict(),institution_equal=inst.mean().to_dict(),positive_models={v:int((delta[v]>1e-12).sum()) for v in ["fail_all"]+sh},leave_institution_delta={v:[float(min(inst[v].drop(i).mean() for i in inst.index)),float(max(inst[v].drop(i).mean() for i in inst.index))] for v in ["fail_all"]+sh}))
    d.to_csv(out/"all_model_axis_summary.csv",index=False)
    rec=dict(status="EXECUTED",models=len(models),receipts=receipts,summary=summaries,contrast=contrast,limits="Mathematical constraint decomposition, not causal driver attribution. Threshold and correlation dependent. A single-axis blocker excludes all matches for that variable alone; joint-only means each variable separately has a match, but no single target cell satisfies all.")
    (out/"summary.json").write_text(json.dumps(rec,indent=2,allow_nan=False))
    slim=lambda a:{k:v for k,v in a.items() if k not in ["model_equal","institution_equal","block_equal"]}|{"model_equal":{k:v for k,v in a["model_equal"].items() if k in ["fail_all","fail_sic","fail_sst","fail_sss","single_blocker","joint_only","sst_below_target","sst_above_target"]+sh or k.startswith("rescued_remove_")}}
    print("AXIS_CONSTRAINT_RESULT",json.dumps(dict(models=27,summary=[slim(a) for a in summaries if a["group"] in ("all","recorded") and a["threshold"] in ("1.0","historical_Q95")],contrast=[slim(a) for a in contrast if a["group"] in ("all","recorded")]),allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:4]))
