"""Joint local obstruction / strict geographic recovery aggregate, frozen before
joint results. Retain original tile/month/model weights, equal-block and
equal-institution sensitivities, both scenarios/periods and all three scales.
All mass fractions are fractions of ALL reference queries. Conditional
recoverability below is ratio of weighted numerators and denominators, not
mean of per-tile ratios. Exact minimal patterns are alternative possibilities,
not additive physical causes, nor evidence of animal adaptation or movement.
"""
import json,sys
from pathlib import Path
import numpy as np,pandas as pd
KEY=["cohort","model","institution","period","scenario","multiplier"]
GROUP=["cohort","period","scenario","multiplier"]
PAIR=["cohort","period","multiplier"]
AX=("sic_lower","sic_upper","sst_lower","sst_upper","sss_lower","sss_upper")
PATTERNS=["__".join(AX[i] for i in range(6) if m&(1<<i)) for m in range(1,64) if m.bit_count()>=2 and all((m&(3<<(2*a)))!=(3<<(2*a)) for a in range(3))]
CORE=["availability","a300","a1000","no_single","min0","min1","min2","min3",
      "compound_recovered1000","compound_unmatched1000"]+["min%d_%s"%(k,t) for k in range(4) for t in ("within1000","beyond1000")]
PATS=["minimal_unique_"+p for p in PATTERNS]
def eq(a,b,name):
    assert np.max(np.abs(a-b))<1e-8,name
def valid(d):
    met=[k for k in d if k not in KEY+["block","weight"]]
    assert np.isfinite(d[met].to_numpy(float)).all()
    assert ((d[met]>=-1e-9)&(d[met]<=1+1e-9)).all().all()
    eq(d.availability,d.min0,"strict")
    eq(d.missing,1-d.min0,"missing")
    eq(d.min1,d.unique_single+d.alternative_single,"single")
    eq(d.no_single,d.min2+d.min3,"compound")
    eq(sum(d["min"+str(k)] for k in range(4)),1,"mass")
    eq(d.a1000,sum(d["min"+str(k)+"_within1000"] for k in range(4)),"1000")
    eq(d.min0_beyond1000,0,"local cannot be beyond")
    eq(d.compound_recovered1000,d.min2_within1000+d.min3_within1000,"compound recovered")
    eq(d.compound_unmatched1000,d.min2_beyond1000+d.min3_beyond1000,"compound unmatched")
    eq(d.compound_recovered1000+d.compound_unmatched1000,d.no_single,"compound mass")
    assert ((d.availability<=d.a300+1e-9)&(d.a300<=d.a1000+1e-9)).all()
    for k in range(4):
        eq(d["min"+str(k)],d["min"+str(k)+"_within1000"]+d["min"+str(k)+"_beyond1000"],"partition "+str(k))
    for k in (2,3):
        pre="min"+str(k)
        eq(d[pre],d[pre+"_unique_pattern"]+d[pre+"_alternative_patterns"],pre)
        eq(d[pre+"_unique_pattern"],sum(d["minimal_unique_"+p] for p in PATTERNS if len(p.split("__"))==k),pre+" patterns")
    for p in PATTERNS:
        assert (d["minimal_any_"+p]+1e-9>=d["minimal_unique_"+p]).all()
