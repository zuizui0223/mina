"""Aggregate frozen directional local obstruction shards. No post-outcome
threshold selection. Equal tile then model (primary); equal geographic block
and equal institution sensitivities. Unique rescues partition missing queries;
nonexclusive rescue fractions must never be summed as causal shares.
"""
import json,sys
from pathlib import Path
import numpy as np,pandas as pd
AX=("sic_lower","sic_upper","sst_lower","sst_upper","sss_lower","sss_upper")
KEY=["cohort","model","institution","period","scenario","multiplier"]
GROUP=["cohort","period","scenario","multiplier"]
PAIR=["cohort","period","multiplier"]
def valid(d):
    assert np.isfinite(d.select_dtypes("number").to_numpy()).all()
    for a,b in [("availability",1-d.missing),("missing",d.unique_single+d.alternative_single+d.no_single),("unique_single",sum(d["unique_"+k] for k in AX))]:
        assert np.max(np.abs(d[a]-b))<1e-8,a
    for k in AX:
        assert (d["rescue_"+k]+1e-9>=d["unique_"+k]).all()
        assert (d["rescue_"+k]<=d.missing+1e-9).all()
    for k in ("sic","sst","sss"):
        assert (d["abs_"+k]+1e-9>=d["mean_"+k].abs()).all()
def main(root,out):
    out.mkdir(exist_ok=True,parents=True)
    d=[];b=[];receipts=[]
    for i in range(3):
        p=root/str(i);r=json.loads((p/"receipt.json").read_text())
        assert r["status"]=="EXECUTED" and r["shard"]==i and r["tiles"]==1346 and r["recorded"]==108 and r["common_centers"]==33711 and r["n_rows"]==145368 and r["replay_error"]<1e-8
        a=pd.read_csv(p/"model_directional.csv");z=pd.read_csv(p/"block_directional.csv",dtype={"block":str})
        assert set(a.model)==set(z.model)==set(r["models"]) and len(r["models"])==9
        d.append(a);b.append(z);receipts.append(r)
    d=pd.concat(d,ignore_index=True);b=pd.concat(b,ignore_index=True)
    assert len(d)==648 and not d.duplicated(KEY).any() and d.model.nunique()==27 and d.institution.nunique()==16
    assert len(b)==27*12*(55+13) and not b.duplicated(KEY+["block"]).any()
    assert set(d.cohort)=={"all","recorded"} and set(d.period)=={"2041-2060","2081-2100"} and set(d.scenario)=={"ssp245","ssp585"} and set(d.multiplier)=={.5,1.,2.}
    assert d.groupby(GROUP).size().eq(27).all()
    assert b.groupby(KEY).size().eq(b.groupby(KEY).size().index.get_level_values("cohort").map({"all":55,"recorded":13})).all()
    valid(d);valid(b)
    met=[x for x in d if x not in KEY]
    bm=b.groupby(KEY,as_index=False)[met].mean()
    def summary(t,label):
        v=t.groupby(GROUP,as_index=False)[met].mean();v["weight"]=label
        return v
    si=d.groupby(GROUP+["institution"],as_index=False)[met].mean()
    summaries=pd.concat([summary(d,"tile_model"),summary(bm,"block_model"),summary(si,"tile_institution")],ignore_index=True)
    summaries.to_csv(out/"directional_ensemble_summary.csv",index=False)
    diffs=[]
    for lab,t in (("tile_model",d),("block_model",bm),("tile_institution",si)):
        unit="institution" if lab=="tile_institution" else "model"
        a=t[t.scenario=="ssp245"].set_index(PAIR+[unit]);h=t[t.scenario=="ssp585"].set_index(PAIR+[unit])
        assert set(a.index)==set(h.index)
        delta=h[met]-a[met];v=delta.reset_index()
        for k,g in v.groupby(PAIR):
            row=dict(zip(PAIR,k));row.update(weight=lab,n_units=len(g))
            for x in met:
                row.update({x+"_delta":float(g[x].mean()),x+"_positive":int((g[x]>1e-12).sum()),x+"_negative":int((g[x]<-1e-12).sum())})
            diffs.append(row)
    diffs=pd.DataFrame(diffs);diffs.to_csv(out/"directional_scenario_contrasts.csv",index=False)
    # Same-block paired scenario contrasts and model agreement, not independent replicates.
    a=b[b.scenario=="ssp245"].set_index(PAIR+["block","model"]);h=b[b.scenario=="ssp585"].set_index(PAIR+["block","model"])
    assert set(a.index)==set(h.index)
    v=(h[met]-a[met]).reset_index()
    block=v.groupby(PAIR+["block"],as_index=False)[met].mean()
    block.to_csv(out/"directional_block_contrasts.csv",index=False)
    # Geographic heterogeneity: primary late-century, all blocks equally counted,
    # report the dominant unique bound per block only if strictly largest.
    report={}
    for cohort in ("all","recorded"):
        q=summaries[(summaries.cohort==cohort)&(summaries.period=="2081-2100")&(summaries.multiplier==1)&(summaries.weight=="tile_model")]
        rows={r["scenario"]:{k:float(r[k]) for k in met} for _,r in q.iterrows()}
        qd=diffs[(diffs.cohort==cohort)&(diffs.period=="2081-2100")&(diffs.multiplier==1)&(diffs.weight=="tile_model")].iloc[0]
        qblock=block[(block.cohort==cohort)&(block.period=="2081-2100")&(block.multiplier==1)]
        late=b[(b.cohort==cohort)&(b.period=="2081-2100")&(b.multiplier==1)&(b.scenario=="ssp585")].groupby("block")[["unique_"+k for k in AX]].mean()
        dom={k:int(((late["unique_"+k]>0)&(late["unique_"+k]>late[["unique_"+j for j in AX if j!=k]].max(axis=1)+1e-12)).sum()) for k in AX}
        report[cohort]=dict(scenarios=rows,contrast={k:dict(delta=float(qd[k+"_delta"]),positive=int(qd[k+"_positive"]),negative=int(qd[k+"_negative"])) for k in met},
            geographic=dict(n_blocks=len(qblock),unique_bound_dominant_counts=dom,none_or_tie=len(late)-sum(dom.values()),block_positive={k:int((qblock[k]>1e-12).sum()) for k in ["missing","no_single"]+["unique_"+x for x in AX]}))
    (out/"receipt.json").write_text(json.dumps(dict(status="EXECUTED",models=27,institutions=16,tiles=1346,recorded=108,n_rows=sum(r["n_rows"] for r in receipts),max_replay_error=max(r["replay_error"] for r in receipts),limits="Signed tolerance relaxation is a physical diagnostic; no causal or biological attribution.",primary_late=report),indent=2))
    print("DIRECTIONAL_AGGREGATE",json.dumps(report,separators=(",",":")),flush=True)
    for r in summaries[(summaries.multiplier==1)&(summaries.weight=="tile_model")].to_dict("records"):
        print("DIRECTIONAL_PERIOD",json.dumps({k:r[k] for k in GROUP+["availability","missing","unique_single","alternative_single","no_single"]+["unique_"+x for x in AX]+["mean_sic","mean_sst","mean_sss"]},separators=(",",":")),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]))
