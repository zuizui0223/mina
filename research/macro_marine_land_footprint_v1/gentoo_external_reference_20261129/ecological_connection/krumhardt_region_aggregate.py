"""Aggregate seven-box comparisons, frozen before regional readout.
All seven published boxes reported, including zero/limited support.
Physical analogy diagnostics on coastal anchors, not ocean-wide ToE.
Primary equal tiles then models, sensitivities equal blocks/institutions.
Model sign agreement descriptive; adjacent geography not independent.
"""
import json,sys
from pathlib import Path
import numpy as np,pandas as pd
REG=["AP","DML","Weddell","Terre_Adelie","Ross","AmBel","Prydz"]
G=["cohort","region","period","scenario","multiplier"]
K=G+["model","institution"]
PART=["strict_avail","missing_sic_only","missing_ts_only","missing_both","separate_no_joint"]
MET=["availability","a1000","compound_unmatched1000","no_single","minimal_unique_sst_upper__sss_lower",
     "sic_only_avail","ts_only_avail"]+PART+["local_"+k for k in PART+["sic_only_avail","ts_only_avail"]]
def check(d):
    assert np.isfinite(d[MET].to_numpy(float)).all()
    for prefix in ("","local_"):
        assert np.max(np.abs(sum(d[prefix+k] for k in PART)-1))<1e-8
        assert np.max(np.abs(d[prefix+"sic_only_avail"]-(d[prefix+"strict_avail"]+d[prefix+"missing_ts_only"]+d[prefix+"separate_no_joint"])))<1e-8
        assert np.max(np.abs(d[prefix+"ts_only_avail"]-(d[prefix+"strict_avail"]+d[prefix+"missing_sic_only"]+d[prefix+"separate_no_joint"])))<1e-8
    assert np.max(np.abs(d.strict_avail-d.a1000))<1e-8
    assert np.max(np.abs(d.local_strict_avail-d.availability))<1e-8
    assert (d.compound_unmatched1000<=1-d.a1000+1e-9).all()