def main(root,prior,out):
    out.mkdir(exist_ok=True,parents=True)
    d=[];b=[];recs=[]
    for i in range(3):
        p=root/str(i);r=json.loads((p/"receipt.json").read_text())
        assert r["status"]=="EXECUTED" and r["shard"]==i and r["tiles"]==1346 and r["recorded"]==108 and r["common_centers"]==33711 and r["n_rows"]==145368 and r["replay_error"]<1e-8 and r["signed_replay_error"]<1e-8
        a=pd.read_csv(p/"model_joint.csv");z=pd.read_csv(p/"block_joint.csv",dtype={"block":str})
        assert set(a.model)==set(z.model)==set(r["models"]) and len(r["models"])==9
        d.append(a);b.append(z);recs.append(r)
    d=pd.concat(d,ignore_index=True);b=pd.concat(b,ignore_index=True)
    assert len(d)==648 and not d.duplicated(KEY).any() and d.model.nunique()==27 and d.institution.nunique()==16
    assert len(b)==27*12*(55+13) and not b.duplicated(KEY+["block"]).any()
    assert d.groupby(GROUP).size().eq(27).all() and set(d.cohort)=={"all","recorded"} and set(d.multiplier)=={.5,1.,2.} and set(d.period)=={"2041-2060","2081-2100"} and set(d.scenario)=={"ssp245","ssp585"}
    n=b.groupby(KEY).size()
    assert n.eq(n.index.get_level_values("cohort").map({"all":55,"recorded":13})).all()
    valid(d);valid(b)
    met=[x for x in d if x not in KEY]
    bm=b.groupby(KEY,as_index=False)[met].mean()
    si=d.groupby(GROUP+["institution"],as_index=False)[met].mean()
    frames={"tile_model":d,"block_model":bm,"tile_institution":si}
    summaries=[];contrasts=[]
    for label,t in frames.items():
        unit="institution" if label=="tile_institution" else "model"
        a=t.groupby(GROUP,as_index=False)[met].mean();a["weight"]=label
        summaries.append(a)
        l=t[t.scenario=="ssp245"].set_index(PAIR+[unit]);h=t[t.scenario=="ssp585"].set_index(PAIR+[unit])
        assert set(l.index)==set(h.index)
        delta=(h[met]-l[met]).reset_index()
        for k,g in delta.groupby(PAIR):
            row=dict(zip(PAIR,k));row.update(weight=label,n_units=len(g))
            for x in met:
                row.update({x+"_delta":float(g[x].mean()),x+"_positive":int((g[x]>1e-12).sum()),x+"_negative":int((g[x]<-1e-12).sum())})
            contrasts.append(row)
    a=pd.concat(summaries,ignore_index=True);valid(a)
    prior_a=pd.read_csv(prior/"directional_ensemble_summary.csv")
    k=GROUP+["weight"]
    common=[x for x in met if x in prior_a]
    j=a.merge(prior_a[k+common],on=k,suffixes=("","_old"),validate="one_to_one")
    assert len(j)==len(a)==len(prior_a) and "no_single" in common
    agg_error=max(float(np.max(np.abs(j[x]-j[x+"_old"]))) for x in common)
    assert agg_error<1e-8,agg_error
    a["compound_recovery_ratio"]=a.compound_recovered1000/a.no_single.replace(0,np.nan)
    a["compound_share_of_unmatched1000"]=a.compound_unmatched1000/(1-a.a1000).replace(0,np.nan)
    a.to_csv(out/"joint_ensemble_summary.csv",index=False)
    df=pd.DataFrame(contrasts);df.to_csv(out/"joint_scenario_contrasts.csv",index=False)
    d.to_csv(out/"model_joint.csv",index=False)
    l=b[b.scenario=="ssp245"].set_index(PAIR+["block","model"]);h=b[b.scenario=="ssp585"].set_index(PAIR+["block","model"])
    assert set(l.index)==set(h.index)
    delta=(h[met]-l[met]).reset_index()
    block=delta.groupby(PAIR+["block"],as_index=False)[met].mean()
    block.to_csv(out/"joint_block_contrasts.csv",index=False)
    high=b[(b.scenario=="ssp585")&(b.period=="2081-2100")&(b.multiplier==1)].groupby(["cohort","block"])[met].mean().reset_index()
    report={}
    for cohort in ("all","recorded"):
        q=a[(a.cohort==cohort)&(a.period=="2081-2100")&(a.multiplier==1)&(a.weight=="tile_model")]
        rows={}
        for _,r in q.iterrows():
            rows[r.scenario]={x:float(r[x]) if pd.notna(r[x]) else None for x in CORE+["compound_recovery_ratio","compound_share_of_unmatched1000"]+[f"min{k}_{p}" for k in (2,3) for p in ("unique_pattern","alternative_patterns")]+PATS}
        c=df[(df.cohort==cohort)&(df.period=="2081-2100")&(df.multiplier==1)&(df.weight=="tile_model")].iloc[0]
        bb=block[(block.cohort==cohort)&(block.period=="2081-2100")&(block.multiplier==1)]
        z=high[high.cohort==cohort]
        dom={p:int(((z[p]>0)&(z[p]>z[[x for x in PATS if x!=p]].max(axis=1)+1e-12)).sum()) for p in PATS}
        report[cohort]=dict(scenarios=rows,contrast={x:dict(delta=float(c[x+"_delta"]),positive=int(c[x+"_positive"]),negative=int(c[x+"_negative"])) for x in CORE+PATS},geography=dict(n_blocks=len(bb),block_positive={x:int((bb[x]>1e-12).sum()) for x in CORE},dominant_unique_compound_pattern_counts=dom,none_or_tie=len(z)-sum(dom.values())))
    receipt=dict(status="EXECUTED",n_models=27,n_institutions=16,tiles=1346,recorded=108,n_rows=sum(r["n_rows"] for r in recs),max_geographic_replay_error=max(r["replay_error"] for r in recs),max_signed_replay_error=max(r["signed_replay_error"] for r in recs),aggregate_replay_error=agg_error,primary=report,limits="Physical matching criteria only. All pattern and geographic masses refer to same queries. Not causation, adaptation, or actual movement. No independent model/block replicates.")
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2,allow_nan=False))
    print("JOINT_AGGREGATE",json.dumps(report,separators=(",",":"),allow_nan=False),flush=True)
    # Concise full sensitivity log for readback of every fixed scale and weighting.
    for r in a.to_dict("records"):
        row={k:(r[k] if pd.notna(r[k]) else None) for k in GROUP+["weight","a1000","min0","min1","min2","min3","compound_recovered1000","compound_unmatched1000","compound_recovery_ratio"]}
        row["warming_freshening_unique"]=r["minimal_unique_sst_upper__sss_lower"]
        print("JOINT_SENSITIVITY",json.dumps(row,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:4]))
