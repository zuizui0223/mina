"""Aggregate matched-coast native mapping sensitivity. Frozen before readout.
Both cutoffs retain the identical 1124/77 tiles, with distinct valid center
sets. Validate mass identities and all 27 model receipts; compare the scenario
contrast at 75 and 100 km. No selection by outcome, no ecological forecast.
"""
import json,sys
from pathlib import Path
import numpy as np,pandas as pd
from directional_joint_aggregate import valid,KEY,GROUP,PAIR
MET=["availability","a300","a1000","min0","min1","min2","min3","no_single",
     "compound_recovered1000","compound_unmatched1000","min1_beyond1000",
     "minimal_unique_sst_upper__sss_lower","minimal_unique_sic_lower__sst_upper__sss_lower"]
def main(root,out):
    out.mkdir(exist_ok=True,parents=True)
    d=[];b=[];receipts=[]
    for i in range(3):
        p=root/str(i);r=json.loads((p/"receipt.json").read_text())
        assert r["status"]=="EXECUTED" and r["shard"]==i and r["tiles"]==1124 and r["recorded"]==77
        assert r["blocks"]==54 and r["recorded_blocks"]==10 and r["centers"]=={"100":33711,"75":33476}
        assert r["n_rows"]==1124*9*2*2*3*2 and max(r["max_replay_error"].values())<1e-8
        a=pd.read_csv(p/"model_strict_joint.csv");z=pd.read_csv(p/"block_strict_joint.csv",dtype={"block":str})
        assert set(a.model)==set(z.model)==set(r["models"]) and len(r["models"])==9
        d.append(a);b.append(z);receipts.append(r)
    d=pd.concat(d,ignore_index=True);b=pd.concat(b,ignore_index=True)
    assert len(d)==1296 and len(b)==27*12*(54+10)*2 and d.model.nunique()==27 and d.institution.nunique()==16
    assert not d.duplicated(KEY+["cutoff"]).any() and not b.duplicated(KEY+["cutoff","block"]).any()
    for cut in (100,75):
        valid(d[d.cutoff==cut].drop(columns="cutoff"));valid(b[b.cutoff==cut].drop(columns="cutoff"))
    keys=GROUP+["cutoff"]
    frames={"tile_model":d,"block_model":b.groupby(KEY+["cutoff"],as_index=False)[MET].mean(),
            "tile_institution":d.groupby(keys+["institution"],as_index=False)[MET].mean()}
    res=[];contrasts=[]
    for weight,t in frames.items():
        unit="institution" if weight=="tile_institution" else "model"
        a=t.groupby(keys,as_index=False)[MET].mean()
        a["weight"]=weight
        a["compound_recovery_ratio"]=a.compound_recovered1000/a.no_single.replace(0,np.nan)
        res.append(a)
        k=PAIR+["cutoff",unit]
        lo=t[t.scenario=="ssp245"].set_index(k);hi=t[t.scenario=="ssp585"].set_index(k)
        assert set(lo.index)==set(hi.index)
        delta=(hi[MET]-lo[MET]).reset_index()
        for key,z in delta.groupby(PAIR+["cutoff"]):
            row=dict(zip(PAIR+["cutoff"],key),weight=weight,n_units=len(z))
            for m in MET:row.update({m+"_delta":float(z[m].mean()),m+"_positive":int((z[m]>1e-12).sum()),m+"_negative":int((z[m]<-1e-12).sum())})
            contrasts.append(row)
    a=pd.concat(res,ignore_index=True);c=pd.DataFrame(contrasts)
    a.to_csv(out/"strict_joint_summaries.csv",index=False);c.to_csv(out/"strict_joint_contrasts.csv",index=False)
    k=PAIR+["weight"]
    l=c[c.cutoff==100].set_index(k);h=c[c.cutoff==75].set_index(k)
    cols=[x+"_delta" for x in MET]
    z=(h[cols]-l[cols]).reset_index();z.to_csv(out/"cutoff_change_in_contrast.csv",index=False)
    for row in a.to_dict("records"):
        print("STRICT_JOINT_SUMMARY",json.dumps({k:(None if pd.isna(v) else v) for k,v in row.items()},allow_nan=False),flush=True)
    for row in c.to_dict("records"):
        print("STRICT_JOINT_CONTRAST",json.dumps(row,allow_nan=False),flush=True)
    receipt=dict(status="EXECUTED",tiles=1124,recorded=77,models=27,blocks=54,recorded_blocks=10,
                 max_replay_error=max(max(r["max_replay_error"].values()) for r in receipts),
                 n_summary_rows=len(a),n_contrast_rows=len(c),limits="Matched tiles but not identical center sets across cutoffs. No causal or biological inference.")
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2));print("STRICT_JOINT_AGGREGATE",json.dumps(receipt),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]))