def main(root,out):
    out.mkdir(exist_ok=True,parents=True)
    recs=[];ds=[];bs=[]
    for i in range(3):
        p=root/str(i);r=json.loads((p/"receipt.json").read_text())
        assert r["status"]=="EXECUTED" and r["shard"]==i and r["full_tiles"]==1346 and r["max_replay_error"]<1e-8
        assert len(r["models"])==9
        assert r["n_rows"]==r["tiles_in_boxes"]*9*2*2*3
        if recs:assert r["coverage"]==recs[0]["coverage"]
        recs.append(r)
        a=pd.read_csv(p/"region_model.csv");b=pd.read_csv(p/"region_block.csv",dtype={"block":str})
        assert set(a.model)==set(b.model)==set(r["models"])
        ds.append(a);bs.append(b)
    cov=pd.DataFrame(recs[0]["coverage"]);assert list(cov.region)==REG
    assert cov.n_tiles.sum()==recs[0]["tiles_in_boxes"] and (cov.n_recorded<=cov.n_tiles).all()
    d=pd.concat(ds,ignore_index=True);b=pd.concat(bs,ignore_index=True)
    assert d.model.nunique()==27 and d.institution.nunique()==16 and not d.duplicated(K).any() and not b.duplicated(K+["block"]).any()
    assert d.groupby(G).size().eq(27).all()
    check(d);check(b)
    cov["all_status"]=np.where(cov.n_tiles==0,"ABSENT",np.where((cov.n_tiles>=5)&(cov.n_blocks>=2),"DESCRIPTIVE_REGION","LIMITED"))
    cov["recorded_status"]=np.where(cov.n_recorded==0,"ABSENT",np.where((cov.n_recorded>=5)&(cov.n_recorded_blocks>=2),"DESCRIPTIVE_REGION","LIMITED"))
    cov.to_csv(out/"region_support.csv",index=False)
    d["additional_unmatched_beyond_ice"]=d.sic_only_avail-d.a1000
    b["additional_unmatched_beyond_ice"]=b.sic_only_avail-b.a1000
    metrics=MET+["additional_unmatched_beyond_ice"]
    frames={"tile_model":d,"block_model":b.groupby(K,as_index=False)[metrics].mean(),
        "tile_institution":d.groupby(G+["institution"],as_index=False)[metrics].mean()}
    results=[];contr=[]
    for weight,t in frames.items():
        a=t.groupby(G,as_index=False)[metrics].mean();a["weight"]=weight;results.append(a)
        unit="institution" if weight=="tile_institution" else "model"
        k=[x for x in G if x!="scenario"]+[unit]
        lo=t[t.scenario=="ssp245"].set_index(k);hi=t[t.scenario=="ssp585"].set_index(k)
        assert set(lo.index)==set(hi.index)
        delta=(hi[metrics]-lo[metrics]).reset_index()
        for lab,z in delta.groupby(k[:-1]):
            row=dict(zip(k[:-1],lab),weight=weight,n_units=len(z))
            for m in metrics:
                row.update({m+"_delta":float(z[m].mean()),m+"_positive":int((z[m]>1e-12).sum()),m+"_negative":int((z[m]<-1e-12).sum())})
            contr.append(row)
    a=pd.concat(results,ignore_index=True);c=pd.DataFrame(contr)
    a.to_csv(out/"region_summary.csv",index=False);c.to_csv(out/"region_scenario_contrasts.csv",index=False)
    d.to_csv(out/"region_model.csv",index=False)
    # Direct Ross-DML paired-model contrast for each scenario and period.
    # No claim that smaller/larger availability validates time-of-emergence.
    pairs=[]
    for cohort in ("all","recorded"):
        z=d[d.cohort==cohort]
        if not {"Ross","DML"}<=set(z.region):continue
        k=["model","period","scenario","multiplier"]
        ro=z[z.region=="Ross"].set_index(k);ea=z[z.region=="DML"].set_index(k)
        assert set(ro.index)==set(ea.index)
        delta=(ro[metrics]-ea[metrics]).reset_index()
        for lab,g in delta.groupby(["period","scenario","multiplier"]):
            row=dict(zip(["period","scenario","multiplier"],lab),cohort=cohort,n_models=len(g))
            for m in metrics:row.update({m+"_Ross_minus_DML":float(g[m].mean()),m+"_positive":int((g[m]>1e-12).sum()),m+"_negative":int((g[m]<-1e-12).sum())})
            row["rank_reversal_ice_vs_three_axis"]=int(((g.sic_only_avail*g.a1000)<0).sum())
            pairs.append(row)
    pd.DataFrame(pairs).to_csv(out/"ross_dml_comparison.csv",index=False)
    headline=["a1000","sic_only_avail","ts_only_avail","additional_unmatched_beyond_ice","compound_unmatched1000","missing_sic_only","missing_ts_only","missing_both","separate_no_joint","minimal_unique_sst_upper__sss_lower"]
    for x in a[(a.weight=="tile_model")&(a.multiplier==1)].to_dict("records"):
        print("KRUMHARDT_REGION_SUMMARY",json.dumps({k:x[k] for k in G+["weight"]+headline},allow_nan=False),flush=True)
    for x in c[(c.weight=="tile_model")&(c.multiplier==1)&(c.period=="2081-2100")].to_dict("records"):
        cols=[k for k in x if any(k.startswith(j+"_") for j in headline)]
        print("KRUMHARDT_REGION_CONTRAST",json.dumps({k:x[k] for k in ["cohort","region","period","multiplier","weight"]+cols},allow_nan=False),flush=True)
    for x in pairs:
        if x["multiplier"]==1:print("KRUMHARDT_ROSS_DML",json.dumps(x,allow_nan=False),flush=True)
    receipt=dict(status="EXECUTED",n_models=27,n_institutions=16,coverage=cov.to_dict("records"),n_tiles=int(cov.n_tiles.sum()),n_recorded=int(cov.n_recorded.sum()),n_rows=len(d),max_replay_error=max(r["max_replay_error"] for r in recs),limits="Fixed coastal-anchor subsets of published ocean boxes; not ToE replication. No claim of biological refugia or biological consequences. Distinct axes removed from matching, not from physical climate.")
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2,allow_nan=False))
    print("KRUMHARDT_REGION_AGGREGATE",json.dumps(receipt,allow_nan=False),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]))
