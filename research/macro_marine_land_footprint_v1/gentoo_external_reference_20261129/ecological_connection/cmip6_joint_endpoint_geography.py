"""Cross-endpoint geography audit, frozen before 27-model DJF aggregate readback.
Compare old Aug-Nov climate novelty (>=80% models, held-block Q95) to new
DJF reverse analogue loss (continuous fraction without analogue within300km).
Different season/estimand/reference; association is descriptive, no causal
or biological validation. Exact shared tiles, all and recorded subsets.
Use 250km coastal blocks as defined by original frame; no significance test,
report block-equal summaries and within-block contrasts where both classes
present. Fixed thresholds and all scenario/period/mapping sensitivity.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from cmip6_offshore_accessibility import native
MET=["local","extension_100_150","extension_150_300","none300"]
def avg(x,w):
    return float(np.average(x,weights=w))
def metrics(a):
    x=a.copy(); b=x["novel"].to_numpy(bool); n=x.none300.to_numpy(float)
    size=x.block.map(x.block.value_counts()).to_numpy(float);w=1/size
    def corr(v,z):
        if len(v)<3 or np.unique(v).size<2 or np.unique(z).size<2:return None
        return float(spearmanr(v,z).statistic)
    blockdiff=[]
    for block,g in x.groupby("block"):
        if g.novel.any() and (~g.novel).any():blockdiff.append(float(g.loc[g.novel,"none300"].mean()-g.loc[~g.novel,"none300"].mean()))
    return dict(tiles=len(x),blocks=int(x.block.nunique()),novel_tiles=int(b.sum()),novel_fraction=float(b.mean()),none300_tile_mean=float(n.mean()),none300_equal_block=avg(n,w),none300_novel=float(n[b].mean()) if b.any() else None,none300_not_novel=float(n[~b].mean()) if (~b).any() else None,within_block_n=len(blockdiff),within_block_equal_mean=float(np.mean(blockdiff)) if blockdiff else None,spearman_agreement_none300=corr(x.model_novel_fraction,n),novel_and_majority_reference_loss=int((b&(n>.5)).sum()),not_novel_and_majority_reference_loss=int((~b&(n>.5)).sum()),majority_reference_loss=int((n>.5).sum()))
def main(root,projection,offshore,out):
    out.mkdir(parents=True,exist_ok=True)
    f,b=native.frame(root)
    assert len(b)==1401 and b.tile.is_unique
    z=pd.read_csv(projection/"primary_tile_periods.csv")
    assert not z.duplicated(["tile","period"]).any()
    z=z[z.common].copy()
    assert len(z)==2724 and z.tile.nunique()==1362
    z=z.merge(b[["tile","block","recorded_any","recorded_ADPE","recorded_CHPE","recorded_GEPE"]],on="tile",validate="many_to_one")
    for k in ("recorded_any","recorded_ADPE","recorded_CHPE","recorded_GEPE"):
        assert z[k].notna().all() and z[k].isin([0,1,False,True]).all(),k
        z[k]=z[k].astype(bool)
    assert z.groupby("period").recorded_any.sum().eq(108).all()
    results=[];tables=[]
    for cutoff in (100,75,50):
        p=offshore/f"mapping-{cutoff}"
        rec=json.loads((p/"summary.json").read_text())
        if rec["status"]!="EXECUTED":
            results.append(dict(mapping_cutoff_km=cutoff,status="SUPPORT_HOLD"));continue
        assert len(rec["models"])==27
        d=pd.read_csv(p/"common_tile_accessibility.csv")
        d=d[d.scenario.isin(["ssp245","ssp585"])]
        keys=["tile","scenario","period","multiplier"]
        assert d.groupby(keys).model.nunique().eq(27).all()
        for weighting in ("model_equal","institution_equal"):
            if weighting=="model_equal":q=d.groupby(keys,as_index=False)[MET].mean()
            else:q=d.groupby(keys+["institution"],as_index=False)[MET].mean().groupby(keys,as_index=False)[MET].mean()
            q=q.merge(z,on=["tile","period"],validate="many_to_one")
            q["model_novel_fraction"]=np.where(q.scenario.eq("ssp585"),q.model_frac_585,q.model_frac_245)
            q["novel"]=q.model_novel_fraction>=.8-1e-12
            q["mapping_cutoff_km"]=cutoff;q["weighting"]=weighting
            tables.append(q)
            for k,g in q.groupby(["scenario","period","multiplier"]):
                for label,sel in [("all",np.ones(len(g),bool)),("recorded",g.recorded_any),("ADPE",g.recorded_ADPE),("CHPE",g.recorded_CHPE),("GEPE",g.recorded_GEPE)]:
                    x=g.loc[np.asarray(sel,dtype=bool)]
                    if len(x):results.append(dict(mapping_cutoff_km=cutoff,weighting=weighting,scenario=k[0],period=k[1],multiplier=float(k[2]),group=label,**metrics(x)))
    pd.DataFrame(results).to_csv(out/"joint_summary.csv",index=False)
    if tables:pd.concat(tables,ignore_index=True).to_csv(out/"joint_tiles.csv",index=False)
    print("JOINT_ENDPOINT_RESULT",json.dumps([x for x in results if x.get("status")=="SUPPORT_HOLD" or (x.get("weighting")=="model_equal" and x.get("multiplier")==1 and x.get("period")=="2081-2100" and x.get("group") in ("all","recorded"))],allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:5]))
