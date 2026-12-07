#!/usr/bin/env python3
"""One post-primary diagnosis: compare donor density discrepancies at matched distance."""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from historical_krill_transfer import source,load_models,map_centres,query_roster,SCALE,MONTHS,dump,require

def support(q,ids):
    e=q.loc[sorted(ids)]
    sb=e.groupby("sector").block.nunique().to_dict()
    return {"queries":len(e),"blocks":int(e.block.nunique()),"programmes":int(e.programme.nunique()),
            "sectors_with_two_blocks":int(sum(x>=2 for x in sb.values())),
            "sector_blocks":{str(k):int(v) for k,v in sb.items()}}
def full_gate(s):
    return s["queries"]>=50 and s["blocks"]>=10 and s["sectors_with_two_blocks"]>=3 and s["programmes"]>=2
def desc_gate(s):
    return s["queries"]>=30 and s["blocks"]>=5

def main(archive,models,out):
    out.mkdir(parents=True,exist_ok=True)
    obs,density,schema=source(archive,out)
    data,inst,base,common=load_models(models)
    b,mapping=map_centres(obs,base,common)
    q,e,cand,keys=query_roster(b)
    require(len(b)==3999 and len(q)==1181 and len(e)==1137 and e.block.nunique()==93,"Primary support not exactly reproduced")
    idx=q.centre.to_numpy(int)
    matches={}; audit={}
    for model,past in sorted(data.items()):
        byquery={}
        for i,(c,ds) in cand.items():
            j=MONTHS[q.at[i,"month"]]
            delta=np.abs(past[j,idx[c],:]-past[j,idx[i],:])/SCALE
            ice=delta[:,0]<=1+1e-10
            full=delta.max(1)<=1+1e-10
            bins=np.floor(ds/25).astype(int)
            pairs=[]
            for v in np.unique(bins[ice]):
                a=np.flatnonzero((bins==v)&ice&full)
                z=np.flatnonzero((bins==v)&ice&~full)
                if len(a)==0 or len(z)==0: continue
                # Fixed ordering of candidates is inherited from primary geodesic sort.
                u,w=linear_sum_assignment(np.abs(ds[a,None]-ds[z][None,:]))
                for k,l in zip(a[u],z[w]):
                    pairs.append((int(c[k]),int(c[l]),float(ds[k]),float(ds[l])))
            if pairs:
                require(len({x[0] for x in pairs})==len(pairs) and len({x[1] for x in pairs})==len(pairs),"Donor reused within a query")
                require(all(abs(x[2]-x[3])<25+1e-8 for x in pairs),"Pair distance bound failed")
                byquery[i]=pairs
        matches[model]=byquery
        audit[model]={**support(q,byquery),"pairs":sum(len(x) for x in byquery.values()),"institution":inst[model]}
    common_ids=set.intersection(*(set(x) for x in matches.values()))
    common_s=support(q,common_ids)
    all_gate=all(full_gate(s) for s in audit.values())
    comm_gate=full_gate(common_s)
    metadata={"all_model_support_gate":all_gate,"common_query_support":common_s,"common_query_gate":comm_gate,
              "models_passing_full_gate":sum(full_gate(s) for s in audit.values()),
              "models_passing_descriptive_gate":sum(desc_gate(s) for s in audit.values()),
              "per_model":audit,"effect_estimates_computed":False}
    dump(out/"distance_support.json",metadata)
    print("DISTANCE_SUPPORT "+json.dumps(metadata),flush=True)
    allowed=[m for m in matches if desc_gate(audit[m])]
    if not allowed:
        dump(out/"distance_result.json",{"status":"SUPPORT_HOLD","support":metadata});return
    b["y"]=np.log1p(density[b.source_row.to_numpy(int)])
    y=b.groupby(keys+["year"],sort=True).y.mean().groupby(level=list(range(len(keys)))).mean().rename("y").reset_index()
    original_keys=q[keys].copy()
    q=q.merge(y,on=keys,how="left",sort=False,validate="one_to_one")
    require(len(q)==len(y) and q.y.notna().all() and q[keys].equals(original_keys),"Outcome roster/order mismatch")
    yy=q.y.to_numpy()
    rows=[]
    for m in allowed:
        for i,p in matches[m].items():
            a=np.asarray(p,float); f=a[:,0].astype(int); z=a[:,1].astype(int)
            af=np.abs(yy[f]-yy[i]); az=np.abs(yy[z]-yy[i])
            rows.append({"model":m,"institution":inst[m],"block":q.at[i,"block"],"sector":int(q.at[i,"sector"]),
                         "common_query":i in common_ids,"pairs":len(p),"full_discrepancy":float(af.mean()),
                         "ice_only_discrepancy":float(az.mean()),"ice_only_minus_full":float((az-af).mean()),
                         "full_km":float(a[:,2].mean()),"ice_only_km":float(a[:,3].mean()),
                         "signed_distance_imbalance":float((a[:,2]-a[:,3]).mean()),
                         "absolute_distance_imbalance":float(np.abs(a[:,2]-a[:,3]).mean())})
    df=pd.DataFrame(rows)
    metrics=["full_discrepancy","ice_only_discrepancy","ice_only_minus_full","full_km","ice_only_km","signed_distance_imbalance","absolute_distance_imbalance"]
    def summary(z,name,report_pool):
        blocks=z.groupby(["model","institution","block","sector"],as_index=False)[metrics].mean()
        model=blocks.groupby(["model","institution"],as_index=False)[metrics].mean()
        model.to_csv(out/(name+"_model_scores.csv"),index=False)
        blocks.to_csv(out/(name+"_model_block_scores.csv"),index=False)
        if not report_pool:
            return {"status":"MODEL_SPECIFIC_DESCRIPTIVE_ONLY","models":len(model),
                    "positive_model_means":int((model.ice_only_minus_full>0).sum())}
        require(len(model)==27,"Pooled result requires all 27 models")
        bs=blocks.groupby(["block","sector"],as_index=False)[metrics].mean()
        bs.to_csv(out/(name+"_block_scores.csv"),index=False)
        # Equal-block within each model, then equal-model, also after sector omission.
        omissions={}
        for s in sorted(blocks.sector.unique()):
            x=blocks[blocks.sector!=s].groupby("model")[metrics].mean()
            omissions[str(s)]=float(x.ice_only_minus_full.mean()) if len(x)==27 else None
        return {"status":"DESCRIPTIVE_MATCHED_SUPPORT","models":len(model),"model_equal_block_equal":{k:float(v) for k,v in model[metrics].mean().items()},
                "institution_equal_block_equal":{k:float(v) for k,v in model.groupby("institution")[metrics].mean().mean().items()},
                "positive_model_means":int((model.ice_only_minus_full>0).sum()),
                "positive_block_means":int((bs.ice_only_minus_full>0).sum()),"n_union_blocks":len(bs),
                "sector_omissions":omissions}
    result={"status":"DIAGNOSTIC_COMPLETE_PRIMARY_UNCHANGED","support":metadata,
            "model_specific_matched_support":summary(df,"matched",all_gate),
            "common_matched_support":summary(df[df.common_query],"common",True) if comm_gate and all_gate else {"status":"COMMON_SUPPORT_HOLD","support":common_s},
            "interpretation":"Post-primary descriptive matched-donor comparison; no reversal of primary nonconfirmatory transfer, no temporal or demographic prediction."}
    dump(out/"distance_result.json",result)
    print("DISTANCE_RESULT "+json.dumps({k:v for k,v in result.items() if k!="support"}),flush=True)
if __name__=="__main__":
    out=Path(sys.argv[3])
    try: main(Path(sys.argv[1]),Path(sys.argv[2]),out)
    except Exception as ex:
        out.mkdir(parents=True,exist_ok=True)
        dump(out/"execution_hold.json",{"status":"EXECUTION_HOLD","error":str(ex)})
        raise
